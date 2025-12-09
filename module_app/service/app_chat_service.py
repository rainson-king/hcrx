from datetime import datetime, timedelta
from typing import Union
import asyncio
import json

from sqlalchemy.ext.asyncio import AsyncSession
from starlette.requests import Request
from starlette.websockets import WebSocket

from config.database import AsyncSessionLocal
from exceptions.exception import ServiceException
from module_admin.entity.vo.common_vo import BasePageModel
from module_admin.entity.vo.partner_vo import PartnerUserQueryModel, PartnerUserModel
from module_admin.entity.vo.user_vo import UserModel, UserInfoModel
from module_admin.service.partner_service import PartnerService
from module_app.dao.app_chat_dao import AppChatDao
from module_app.dao.app_user_dao import AppUserDao
from module_app.entity.vo.app_chat_vo import AppSessionModel, AppSessionUpdateModel, AppSessionQueryModel, \
    AppMessageModel, AppMessageQueryModel, AppSessionNewQueryModel, AppGroupedMessageModel, AppSessionWithExpertModel
from module_app.entity.vo.app_user_vo import AppUserModel
from module_app.service.app_company_service import AppCompanyService
from utils.common_util import get_uuid, AssertUtil, get_sysconfig
from utils.log_util import logger
from utils.page_util import PageRespModel
from utils.websokct_utils import WebsocketClient, MessageModel


