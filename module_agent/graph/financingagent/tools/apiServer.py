import asyncio
import ssl
from functools import wraps
from typing import TypeVar, Type

import aiofiles
import aiohttp
import base64
from urllib.parse import urlparse
import os

from config.env import AppConfig
from module_agent.graph.financingagent.tools.custom_types.base import PyResponse
from module_agent.graph.financingagent.tools.custom_types.company import *
from module_agent.graph.financingagent.tools.custom_types.index import *
from module_agent.graph.financingagent.tools.custom_types.report import FinancingReport
from module_agent.graph.financingagent.tools.custom_types.user import UserInfo
from utils.TimeUtils import TimeUtils

from utils.log_util import logger


def auto_close(func):
    """装饰器：在函数执行完毕后自动调用 close() 方法"""

    @wraps(func)
    async def wrapper(self, *args, **kwargs):
        try:
            return await func(self, *args, **kwargs)
        finally:
            await self.close()

    return wrapper


T = TypeVar('T')


class ApiService:
    """API服务类 - 对应TypeScript的ApiService"""

    def __init__(self):
        """初始化API服务"""
        # 创建基础HTTP客户端
        AppConfig.app_root_path = ""
        AppConfig.app_host = "127.0.0.1"
        self.py_server_host = "http://{}:{}{}".format(AppConfig.app_host, AppConfig.app_port, AppConfig.app_root_path)
        self.py_basic_auth = "admin:admin123"
        self.exa_key = "3c072a15-40e3-4055-97b8-e07c34799d0c"

        # 创建会话
        self.session = None
        self.basic_auth_session = None

    async def _ensure_session(self):
        """确保会话已创建"""
        if self.session is not None:
            # timeout = aiohttp.ClientTimeout(total=60)
            # self.session = aiohttp.ClientSession(timeout=timeout)
            return self.session
        """创建配置完整的 aiohttp 客户端"""

        # 超时配置
        timeout = aiohttp.ClientTimeout(
            # total=300,  # 总超时5分钟
            # connect=30,  # 连接超时30秒
            # sock_connect=30,  # socket连接超时
            # sock_read=60  # socket读取超时
        )

        # SSL 配置（处理自签名证书）
        ssl_context = ssl.create_default_context()
        ssl_context.check_hostname = False
        ssl_context.verify_mode = ssl.CERT_NONE

        # 连接器配置
        connector = aiohttp.TCPConnector(
            limit=500,  # 总连接数限制
            limit_per_host=50,  # 每主机连接数限制
            ttl_dns_cache=600,  # DNS缓存时间
            enable_cleanup_closed=True,  # 清理关闭的连接
            use_dns_cache=True,  # 启用DNS缓存
            # verify_ssl=False,  # SSL验证
            # ssl=ssl_context  # SSL上下文
            ssl=False
        )

        # 创建会话
        self.session = aiohttp.ClientSession(
            connector=connector,
            timeout=timeout,
            headers={
                'User-Agent': 'MyApp/1.0',
                'Accept': 'application/json',
                'Content-Type': 'application/json'
            },
            cookie_jar=aiohttp.CookieJar(unsafe=True),  # 允许跨域cookie
            json_serialize=json.dumps,  # JSON序列化器
            raise_for_status=True  # 自动抛出状态异常
        )
        return self.session

    async def _ensure_basic_auth_session(self):
        """确保基础认证会话已创建"""
        if self.basic_auth_session is None:
            timeout = aiohttp.ClientTimeout(total=60)

            # 创建基础认证头
            auth_header = f"Basic {base64.b64encode(self.py_basic_auth.encode()).decode()}"

            self.basic_auth_session = aiohttp.ClientSession(
                timeout=timeout,
                headers={"Authorization": auth_header}
            )

    @staticmethod
    def _extract_file_name_from_url(url: str) -> str:
        """从URL中提取文件名"""
        try:
            parsed_url = urlparse(url)
            path_parts = parsed_url.path.split('/')
            file_name = path_parts[-1] if path_parts else 'file.pdf'
            return file_name or 'file.pdf'
        except Exception as e:
            logger.error(f"无法解析URL: {e}")
            return 'file.pdf'

    @staticmethod
    def get_token(token: str):
        """获取token"""
        if not token:
            return ""
        if not token.strip().startswith("Bearer "):
            return "Bearer " + token
        return token.strip()

    def _convert_to_type(self, data: Dict[str, Any], type_class: Type[T]) -> T:
        """将字典转换为指定类型的对象"""
        if isinstance(data, dict):
            try:
                return type_class(**data)
            except TypeError:
                # 如果类型不支持 **dict 初始化，返回原始数据
                return data
        return data

    async def _create_pyresponse_from_response(self, response,
                                               extra: Optional[Dict[str, Any]] = None,
                                               data_type: Optional[Type[T]] = None) -> PyResponse[T, Dict[str, Any]]:
        """从 aiohttp 响应创建 PyResponse 对象"""
        response_data = await response.json()
        # logger.info(f"response_data: {response_data}")

        data = response_data.get("data", [])
        if data_type and isinstance(data, dict):
            data = self._convert_to_type(data, data_type)

        return PyResponse(
            code=response_data.get("code", 0),
            data=data,
            message=response_data.get("message", ""),
            msg=response_data.get("msg", ""),
            success=response_data.get("success", False),
            time=response_data.get("time", ""),
            extra=extra
        )

    @auto_close
    # getFullCompanyInfo
    async def get_full_company_info(self, payload: Dict[str, Any]) -> PyResponse[CompanyInfo, Dict[str, Any]]:
        """获取完整公司信息 """
        await self._ensure_session()
        try:
            # async def get_un_authorization_business_info
            url = f"{self.py_server_host}/app/appDataToolApi/businessFullCompanyInfo"
            params = {
                "companyCode": payload.get("uscc", ""),
                "companyName": payload.get("companyName", ""),
                "financingReport": payload.get("financingReport", 0)
            }
            headers = {
                "Authorization": ApiService.get_token(payload.get("token", ""))
            }
            logger.info(f"获取完整公司信息请求url: {url}")
            logger.info(f"获取完整公司信息请求头: {headers}")
            logger.info(f"获取完整公司信息请求体: {params}")
            async with self.session.get(url, params=params, headers=headers) as response:
                response_data = await response.json()
                return await self._create_pyresponse_from_response(response, {
                    "authId": response_data.get("authId", CompanyInfoAuthStatusEnum.UN_AUTHED)}, data_type=CompanyInfo)
        except Exception as e:
            logger.error(f"获取公司信息失败: {e}")
            return PyResponse(
                code=500,
                data={},
                message=str(e),
                msg=str(e),
                success=False,
                time=TimeUtils.get_timestamp()
            )

    @auto_close
    # getAgentReport
    async def get_agent_report(self, payload: Dict[str, Any]) -> PyResponse[FinancingReport, Dict[str, Any]]:
        """获取报告内容 """
        await self._ensure_session()

        try:
            # report = await AppCompanyService.get_report_model_by_id(query_db, report_id)
            url = f"{self.py_server_host}/app/company/getReport/{payload.get('reportId', '')}"
            headers = {
                "Authorization": ApiService.get_token(payload.get("token", ""))
            }
            logger.info(f"获取报告请求url: {url}")
            logger.info(f"获取报告请求头: {headers}")
            async with self.session.get(url, headers=headers) as response:
                return await self._create_pyresponse_from_response(response, data_type=FinancingReport)
        except Exception as e:
            logger.error(f"获取报告失败: {e}")
            return PyResponse(
                code=500,
                data={},
                message=str(e),
                msg=str(e),
                success=False,
                time=TimeUtils.get_timestamp()
            )

    @auto_close
    # getAgentReportBasicAuth
    async def get_agent_report_basic_auth(self, reportid: str) -> PyResponse[FinancingReport, Dict[str, Any]]:
        """通过基础认证获取报告 """
        await self._ensure_basic_auth_session()

        try:
            # report = await AppCompanyService.get_report_model_by_id(query_db, report_id)
            url = f"{self.py_server_host}/node/report/get/{reportid}"
            logger.info(f"通过基础认证获取报告请求url: {url}")
            async with self.basic_auth_session.get(url) as response:
                return await self._create_pyresponse_from_response(response, data_type=FinancingReport)
        except Exception as e:
            logger.error(f"通过基础认证获取报告失败: {e}")
            return PyResponse(
                code=500,
                data={},
                message=str(e),
                msg=str(e),
                success=False,
                time=TimeUtils.get_timestamp()
            )

    @auto_close
    # searchByInternet
    async def search_by_internet(self, query: str) -> List[Dict[str, Any]]:
        """联网查询"""
        await self._ensure_session()

        try:
            url = "https://api.exa.ai/search"
            data = {
                "query": query,
                "type": "auto",
                "contents": {
                    "text": True,
                    "numResults": 15  # 搜索多少个结果
                }
            }

            headers = {
                "Authorization": ApiService.get_token(self.exa_key)
            }
            logger.info(f"联网查询请求url: {url}")
            logger.info(f"联网查询请求头: {headers}")
            logger.info(f"联网查询请求体: {data}")
            async with self.session.post(url, json=data, headers=headers) as response:
                response_data = await response.json()

                results = response_data.get("results", [])
                return [
                    {
                        "publishedDate": item.get("publishedDate", ""),
                        "title": item.get("title", ""),
                        "score": item.get("score", 0),
                        "text": item.get("text", "")
                    }
                    for item in results
                ]

        except Exception as e:
            logger.error(f"联网查询失败: {e}")
            return []

    @auto_close
    # getUserInfo
    async def get_user_info(self, payload: Dict[str, Any]) -> PyResponse[UserInfo, Dict[str, Any]]:
        """获取用户信息  没有用"""
        await self._ensure_session()

        try:
            # model: AppUserModel = await cls.get_user_model_by_id(query_db, user_id)
            url = f"{self.py_server_host}/app/user/getUserInfo"
            headers = {
                "Authorization": ApiService.get_token(payload.get("token", ""))
            }
            logger.info(f"获取用户信息请求url: {url}")
            logger.info(f"获取用户信息请求头: {headers}")
            async with self.session.get(url, headers=headers) as response:
                return await self._create_pyresponse_from_response(response, data_type=UserInfo)

        except Exception as e:
            logger.error(f"获取用户信息失败: {e}")
            return PyResponse(
                code=500,
                data={},
                message=str(e),
                msg=str(e),
                success=False,
                time=TimeUtils.get_timestamp()
            )

    @auto_close
    # pullFinancingReport
    async def pull_financing_report(self, payload: Dict[str, Any], token: str) -> PyResponse[
        Dict[str, Any], Dict[str, Any]]:
        """拉取融资的其他报告"""
        await self._ensure_session()
        try:
            # reportData, authid = await AppBusinessDetailsService.get_report_by_OrderNo_split_reportType(
            #     query_db=query_db,
            #     companyCode=companyCode,
            #     userId=current_user.id,
            #     reportType=reportType
            # )
            url = f"{self.py_server_host}/app/appDataToolApi/finialEightReport"
            params = {
                "companyCode": payload.get("companyCode", ""),
                "reportType": payload.get("reportType", "")
            }
            headers = {
                "Authorization": ApiService.get_token(token)
            }
            logger.info(f"拉取融资报告请求url: {url}")
            logger.info(f"拉取融资报告请求数据: {params}")
            logger.info(f"拉取融资报告请求头: {headers}")
            async with self.session.get(url, params=params, headers=headers) as response:
                return await self._create_pyresponse_from_response(response)
        except Exception as e:
            logger.error(f"拉取融资报告失败: {e}")
            return PyResponse(
                code=500,
                data={},
                message=str(e),
                msg=str(e),
                success=False,
                time=TimeUtils.get_timestamp()
            )

    @auto_close
    # createReportApi
    async def create_report_api(self, payload: Dict[str, Any], token: str) -> PyResponse[
        FinancingReport, Dict[str, Any]]:
        """创建报告"""
        await self._ensure_session()

        try:
            # @appCompanyApi.post("/createReport", summary="生成报告,会话ID和消息ID必填其一", response_model=Union[AppReportModel,
            url = f"{self.py_server_host}/app/company/createReport"
            data = {
                "userInputInfo": {},
                **payload
            }
            headers = {
                "Authorization": ApiService.get_token(token),
                "Content-Type": "application/json"
            }
            logger.info(f"创建报告请求url: {url}")
            logger.info(f"创建报告请求数据: {data}")
            logger.info(f"创建报告请求头: {headers}")
            async with self.session.post(url, json=data, headers=headers) as response:
                return await self._create_pyresponse_from_response(response, data_type=FinancingReport)
        except Exception as e:
            logger.error(f"创建报告失败: {e}")
            return PyResponse(
                code=500,
                data={},
                message=str(e),
                msg=str(e),
                success=False,
                time=TimeUtils.get_timestamp()
            )

    @auto_close
    # updateReportByBasicAuth
    async def update_report_by_basic_auth(self, report_id: str, payload: Dict[str, Any]) -> PyResponse[
        FinancingReport, Dict[str, Any]]:
        """通过基础认证更新报告
        payload:{
            status: FinancingReportStatusEnum.UnAuthSuccess_AuthGenerating,
            companyInfo: companyInfoRes.data.da// 公司信息ta,
            remark: remark,
            extend: {
              ...(lastReportInfo.data.data.extend as Record<string, any>),
              ...newReportPre,
              ...newReport,
              fundingAmountRange: lastFinancingAmount,
            },
        }
        """
        await self._ensure_basic_auth_session()

        try:
            # @nodeApi.post("/report/update/{report_id}", summary="更新报告"
            url = f"{self.py_server_host}/node/report/update/{report_id}"
            data = {
                "userInputInfo": {},
                **payload
            }
            logger.info(f"更新报告请求url: {url}")
            logger.info(f"更新报告请求数据: {data}")
            async with self.basic_auth_session.post(url, json=data) as response:
                return await self._create_pyresponse_from_response(response, data_type=FinancingReport)
        except Exception as e:
            logger.error(f"更新报告失败: {e}")
            return PyResponse(
                code=500,
                data={},
                message=str(e),
                msg=str(e),
                success=False,
                time=TimeUtils.get_timestamp()
            )

    @auto_close
    # extractMarkdownFromUrl
    async def extract_markdown_from_url(self, url: str, token: str) -> PyResponse[Dict[str, Any], Dict[str, Any]]:
        """从文件URL提取markdown"""
        await self._ensure_session()

        try:
            # 下载文件
            async with self.session.get(url) as file_response:
                file_content = await file_response.read()
            # 创建FormData
            form_data = aiohttp.FormData()
            file_name = ApiService._extract_file_name_from_url(url)

            form_data.add_field('file', file_content, filename=file_name, content_type='application/pdf')

            # @appDataToolApi.post('/parseDocFile', summary='解析文本文件', response_model=ParseDocFileResponse)
            # 上传文件进行解析
            parse_url = f"{self.py_server_host}/app/appDataToolApi/parseDocFile"
            headers = {
                "Authorization": ApiService.get_token(token)
            }
            logger.info(f"提取markdown请求url: {parse_url}")
            logger.info(f"提取markdown请求数据: {form_data}")
            logger.info(f"提取markdown请求头: {headers}")
            async with self.session.post(parse_url, data=form_data, headers=headers) as response:
                return await self._create_pyresponse_from_response(response)

        except Exception as e:
            logger.error(f"提取markdown失败: {e}")
            return PyResponse(
                code=500,
                data={},
                message=str(e),
                msg=str(e),
                success=False,
                time=TimeUtils.get_timestamp()
            )

    @auto_close
    # getAgentSession
    async def get_agent_session(self, payload: Dict[str, Any]) -> PyResponse[AgentSession, Dict[str, Any]]:
        """获取agent session详情"""
        await self._ensure_session()

        try:
            # await AppChatService.query_session_list(
            #     db=query_db,
            #     user_id=user.id,
            #     model=model,
            #     is_page=True
            # )
            url = f"{self.py_server_host}/app/chat/query"
            params = {"id": payload.get("sessionId", "")}
            headers = {
                "Authorization": ApiService.get_token(payload.get("token", ""))
            }
            logger.info(f"获取session请求url: {url}")
            logger.info(f"获取session请求数据: {params}")
            logger.info(f"获取session请求头: {headers}")
            async with self.session.get(url, params=params, headers=headers) as response:
                response_data = await response.json()
                # 处理响应数据格式
                rows = response_data.get("data", {}).get("rows", [])
                if rows:
                    session_data = rows[0]
                else:
                    session_data = {}

                return PyResponse(
                    code=response_data.get("code", 0),
                    data=AgentSession.from_dict(session_data),
                    message=response_data.get("message", ""),
                    msg=response_data.get("msg", ""),
                    success=response_data.get("success", False),
                    time=response_data.get("time", "")
                )

        except Exception as e:
            logger.error(f"获取session失败: {e}")
            return PyResponse(
                code=500,
                data={},
                message=str(e),
                msg=str(e),
                success=False,
                time=TimeUtils.get_timestamp()
            )

    @auto_close
    # updateAgentSession
    async def update_agent_session(self, session: AgentSession, token: str) -> PyResponse[
        AgentSession, Dict[str, Any]]:
        """更新session"""
        await self._ensure_session()

        try:
            # await AppChatService.update_session(query_db, model)
            url = f"{self.py_server_host}/app/chat/updateSession"
            headers = {
                "Authorization": ApiService.get_token(token),
                "Content-Type": "application/json"
            }
            logger.info(f"更新session请求url: {url}")
            logger.info(f"更新session请求数据: {session.__dict__}")
            logger.info(f"更新session请求头: {headers}")
            async with self.session.post(url, json=session.__dict__, headers=headers) as response:
                return await self._create_pyresponse_from_response(response, data_type=AgentSession)
        except Exception as e:
            logger.error(f"更新session失败: {e}")
            return PyResponse(
                code=500,
                data={},
                message=str(e),
                msg=str(e),
                success=False,
                time=TimeUtils.get_timestamp()
            )

    @auto_close
    # getWFQReportByReportId
    async def get_wfq_report_by_report_id(self, payload: Dict[str, Any]) -> PyResponse[
        List[Dict[str, str]], Dict[str, Any]]:
        """获取WFQ报告"""
        await self._ensure_session()

        try:
            # await AppCompanyService.get_wfq_report(query_db, report_id)
            url = f"{self.py_server_host}/app/company/getCompanyWfqReport/{payload.get('reportId', '')}"

            headers = {
                "Authorization": ApiService.get_token(payload.get("token", ""))
            }
            async with self.session.get(url, headers=headers) as response:
                return await self._create_pyresponse_from_response(response)

        except Exception as e:
            logger.error(f"获取WFQ报告失败: {e}")
            return PyResponse(
                code=500,
                data=[],
                message=str(e),
                msg=str(e),
                success=False,
                time=TimeUtils.get_timestamp()
            )

    @auto_close
    # getFullCompanyInfoByBasicAuth
    async def get_full_company_info_by_basic_auth(self, payload: Dict[str, Any]) -> PyResponse[
        CompanyInfo, Dict[str, Any]]:
        """通过基础认证获取完整公司信息"""
        await self._ensure_basic_auth_session()

        try:
            # @nodeApi.get("/businessFullCompanyInfo", summary='工商报告模版信息', description='获取工商报告相关信息',
            url = f"{self.py_server_host}/node/businessFullCompanyInfo"
            params = {
                "companyCode": payload.get("uscc", ""),
                "reportId": payload.get("reportId", ""),
                "financingReport": payload.get("financingReport", 0)
            }
            logger.info(f"通过基础认证获取完整公司信息请求url: {url}")
            logger.info(f"通过基础认证获取完整公司信息请求数据: {params}")
            async with self.basic_auth_session.get(url, params=params) as response:
                response_data = await response.json()
                return await self._create_pyresponse_from_response(response, {
                    "authId": response_data.get("authId", CompanyInfoAuthStatusEnum.UN_AUTHED)}, data_type=CompanyInfo)
        except Exception as e:
            logger.error(f"通过基础认证获取公司信息失败: {e}")
            return PyResponse(
                code=500,
                data={},
                message=str(e),
                msg=str(e),
                success=False,
                time=TimeUtils.get_timestamp()
            )

    @auto_close
    # createMessage
    async def create_message(self, payload: AgentMessage, token: str) -> PyResponse[
        Dict[str, Any], Dict[str, Any]]:
        """创建消息"""
        await self._ensure_session()

        try:
            # result = await AppChatService.create_message(query_db, app_message, user.id)
            url = f"{self.py_server_host}/app/chat/createMessage"
            # 处理ID格式
            payload.id = payload.id.replace("-", "")
            message_data = payload.to_dict()
            headers = {
                "Authorization": ApiService.get_token(token),
                "Content-Type": "application/json"
            }
            logger.info(f"创建消息请求url: {url}")
            logger.info(f"创建消息请求数据: {message_data}")
            logger.info(f"创建消息请求头: {headers}")
            async with self.session.post(url, json=message_data, headers=headers) as response:
                return await self._create_pyresponse_from_response(response)
        except Exception as e:
            logger.error(f"创建消息失败: {e}")
            return PyResponse(
                code=500,
                data={},
                message=str(e),
                msg=str(e),
                success=False,
                time=TimeUtils.get_timestamp()
            )

    @auto_close
    # searchKnowledge
    async def search_knowledge(self, payload: Dict[str, Any]) -> PyResponse[Dict[str, Any], Dict[str, Any]]:
        """查询知识库"""
        await self._ensure_basic_auth_session()

        try:
            # @nodeApi.post("/knowledge", summary="知识库", response_model=None)
            url = f"{self.py_server_host}/node/knowledge"

            env = AppConfig.app_env
            project = 'HCRX_AGENT_PROD' if env == 'prod' else 'HCRX_AGENT_DEV'

            data = {
                "name": "HCRX_AGENT",
                "query": payload.get("query", ""),
                "limit": payload.get("limit", 4),
                "project": project,
                "query_param": {
                    "doc_filter": {
                        "op": "must",
                        "field": "归属",
                        "conds": payload.get("include", [])
                    }
                }
            }
            logger.info(f"查询知识库请求url: {url}")
            logger.info(f"查询知识库请求数据: {data}")
            async with self.basic_auth_session.post(url, json=data) as response:
                return await self._create_pyresponse_from_response(response)
        except Exception as e:
            logger.error(f"查询知识库失败: {e}")
            return PyResponse(
                code=500,
                data={},
                message=str(e),
                msg=str(e),
                success=False,
                time=TimeUtils.get_timestamp()
            )

    @auto_close
    # getChatHistoryBySessionIdByBasicAuth
    async def get_chat_history_by_session_id_by_basic_auth(self, payload: Dict[str, Any]) -> PyResponse[
        List[Dict[str, Any]], Dict[str, Any]]:
        """通过基础认证获取历史聊天记录"""
        await self._ensure_basic_auth_session()

        try:
            # 构建查询参数
            from urllib.parse import urlencode
            query_params = urlencode(payload)
            # @nodeApi.get("/message/query", summary="查询会话历史记录", response_model=PageRespModel[dict])
            url = f"{self.py_server_host}/node/message/query?{query_params}"
            logger.info(f"获取历史聊天记录请求url: {url}")
            async with self.basic_auth_session.get(url) as response:
                return await self._create_pyresponse_from_response(response)
        except Exception as e:
            logger.error(f"获取聊天记录失败: {e}")
            return PyResponse(
                code=500,
                data=[],
                message=str(e),
                msg=str(e),
                success=False,
                time=TimeUtils.get_timestamp()
            )

    @auto_close
    # getReportByReportId
    async def get_report_by_report_id(self, payload: Dict[str, Any]) -> PyResponse[Dict[str, Any], Dict[str, Any]]:
        """获取报告接口"""
        await self._ensure_session()
        try:
            url = f"{self.py_server_host}/app/company/getReport/{payload.get('reportId', '')}"
            headers = {
                "Authorization": ApiService.get_token(payload.get("token", ""))
            }
            async with self.session.get(url, headers=headers) as response:
                response_data = await response.json()
                return await self._create_pyresponse_from_response(response, {
                    "authId": response_data.get("authId", CompanyInfoAuthStatusEnum.UN_AUTHED)})
        except Exception as e:
            logger.error(f"获取报告失败: {e}")
            return PyResponse(
                code=500,
                data={},
                message=str(e),
                msg=str(e),
                success=False,
                time=TimeUtils.get_timestamp()
            )

    @auto_close
    # specifyPath
    async def specify_path(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """上传PDF文件到阿里云OSS
        {
            token: string,
            filePath: string
            fileType: string
          }
        """
        await self._ensure_session()

        try:
            # @commonApi.post('/upload/specifyPath', summary="上传文件（指定路径）")
            url = f"{self.py_server_host}/common/upload/specifyPath"

            # 读取文件
            file_path = payload.get("filePath", "")
            if not os.path.exists(file_path):
                raise FileNotFoundError(f"文件不存在: {file_path}")

            async with aiofiles.open(file_path, 'rb') as file:
                file_content = await file.read()

            # 获取文件信息
            # file_stat = os.stat(file_path)
            file_name = os.path.basename(file_path)

            # 创建FormData
            form_data = aiohttp.FormData()
            form_data.add_field('file', file_content, filename=file_name,
                                content_type='application/pdf',
                                # known_length=file_stat.st_size if file_stat else 0
                                )
            form_data.add_field('fileType', payload.get("fileType", ""))

            headers = {
                "Authorization": ApiService.get_token(payload.get("token", ""))
            }

            async with self.session.post(url, data=form_data, headers=headers) as response:
                response_data = await response.json()

                return {
                    "success": True,
                    "data": response_data
                }

        except Exception as e:
            logger.error(f"上传文件到OSS失败: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    async def close(self):
        """关闭会话"""
        if self.session:
            await self.session.close()
        if self.basic_auth_session:
            await self.basic_auth_session.close()


async def main():
    """示例使用"""

    token = "Bearer " + 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ1c2VyX2lkIjoiYjMyNGUzNDRiOTJjMTFmMDk4YmNiYTBmODg3OWQ1NGYiLCJ1c2VyX25hbWUiOiIxNTgxMDM5OTA0OSIsInBob25lIjoiMTU4MTAzOTkwNDkiLCJzZXNzaW9uX2lkIjoiMTgyOGE2YmNjZTVhMTFmMDgyOWYxYTFiM2FmNzY4ZTkiLCJvcGVuaWQiOiJvdTZYUTY0dk5zeVZOY0VfaDVlRUtoc1Boek53IiwidW5pb25faWQiOiJvblpyUTYzZkpOMkZuZDZBZUVCdDFLSVRiZW1BIiwiZXhwIjoxNzY5NzM4Njc5fQ.OdPSsksaIpanqKr56CmAuSHAUZo83EvmTXXStYSq6y0'

    # 创建API服务
    api_service = ApiService()
    try:
        # 获取命令行参数
        test_method = "company"

        if test_method in ["all", "company"]:
            # 测试获取公司信息
            company_info = await api_service.get_full_company_info({
                "uscc": "91131024MA7M0GX625",
                "companyName": "廊坊微勾科技有限公司",
                "token": token
                # "token": token
            })
            print("公司信息:", company_info)

        # 测试获取报告
        if test_method in ["all", "report"]:
            print("\n2. 测试获取报告")
            report = await api_service.get_agent_report({
                "reportId": "86e27f82014c11f0b485ee88a660e837",
                "token": token
            })
            print(f"报告信息: {report}")

        # 测试基础认证获取报告
        if test_method in ["all", "basic_report"]:
            print("\n3. 测试基础认证获取报告")
            basic_auth_report = await api_service.get_agent_report_basic_auth("test_report_id")
            print(f"基础认证报告信息: {basic_auth_report}")

        # 测试联网查询
        if test_method in ["all", "search"]:
            print("\n4. 测试联网查询")
            search_results = await api_service.search_by_internet("中国国内的银行企业贷款产品")
            print(f"联网查询结果: {search_results}")

        # 测试获取用户信息
        if test_method in ["all", "user"]:
            print("\n5. 测试获取用户信息")
            user_info = await api_service.get_user_info({"token": token})
            print(f"用户信息: {user_info}")

        # 测试拉取融资报告
        if test_method in ["all", "financing"]:
            print("\n6. 测试拉取融资报告")
            financing_report = await api_service.pull_financing_report({
                "companyCode": "91131024MA7M0GX625",
                "reportType": "annual"
            }, token)
            print(f"融资报告: {financing_report}")

        # 测试创建报告
        if test_method in ["all", "create_report"]:
            print("\n7. 测试创建报告")
            new_report = await api_service.create_report_api({
                "companyInfo": "companyInfo",
                "extend": {},
                "sessionId": "thread_id",
                "type": "0",
                "status": 11,
            }, token)
            print(f"新报告: {new_report}")

        # 测试更新报告
        if test_method in ["all", "update_report"]:
            print("\n8. 测试更新报告")
            updated_report = await api_service.update_report_by_basic_auth("test_report_id", {
                "status": "2",
            })
            print(f"更新后的报告: {updated_report}")

        if test_method in ["all", "extract_markdown"]:
            print("\n16. 测试从URL提取markdown")
            # 测试PDF文件URL
            test_pdf_url = "https://example.com/test.pdf"  # 替换为实际的PDF文件URL
            markdown_result = await api_service.extract_markdown_from_url(
                url=test_pdf_url,
                token=token
            )
            print(f"提取的markdown结果: {markdown_result}")

        # 测试获取session
        if test_method in ["all", "session"]:
            print("\n9. 测试获取agent session")
            session = await api_service.get_agent_session({
                "sessionId": "test_session_id",
                "token": token
            })
            print(f"Session信息: {session}")

        # 测试更新session
        if test_method in ["all", "update_session"]:
            print("\n10. 测试更新session")
            updated_session = await api_service.update_agent_session(
                AgentSession.from_dict({}),
                token
            )
            print(f"更新后的Session: {updated_session}")

        # 测试获取WFQ报告
        if test_method in ["all", "wfq_report"]:
            print("\n11. 测试获取WFQ报告")
            wfq_report = await api_service.get_wfq_report_by_report_id({
                "reportId": "test_report_id",
                "token": token
            })
            print(f"WFQ报告: {wfq_report}")

        # 测试通过基础认证获取完整公司信息
        if test_method in ["all", "basic_company_info"]:
            print("\n测试通过基础认证获取完整公司信息")
            basic_company_info = await api_service.get_full_company_info_by_basic_auth({
                "uscc": "91131024MA7M0GX625",  # 替换为实际的统一社会信用代码
                "reportId": "test_report_id",  # 替换为实际的报告ID
                "financingReport": 1
            })
            print(f"基础认证公司信息: {basic_company_info}")

        # 测试创建消息
        if test_method in ["all", "message"]:
            print("\n12. 测试创建消息")
            message = await api_service.create_message(
                AgentMessage.from_dict({
                    "sender": AgentMessageSenderEnum.ASSISTANT,
                    "messageType": AgentMessageOuterTypeEnum.TEXT,
                    "createTime": "",
                    "id": "",
                    "sessionId": "",
                    "userId": "payload.userId",
                    "agentName": "payload.agentName",
                }),
                token
            )
            print(f"创建的消息: {message}")

        # 测试知识库查询
        if test_method in ["all", "knowledge"]:
            print("\n13. 测试知识库查询")
            knowledge = await api_service.search_knowledge({
                "query": "企业融资",
                "limit": 5,
                "include": ["融资", "企业"]
            })
            print(f"知识库查询结果: {knowledge}")

        # 测试获取聊天记录
        if test_method in ["all", "chat_history"]:
            print("\n14. 测试获取聊天记录")
            chat_history = await api_service.get_chat_history_by_session_id_by_basic_auth({
                "sessionId": "test_session_id",
                "limit": 10
            })
            print(f"聊天记录: {chat_history}")

        # 测试获取报告
        if test_method in ["all", "get_report"]:
            print("\n测试获取报告")
            report_result = await api_service.get_report_by_report_id({
                "reportId": "86e27f82014c11f0b485ee88a660e837",  # 替换为实际的报告ID
                "token": token
            })
            print(f"获取报告结果: {report_result}")

        # 测试文件上传
        if test_method in ["all", "upload"]:
            print("\n15. 测试文件上传")
            upload_result = await api_service.specify_path({
                "filePath": r"D:\document\aaa.pdf",
                "fileType": "report",
                "token": token
            })
            print(f"文件上传结果: {upload_result}")
    except Exception as e:
        print(f"测试失败: {e}")
    finally:
        # 关闭会话
        await api_service.close()


if __name__ == "__main__":
    asyncio.run(main())
