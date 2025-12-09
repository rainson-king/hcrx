import asyncio
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.staticfiles import StaticFiles
from redis import asyncio as aioredis
from sse_starlette import EventSourceResponse
from starlette.requests import Request
from starlette.responses import HTMLResponse

from config.env import AppConfig
from config.get_db import init_create_table
from config.get_redis import RedisUtil
from config.get_scheduler import SchedulerUtil
from exceptions.handle import handle_exception
from middlewares.handle import handle_middleware
from module_admin.api.agent_api import sysAgentApi
from module_admin.api.app_api import sysAppUserApi, sysAppLicenseApi, sysAppReportApi
from module_admin.api.cache_api import cacheApi
from module_admin.api.captcha_api import captchaApi
from module_admin.api.chat_api import chatApi
from module_admin.api.common_api import commonApi
from module_admin.api.config_api import configApi
from module_admin.api.customer_api import customerApi
from module_admin.api.data_manage_api import dataManageApi
from module_admin.api.dept_api import deptApi
from module_admin.api.dict_api import dictApi
from module_admin.api.job_api import jobApi
from module_admin.api.log_api import logApi
from module_admin.api.login_api import loginApi
from module_admin.api.marketing_activities_api import activitiesApi
from module_admin.api.menu_api import menuApi
from module_admin.api.node_api import nodeApi
from module_admin.api.notice_api import noticeApi
from module_admin.api.online_api import onlineApi
from module_admin.api.order_api import orderApi
from module_admin.api.partner_api import partnerApi, partnerUserApi, partnerProductApi
from module_admin.api.post_api import postApi
from module_admin.api.report_template_api import reportTemplateApi
from module_admin.api.role_api import roleApi
from module_admin.api.server_api import serverApi
from module_admin.api.third_interface_api import thirdInterfaceApi
from module_admin.api.user_api import userApi
from module_agent.api.financing_api import financialChatApi
# from module_agent.graph.financingagent.ReportProcessor import RedisQueueConsumer
from module_app.api.app_agent_api import appAgentApi
from module_app.api.app_chat_api import appChatApi
from module_app.api.app_company_api import appCompanyApi
# from module_app.api.app_financing_api import financialChatApi
from module_app.api.app_licence_api import appLicenseApi
from module_app.api.app_order_api import appOrderApi, appGoodsApi
from module_app.api.app_goods_api import appGoodsSkuApi
from module_app.api.app_user_api import appUserApi
from module_app.api.app_user_enter_api import appUserEnterApi
from module_app.api.app_law_api import appLawApi
from module_app.api.app_common_api import appCommonApi
from module_muti_agent.api.app_toolsfun_api import toolApi
from module_tool.api.api_money_tool_api import appMoneyToolApi
from module_tool.api.app_data_tool_api import appDataToolApi
from module_agent.api.law_api import lawApi
from sub_applications.handle import handle_sub_applications
from utils.common_util import worship, sse_ping
from utils.log_util import logger
from module_agent.api.ragflow_api import RagflowApi
from module_muti_agent.api.agent_sse_api import agentSseApi
#融资卡片APP
from module_app.api.financial_card_api import financialCardApi
#聊天历史消息
from module_app.api.chat_history_api import chatHistoryApi
from module_app.api.app_notice_api import appNoticeApi
from module_app.api.llm_temp_chat_api import llmTempChatApi
from utils.radis_stream.MessageService import MessageService
from module_muti_agent.api.init_graph import init_agent_system, close_agent_system

# 创建消费者实例
# queue_consumer = RedisQueueConsumer()
buf_down_streams=[]
# service = MessageService()
async def clean_after():
    from module_admin.service.redis_stream_service import un_complate_stream
    await un_complate_stream(buf_down_streams)
    await RedisUtil.close_redis_pool(app)
    await SchedulerUtil.close_system_scheduler()
    await close_agent_system()
    # await service.stop()

# 生命周期事件
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f'{AppConfig.app_name}开始启动')
    worship()
    await init_create_table()
    app.state.redis = await RedisUtil.create_redis_pool()
    global redis_instance
    redis_instance = app.state.redis
    await RedisUtil.init_sys_dict(app.state.redis)
    await RedisUtil.init_sys_config(app.state.redis)
    
    try:
        await init_agent_system()
    except Exception as e:
        logger.error(f"Agent System Init Failed: {str(e)}")
    
    # 启动 MessageService 作为后台任务
    try:
        # asyncio.create_task(service.start())
        logger.info("MessageService started as background task")
    except Exception as e:
        logger.error(f"Failed to start MessageService: {str(e)}")
    # await queue_consumer.start() # 启动消费者
    if os.getenv("SCHEDULER_ENABLE", ''):
        await SchedulerUtil.init_system_scheduler()
    logger.info(f'{AppConfig.app_name}启动成功')
    yield
    await clean_after()


redis_instance: aioredis.Redis = None

# 初始化FastAPI对象
app = FastAPI(
    title=AppConfig.app_name,
    description=f'{AppConfig.app_name}接口文档',
    version=AppConfig.app_version,
    lifespan=lifespan,
    docs_url=None,

)