class AppChatService:
    @classmethod
    async def create_session(cls, db: AsyncSession, model: AppSessionModel) -> AppSessionModel:
        try:

            if model.session_name and len(model.session_name) > 64:
                model.session_name = model.session_name[:64]
            if model.company_id:
                AssertUtil.true_service(await AppCompanyService.get_company_by_id(db, model.company_id), "公司不存在")

            app_session = await AppChatDao.create_session(
                db=db,
                id=get_uuid(),
                **model.model_dump(exclude_unset=True)
            )
            session_id = app_session.id
            await db.commit()
            return await cls.get_session_model_by_id(db, session_id)
        except Exception as e:
            logger.exception("创建会话异常")
            await db.rollback()
            raise e

    @classmethod
    async def create_session_with_expert(cls, db: AsyncSession, model: AppSessionWithExpertModel, expert_id) -> AppSessionModel:
        try:

            if model.session_name and len(model.session_name) > 64:
                model.session_name = model.session_name[:64]

            app_session = await AppChatDao.create_session(
                db=db,
                id=get_uuid(),
                **model.model_dump(exclude_unset=True, exclude={"to_user_id"})
            )
            session_id = app_session.id
            await db.commit()
            # 将专家id加到cs_id中
            await cls.check_cs_id(db, session_id, int(expert_id))
            return await cls.get_session_model_by_id(db, session_id)
        except Exception as e:
            logger.exception("创建会话异常")
            await db.rollback()
            raise e

    @classmethod
    async def update_session(
            cls,
            db: AsyncSession,
            model: AppSessionUpdateModel
    ) -> Union[AppSessionModel, None]:
        try:
            chat_session = await AppChatDao.get_session_by_id(db, model.id)
            if not chat_session:
                return None
            if chat_session.info is None:
                chat_session.info = {}
            if model.company_id and not chat_session.company_id:
                AssertUtil.true_service(await AppCompanyService.get_company_by_id(db, model.company_id), "公司不存在")
                chat_session.company_id = model.company_id
                buf = chat_session.info.copy()
                buf.update({"bind_company_time": datetime.now().timestamp()})
                chat_session.info = buf
            if model.session_name:
                chat_session.session_name = model.session_name
            if model.info:
                buf = chat_session.info.copy()
                buf.update(model.info)
                chat_session.info = buf
            await db.commit()
            return await cls.get_session_model_by_id(db, model.id)
        except Exception as e:
            logger.exception(f"更新会话异常,model={model}")
            await db.rollback()
            raise e

    @classmethod
    async def query_session_list(
            cls,
            db: AsyncSession,
            user_id: str,
            model: AppSessionQueryModel,
            is_page: bool = True
    ):
        return await AppChatDao.query_session_list(db, user_id, model, is_page)

    @classmethod
    async def query_session_agent_list(
            cls, db: AsyncSession, user_id, model: BasePageModel, is_page: bool = True
    ) -> PageRespModel[AppGroupedMessageModel] | list[AppGroupedMessageModel]:
        data= await AppChatDao.query_session_agent_list(db, user_id, model, is_page)
        if isinstance(data, list):
            buf=data
        else:
            buf=data.rows
        user_ids = [item.user_id for item in buf if item.user_id]
        if user_ids:
            user_list: list[PartnerUserModel] = await PartnerService.query_partner_user(
                db, PartnerUserQueryModel.model_construct(user_ids=user_ids), False)
            user_map = {item.user_id: item for item in user_list}
            for item in buf:
                if not  item.user_id or not user_map.get(item.user_id):
                    continue
                item.nick_name = user_map.get(item.user_id).nick_name
                item.avatar = user_map.get(item.user_id).avatar
                item.phonenumber = user_map.get(item.user_id).phonenumber
                item.partner_name = user_map.get(item.user_id).dept_name
        return data

    @classmethod
    async def create_message(
            cls,
            query_db: AsyncSession,
            model: AppMessageModel,
            user_id: str
    ) -> AppMessageModel:
        assert model, "model不能为空"
        assert model.session_id, "session_id不能为空"
        chat_session = await AppChatDao.get_session_by_id(query_db, model.session_id)
        assert chat_session, "会话不存在"
        assert chat_session.user_id == user_id, "用户id不匹配"
        model.create_time = datetime.now()
        try:
            chat_message = await AppChatDao.create_message(
                query_db,
                user_id=user_id,
                **model.model_dump(exclude_unset=True)
            )
            message_id = chat_message.id
            await query_db.commit()
            return await cls.get_message_model_by_id(query_db, message_id)
        except Exception as e:
            logger.exception("创建消息出错")
            await query_db.rollback()
            raise e

    @classmethod
    async def get_message_model_by_id(cls, query_db, message_id) -> AppMessageModel | None:
        chat_message = await AppChatDao.get_message_by_id(query_db, message_id)
        if chat_message:
            return AppMessageModel.model_construct(**chat_message.__dict__)
        return None

    @classmethod
    async def get_session_model_by_id(cls, db: AsyncSession, session_id: str) -> AppSessionModel | None:
        assert session_id, 'id is required'
        chat_session = await AppChatDao.get_session_by_id(db, session_id)
        if chat_session:
            return AppSessionModel.model_construct(**chat_session.__dict__)
        return None

    @classmethod
    async def get_session_model_by_ids(cls, db: AsyncSession, session_id: str, user_id: str):
        assert session_id, 'id is required'
        chat_session = await AppChatDao.get_session_by_ids(db, session_id, user_id)
        if chat_session:
            return AppSessionModel.model_construct(**chat_session.__dict__)
        return None
    
    @classmethod
    async def query_chat_history(
            cls,
            db: AsyncSession,
            model: AppMessageQueryModel,
            user_id: str = None,
            is_page: bool = True,
            expert_id: str = None
    ):
        return await AppChatDao.query_chat_history(db, user_id, model, is_page)

    @classmethod
    async def query_app_chat_history(
            cls,
            db: AsyncSession,
            model: AppMessageQueryModel,
            user_id: str = None,
            is_page: bool = True,
            expert_id: str = None
    ):
        return await AppChatDao.query_app_chat_history(db, user_id, model, is_page, expert_id)

    @classmethod
    async def update_message(cls, db: AsyncSession, message: AppMessageModel):
        try:
            assert message.id, "id不能为空"
            param = message.model_dump(exclude_unset=True)
            if 'message' not in param:
                return
            await AppChatDao.update_message(
                db=db,
                param={"message": param['message'], "id": message.id}
            )
            await db.commit()
            return await cls.get_message_model_by_id(db, message.id)
        except Exception as e:
            logger.exception("创建消息出错")
            await db.rollback()
            raise e

    @classmethod
    async def query_session_list_admin(cls, db: AsyncSession, model: AppSessionNewQueryModel,
                                       current_user: UserInfoModel):
        return await AppChatDao.query_session_list_admin(db, model=model, current_user=current_user)
    
    #PC端-专家历史消息
    @classmethod
    async def query_chat_history_admin(cls, 
                                       db: AsyncSession, 
                                       model: AppMessageQueryModel, 
                                       is_page=True,
                                       user_id: str = None,
                                       expert_id: str = None):
        
        return await AppChatDao.query_chat_history_admin(db, model=model, is_page=is_page, user_id=user_id, expert_id=expert_id)
    
    # #备-专家历史消息
    # @classmethod
    # async def query_chat_history_admin(cls, db: AsyncSession, model: AppMessageQueryModel, is_page=True):
    #     return await AppChatDao.query_chat_history_admin(db, model=model, is_page=is_page)

    @classmethod
    async def on_customer_message(
            cls, clients: WebsocketClient,
            source_websocket: WebSocket,
            target_websocket: WebSocket,
            message: MessageModel,
            source_user: AppUserModel
    ):
        if target_websocket is None:
            if datetime.now().hour > 19 or datetime.now().hour < 8:
                text = MessageModel.notice(
                    "温馨提示: 当前非人工服务时段(08:00-19:00),您可以留下联系方式企服顾问会在第一时间给您回电")
                await source_websocket.send_text(text)
                return
            text = MessageModel.notice("企服咨询师当前业务繁忙，请耐心等待")
            await source_websocket.send_text(text)
            return
        await target_websocket.send_text(message.to_string())

    @classmethod
    async def on_service_message(
            cls,
            clients: WebsocketClient,
            source_websocket: WebSocket,
            target_websocket: WebSocket,
            message: MessageModel,
            source_user: UserModel
    ):
        if target_websocket is None:
            await source_websocket.send_text(MessageModel.notice("客户已离线"))
            return
        if message.type == "REPORT_AUTH":
            try:
                async with AsyncSessionLocal() as query_db:
                    auth_request_id = await AppCompanyService.create_auth_request(
                        query_db, user_id=source_user.user_id,
                        report_id=message.content['reportId']
                    )
                    message.content['authRequestId'] = auth_request_id
            except ServiceException as e:
                logger.exception(f"创建授权申请异常,message={e.message}")
                await source_websocket.send_text(MessageModel.notice(f"发送授权申请失败,{e.message}"))
        await target_websocket.send_text(message.to_string())

    @classmethod
    async def add_message(cls, query_db: AsyncSession, session_id: str, **kwargs):
        try:
            await AppChatDao.create_message(query_db, session_id=session_id, **kwargs)
            await query_db.commit()
        except Exception as e:
            logger.exception(f"添加消息异常,session_id={session_id},kwargs={kwargs}")
            await query_db.rollback()

    @classmethod
    async def simple_add_message(cls, **kwargs):
        if "sender" not in kwargs:
            kwargs["sender"] = "ai"
        if "message_type" not in kwargs:
            kwargs["message_type"] = "text"
        if 'create_time' not in kwargs:
            kwargs['create_time'] = datetime.now()
        if "id" not in kwargs:
            kwargs["id"] = get_uuid()
        if "db" in kwargs:
            query_db = kwargs.pop("db")
            await cls.add_message(query_db, **kwargs)
        else:
            async with AsyncSessionLocal() as db:
                await cls.add_message(db, **kwargs)

    @classmethod
    async def delete_session(cls, query_db: AsyncSession, session_id: str, user_id: str):
        chat_session = await AppChatDao.get_session_by_id(query_db, session_id)
        if not chat_session:
            return
        AssertUtil.true_service(chat_session.user_id == user_id, "用户不匹配")
        try:
            chat_session.is_delete = 1
            chat_session.update_time = datetime.now()
            await query_db.commit()
        except Exception as e:
            logger.error(f"删除会话异常,session_id={session_id},user_id={user_id}")
            await query_db.rollback()

    @classmethod
    async def get_session_time_node(cls, db: AsyncSession, session_id: str, request: Request) -> list:
        session = await AppChatDao.get_session_by_id(db, session_id)
        if session is None:
            return []
        app_user = await AppUserDao.get_user_by_id(db, session.user_id)
        # wechat_user=await AppUserDao.get_wechat_by_user_id(db, session.user_id)
        app_reports = await AppCompanyService.list_report_by_session_id(db, session.id)
        if not session.info:
            session.info = {}
        bind_time = session.info.get("bind_company_time", (session.create_time + timedelta(minutes=1)).timestamp())
        time_format = await get_sysconfig(request, "sys.sessionTimeNoe.user") or "%Y.%m.%d %H:%M:%S"
        from string import Template
        result = [
            {
                "tag": await get_sysconfig(request, "sys.sessionTimeNode.bind_wechat") or "授权微信号",
                "time": app_user.create_time.strftime(time_format)
            },
        ]
        if session.company_id:
            app_company = await AppCompanyService.get_company_by_id(db, session.company_id)
            if app_company:
                tag_str = await get_sysconfig(request, "sys.sessionTimeNode.bind_company") or "关联企业 ${company_name}"
                result.append(
                    {
                        "tag": Template(tag_str).safe_substitute(app_company.__dict__),
                        "time": datetime.fromtimestamp(bind_time).strftime(time_format)
                    }
                )
        if app_reports:
            for app_report in app_reports:
                if app_report.type == 0:
                    tag_str = await get_sysconfig(request, "sys.sessionTimeNode.report_gen0") or "生成企业融资可行性报告"
                    result.append(
                        {
                            "tag": Template(tag_str).safe_substitute(app_report.__dict__),
                            "time": app_report.create_time.strftime(time_format)
                        }
                    )
                    if app_report.authorized > 0:
                        tag_str = await get_sysconfig(request, "sys.sessionTimeNode.report_auth") or "授权企业信息"
                        t = app_report.authorized_time or app_report.create_time
                        result.append(
                            {
                                "tag": Template(tag_str).safe_substitute(app_report.__dict__),
                                "time": t.strftime(time_format)
                            }
                        )
                else:
                    tag_str = await get_sysconfig(request, "sys.sessionTimeNode.report_gen1") or "生成企业工商报告"
                    result.append(
                        {
                            "tag": Template(tag_str).safe_substitute(app_report.__dict__),
                            "time": app_report.create_time.strftime(time_format)
                        }
                    )
        return result

    @classmethod
    async def query_chat_list(cls, query_db: AsyncSession, user_id: str):
        result = await AppChatDao.query_chat_list(query_db, user_id)
        d = {}
        for x in result:
            if x[1] not in d:
                d[x[1]] = {"userId": x[1], "userName": x[5], "avatar": x[4], "phonenumber": x[3], "sessionList": [
                    {"sessionId": x[0], "updateTime": x[2]}
                ]}
            else:
                d[x[1]]['sessionList'].append({"sessionId": x[0], "updateTime": x[2]})
        return list(d.values())

    @classmethod
    async def query_chat_session_list(cls, query_db: AsyncSession, user_id: str):
        result = await AppChatDao.query_chat_list(query_db, user_id)
        return list(set([x[0] for x in result]))

    @classmethod
    async def update_session_time(cls, db: AsyncSession, session_id: str):
        chat_session = await AppChatDao.get_session_by_id(db, session_id)
        if chat_session:
            chat_session.update_time = datetime.now()
            await db.commit()

    @classmethod
    async def check_cs_id(cls, db, session_id: str = None, to_user_id: int = None):
        if not session_id or not to_user_id:
            return
        chat_session = await AppChatDao.get_session_by_id(db, session_id)
        if not chat_session or chat_session.type == "BANK":
            return
        if 'cs_id' in chat_session.info and chat_session.info['cs_id'] == to_user_id:
            return
        buf = chat_session.info.copy()
        buf['cs_id'] = to_user_id
        chat_session.info = buf
        await db.commit()

    @classmethod
    async def check_send_say_hello(cls, db, session_id):
        records = AppChatDao.query_content_count(db, session_id)

        if records == 0:
            return True
        else:
            return False

    @classmethod
    async def clean_unread(cls, db, to_user_obj, from_user_id=None):
        """
        清空消息记录
        :param db: 数据库句柄
        :param to_user_obj: 接收人的对象，默认为自己
        :param from_user_id: 发送人的id，会话对方id
        """

        # 判断自己是否是专家
        if to_user_obj.user_role == 1:
            to_user_id = to_user_obj.expert_id
        else:
            to_user_id = to_user_obj.id

        # 内部引用，避免循环
        from server import redis_instance as redis
        from module_app.service.sse_chat_service import clear_not_read_score, clear_not_read_all_score

        # 单个会话清空
        if from_user_id:
            await clear_not_read_score(redis, to_user_id, from_user_id)
        # 全部会话清空
        else:
            await clear_not_read_all_score(redis, to_user_id)


    @classmethod
    async def get_unread_data(cls, to_user_id):
        """
        获取某用户的所有未读消息数量
        :param to_user_id: 接收人id
        """

        # 内部引用，避免循环
        from server import redis_instance as redis
        from module_app.service.sse_chat_service import get_user_not_read_nums

        unread_data = await get_user_not_read_nums(redis, to_user_id)

        # 进行处理
        res_data = {}
        for key, value in unread_data.items():
            if value <= 0:
                value_str = ""
            elif value >= 100:
                value_str = "99+"
            else:
                value_str = str(value)
            res_data[key] = value_str
        return res_data

    @classmethod
    async def event_generator(cls, request: Request, to_user_obj, interval: int = 10):
        """
        异步生成器：轮询目标方法并生成 SSE 事件
        :param request: FastAPI 请求对象（用于检测客户端断开连接）
        :param to_user_obj: 接收人对象
        :param interval: 轮询间隔（秒）
        """
        # 判断自己是否是专家
        if to_user_obj.user_role == 1:
            to_user_id = to_user_obj.expert_id
        else:
            to_user_id = to_user_obj.id
        try:
            while True:
                # 检查客户端是否已断开连接（必须添加，否则会导致资源泄漏）
                if await request.is_disconnected():
                    logger.warning("客户端已断开连接，停止轮询")
                    break
                # 调用轮询方法获取结果
                result = await cls.get_unread_data(to_user_id)
                # 生成 SSE 事件（data 字段为 JSON 字符串，event 可选）
                yield {
                    "data": json.dumps(result),
                }
                # 等待指定间隔后再次轮询
                await asyncio.sleep(interval)
        except asyncio.CancelledError:
            logger.warning("轮询任务被取消")
        except Exception as e:
            logger.error(f"轮询失败：{e}")
        finally:
            logger.warning("SSE 连接关闭")