async def swagger_ui_html(req: Request) -> HTMLResponse:
    root_path = req.scope.get("root_path", "").rstrip("/")
    openapi_url = root_path + app.openapi_url
    oauth2_redirect_url = app.swagger_ui_oauth2_redirect_url
    if oauth2_redirect_url:
        oauth2_redirect_url = root_path + oauth2_redirect_url
    return get_swagger_ui_html(
        openapi_url=openapi_url,
        title=f"{app.title} - 华城瑞讯",
        oauth2_redirect_url=oauth2_redirect_url,
        init_oauth=app.swagger_ui_init_oauth,
        swagger_ui_parameters=app.swagger_ui_parameters,
        swagger_js_url="/swagger-ui-dist@5/swagger-ui-bundle.js",
        swagger_css_url="/swagger-ui-dist@5/swagger-ui.css"
    )


app.add_route("/docs", swagger_ui_html, include_in_schema=False)
# 重写swagger-ui实现,因为https://cdn.jsdelivr.net  不通
# 挂载子应用
handle_sub_applications(app)
# 加载中间件处理方法
handle_middleware(app)
# 加载全局异常处理方法
handle_exception(app)


# 加载路由列表
controller_list = [
    {"router": financialChatApi, 'tags': ['融资模块']},
    {"router": llmTempChatApi, 'tags': ['过审页面临时LLM对话']},
    {"router": chatHistoryApi, 'tags': ['历史消息模块']},
    {"router": financialCardApi, 'tags': ['融资卡片模块']},
    {'router': loginApi, 'tags': ['登录模块']},
    {'router': captchaApi, 'tags': ['验证码模块']},
    {'router': userApi, 'tags': ['系统管理-用户管理']},
    {"router": customerApi, 'tags': ['系统管理-客服模块']},
    {'router': roleApi, 'tags': ['系统管理-角色管理']},
    {'router': menuApi, 'tags': ['系统管理-菜单管理']},
    {'router': deptApi, 'tags': ['系统管理-部门管理']},
    {'router': postApi, 'tags': ['系统管理-岗位管理']},
    {'router': dictApi, 'tags': ['系统管理-字典管理']},
    {'router': configApi, 'tags': ['系统管理-参数管理']},
    {'router': noticeApi, 'tags': ['系统管理-通知公告管理']},
    {'router': logApi, 'tags': ['系统管理-日志管理']},
    {'router': onlineApi, 'tags': ['系统监控-在线用户']},
    {'router': jobApi, 'tags': ['系统监控-定时任务']},
    {'router': serverApi, 'tags': ['系统监控-菜单管理']},
    {'router': cacheApi, 'tags': ['系统监控-缓存监控']},
    {'router': commonApi, 'tags': ['通用模块']},
    {'router': appUserApi, 'tags': ['app 用户模块']},
    {'router': appAgentApi, 'tags': ['app agent模块']},
    {'router': appCompanyApi, 'tags': ['app 公司模块']},
    {'router': appChatApi, 'tags': ['app 聊天模块']},
    {'router': appLicenseApi, 'tags': ['app 授权码模块']},
    {'router': appDataToolApi, 'tags': ['融资数据获取模块']},
    {'router': sysAgentApi, 'tags': ['agent管理模块']},
    {'router': sysAppUserApi, 'tags': ['app 用户管理']},
    {'router': sysAppLicenseApi, 'tags': ['app 授权码管理']},
    {'router': chatApi, 'tags': ['会话模块']},
    {'router': nodeApi, 'tags': ['node管理模块']},
    {"router": appOrderApi, 'tags': ['app 订单模块']},
    {"router": appGoodsApi, 'tags': ['app 商品模块']},
    {"router": appGoodsSkuApi, 'tags': ['app 商品SKU模块']},
    {"router": orderApi, 'tags': ['订单管理模块']},
    {"router": sysAppReportApi, 'tags': ['报告管理模块']},
    {"router": activitiesApi, 'tags': ['活动模块']},
    {"router": appMoneyToolApi, 'tags': ['金额预警模块']},
    {"router": partnerApi, 'tags': ['服务商管理模块']},
    {"router": partnerUserApi, 'tags': ['服务商人员管理模块']},
    {"router": partnerProductApi, 'tags': ['服务商产品管理模块']},
    {"router": appLawApi, 'tags': ['app 法咨询合同模块']},
    {"router": lawApi, 'tags': ['app 法咨询模块']},
    {"router": RagflowApi, 'tags': ['app ragflow文档阅读模块']},
    {"router": agentSseApi, 'tags': ['financial agent SSE']},
    {"router": appUserEnterApi, 'tags': ['用户入驻模块']},
    {"router": appCommonApi, 'tags': ['app 通用模块']},
    {"router": thirdInterfaceApi, 'tags': ['三方接口模块']},
    {"router": appNoticeApi, 'tags': ['app 通知公告模块']},
    {"router": dataManageApi, 'tags': ['app 数据管理模块']},
    {"router": reportTemplateApi, 'tags': ['app 报告模板模块']},
    {"router": toolApi, 'tags': ['app 模型工具模块']},
]
for controller in controller_list:
    app.include_router(router=controller.get('router'), tags=controller.get('tags'))


