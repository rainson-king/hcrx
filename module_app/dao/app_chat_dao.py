from datetime import datetime
from typing import Union, Sequence

from sqlalchemy import cast, String, desc, update, select, or_, and_, func, literal, String, Integer
from sqlalchemy.dialects.postgresql import JSON 
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from module_admin.entity.do.user_do import SysUser
from module_admin.entity.do.dept_do import SysDept
from module_admin.entity.do.role_do import SysRole, SysRoleMenu
from module_admin.entity.do.user_do import SysUser, SysUserRole
from module_admin.entity.vo.common_vo import BasePageModel
from module_admin.entity.vo.user_vo import UserInfoModel
from module_app.entity.do.app_agent_do import AppAgent
from module_app.entity.do.app_company_do import AppCompany
from module_app.entity.do.app_session_do import AppChatSession, AppChatMessage
from module_app.entity.do.app_user_do import AppUser
from module_app.entity.vo.app_chat_vo import AppSessionModel, AppSessionQueryModel, AppMessageQueryModel, \
    AppMessageAdminModel, AppSessionAdminModels, AppSessionNewQueryModel, AppGroupedMessageModel
from utils.common_util import get_uuid
from utils.page_util import PageUtil, PageResponseModel, PageRespModel
import json
from utils.log_util import logger

class AppChatDao:
    @classmethod
    async def create_session(cls, db: AsyncSession, **kwargs) -> AppChatSession:
        if 'create_time' not in kwargs or kwargs['create_time'] is None:
            kwargs['create_time'] = datetime.now()
        if 'update_time' not in kwargs or kwargs['update_time'] is None:
            kwargs['update_time'] = datetime.now()
        assert 'user_id' in kwargs, 'user_id is required'
        assert 'agent_id' in kwargs, 'agent_id is required'
        chat_session = AppChatSession(**kwargs)
        db.add(chat_session)
        await db.flush()
        return chat_session

    @classmethod
    async def update_session(cls, db: AsyncSession, param: dict) -> None:
        assert 'id' in param, 'id is required'
        assert param['id'], 'id is required'

        if 'update_time' not in param or param['update_time'] is None:
            param['update_time'] = datetime.now()
        await db.execute(update(AppChatSession), [param])

    @classmethod
    async def query_session_list(
            cls,
            db: AsyncSession,
            user_id: str,
            model: AppSessionQueryModel,
            is_page: bool = True
    ) -> Union[Sequence[AppSessionModel], PageResponseModel]:
        assert user_id, 'user_id is required'
        query = select(
            AppChatSession
        ).where(
            AppChatSession.user_id == user_id,
            AppChatSession.session_name.like(f'%{model.key}%') if model.key else True,
            AppChatSession.agent_id == model.agent_id if model.agent_id else True,
            AppChatSession.id == model.id if model.id else True,
            (AppChatSession.is_delete == model.is_delete) if model.is_delete is not None else (
                    AppChatSession.is_delete == 0),
            AppChatSession.type == model.type if model.type else True,
            AppChatSession.info['cs_id'].as_integer() == model.cs_id if model.cs_id else True,
            AppChatSession.create_time > datetime.fromtimestamp(
                model.create_time_ge / 1000) if model.create_time_ge is not None else True,
            AppChatSession.create_time < datetime.fromtimestamp(
                model.create_time_le / 1000) if model.create_time_le is not None else True,
        ).order_by(AppChatSession.update_time.desc())
        return await PageUtil.paginate(db, query, model.page_num, model.page_size, is_page)

    @classmethod
    async def get_session_by_id(cls, db: AsyncSession, session_id: str) -> AppChatSession:
        return (
            await db.execute(
                select(AppChatSession).where(AppChatSession.id == session_id, AppChatSession.is_delete == 0)
            )
        ).scalars().first()

    @classmethod
    async def get_session_by_ids(cls, db: AsyncSession, session_id: str, user_id: str):

        return (
            await db.execute(
                select(AppChatSession).where(AppChatSession.id == session_id,
                                             AppChatSession.user_id == user_id,
                                             AppChatSession.is_delete == 0)
            )
        ).scalars().first()

    #取最近一条消息
    @classmethod
    async def get_last_message(cls, db: AsyncSession, userId: str, expertId: str):
        #定义查询条件：提取跟专家有关的消息，message字段中customerInfo中id为expert_id的记录
        json_condition = func.coalesce(  
                            cast(AppChatMessage.message, JSON)  # 转换为JSON类型  
                            .op('->')('customerInfo')  # 提取customerInfo对象  
                            .op('->>')('id'),         # 提取id字段  
                            ''  # 空值处理  
                        ) 
        resultData = (
            await db.execute(
                select(
                    AppChatMessage,
                    AppChatSession
                ).where(
                    AppChatMessage.session_id == AppChatSession.id,
                ).where(
                    AppChatSession.user_id == userId,
                    or_(
                        and_(
                            AppChatMessage.user_id == userId, # 接收者是用户
                            json_condition == expertId # 且包含专家id
                        ),
                        and_(
                            cast(AppChatMessage.user_id,String) == expertId, # 接收者是专家
                            json_condition == expertId  # 且包含专家id
                        )
                    ),
                    or_(
                        AppChatMessage.sender == 'user',
                        AppChatMessage.sender == 'service'
                    )
                ).order_by(AppChatMessage.create_time.desc())
                .limit(1)  # 限制只查1条
            )
        ).first()

        #==以下业务处理迁往service层==
        # results = []
        # # for row in resultData:
        # message,session = resultData
        # rsDict={}
        # rsDict["lastMessageInfo"] = message.message
        # rsDict["lastMessageInfo"]["create_time"] = message.create_time
        # rsDict["lastMessageInfo"]["sender"] = message.sender
        # rsDict["sessionInfo"] = {
        #                 "sessionId": message.session_id, 
        #                 "updateTime":session.update_time
        #                 }
        # results.append(rsDict)

        return resultData
    
    
    #取用户聊天专家列表
    #入参：用户id
    @classmethod
    async def get_chat_expert_list_by_user_id(cls, db: AsyncSession,user_id: str):

        #第一步：查询用户所有的会话sessionId，查询AppChatSession中user_id为user_id的且info中含有cs_id的sessionid记录
        #没有生效
        sessionIdListSql = (
            select(AppChatSession.id).where(
                AppChatSession.is_delete == 0,
                AppChatSession.user_id == user_id,
                AppChatSession.info.op("->")("cs_id").is_not(None)
            )
            # .distinct()  # 去重
        )

        # 执行查询，获取 session_id 列表
        session_ids_result = await db.execute(sessionIdListSql)
        session_ids = [row[0] for row in session_ids_result]  # 转换为列表

        experts =  (
            await db.execute(
                select(
                    AppChatSession,
                    AppChatMessage,
                    SysUser,
                    SysDept,
                    SysUserRole,
                    SysRole,
                    ).join(
                        AppChatMessage,AppChatSession.id == AppChatMessage.session_id
                    ).outerjoin(
                        SysUser,cast(AppChatMessage.user_id,String) == cast(SysUser.user_id,String)
                    ).outerjoin(
                        SysDept,cast(SysUser.dept_id,String) == cast(SysDept.dept_id,String)
                    ).outerjoin(
                        SysUserRole,cast(SysUser.user_id,String) == cast(SysUserRole.user_id,String)
                    ).outerjoin(
                        SysRole,cast(SysUserRole.role_id,String) == cast(SysRole.role_id,String)
                    ).where(
                        AppChatMessage.session_id.in_(session_ids), #关联第一步查询的sessionId
                        or_(
                            AppChatMessage.sender == "user",
                            AppChatMessage.sender == "service"
                        )
                    ).order_by(AppChatMessage.create_time.desc())  # 添加时间倒序排序
            )
        ).all()

        return experts


    @classmethod
    async def get_chat_user_list_by_expert_id(cls, db: AsyncSession,expert_id: str):

        sessionIdListSql = (
            select(AppChatSession.id).where(
                AppChatSession.is_delete == 0,
                AppChatSession.info.op("->")("cs_id").is_not(None),
                AppChatSession.info.op("->")("cs_id") == expert_id,
            )
            # .distinct()  # 去重
        )
        # 执行查询，获取 session_id 列表
        session_ids_result = await db.execute(sessionIdListSql)
        session_ids = [row[0] for row in session_ids_result]  # 转换为列表
        experts =  (
            await db.execute(
                select(
                    AppChatSession,
                    AppChatMessage,
                    AppUser,
                    ).join(
                        AppChatMessage,AppChatSession.id == AppChatMessage.session_id
                    ).outerjoin(
                        AppUser,cast(AppChatMessage.user_id,String) == cast(AppUser.id,String)
                    ).where(
                        AppChatMessage.session_id.in_(session_ids), #关联第一步查询的sessionId
                        or_(
                            AppChatMessage.sender == "user",
                            AppChatMessage.sender == "service"
                        )
                    ).order_by(AppChatMessage.create_time.desc())  # 添加时间倒序排序
            )
        ).all()

        return experts

    #用户对专家【与专家对用户共用逻辑】消息详情-一对一
    @classmethod
    async def get_user_to_expert_chat_detail(cls, db: AsyncSession,user_id: str, expert_id: str):
        #定义查询条件：提取跟专家有关的消息，message字段中customerInfo中id为expert_id的记录
        json_condition = func.coalesce(  
                            cast(AppChatMessage.message, JSON)  # 转换为JSON类型  
                            .op('->')('customerInfo')  # 提取customerInfo对象  
                            .op('->>')('id'),         # 提取id字段  
                            ''  # 空值处理 
                            ) 
        sessions =  (
            await db.execute(
                select(
                    AppChatSession,
                    AppChatMessage,
                    SysUser,
                    SysDept,
                    SysUserRole,
                    SysRole,
                    ).join(
                        AppChatMessage,AppChatSession.id == AppChatMessage.session_id
                    ).outerjoin(
                        SysUser,cast(AppChatMessage.user_id,String) == cast(SysUser.user_id,String)
                    ).outerjoin(
                        SysDept,cast(SysUser.dept_id,String) == cast(SysDept.dept_id,String)
                    ).outerjoin(
                        SysUserRole,cast(SysUser.user_id,String) == cast(SysUserRole.user_id,String)
                    ).outerjoin(
                        SysRole,cast(SysUserRole.role_id,String) == cast(SysRole.role_id,String)
                    ).where(
                        AppChatSession.user_id == user_id, 
                        AppChatSession.is_delete == 0,
                        or_(
                            AppChatMessage.user_id == expert_id,
                            AppChatMessage.user_id == user_id,
                        ),
                        json_condition == expert_id,#过滤message 字段customerInfo下id为expert_id的用户（即与该专家有交互的记录）
                    ).order_by(AppChatSession.id,AppChatMessage.create_time.asc())#以session id和消息创建时间排序
            )
        ).all()
       
        #加其它企业信息
        # print("==sessions 00000==",sessions)#打印的是对象
        combineDetailSessions = []
        for row in sessions:
            # session,expert,dept
            session,message, expert,dept,roleId,role = row

            #==保留用户与专家对话消息和用户与ai对话消息：
            # 【过滤条件message表中message字段中的对话专家id==入参expert_id】
            if message.message.get("customerInfo",{}).get("id") in [expert_id]:#若要保留ai对话消息，加入条件, None [expert_id,None]

                
                sessionDict = {
                    "user_id":user_id,
                    "message_id": message.id,
                    "session_id": session.id,
                    "user_info":session.info,#用户信息
                    "session_name":session.session_name,
                    "message":message.message,
                    "create_time":message.create_time,
                    "sender":message.sender,#uer为用户发出，service为专家发出
                    "expert_info":{
                        "expert_id":getattr(expert, "user_id", ""),
                        "dept_id":getattr(expert, "dept_id", ""),
                        "dept_name":getattr(dept, "dept_name", ""),
                        "nick_name":getattr(expert, "nick_name", ""),
                        "avatar":getattr("expert","avatar",""),
                        "phonenumber":getattr(expert, "phonenumber", ""),
                        "email":getattr(expert, "email", ""),
                        "sex":getattr(expert, "sex", ""),
                        "role_id":getattr(roleId, "role_id", ""),
                        "role_name":getattr(role, "role_name", ""),
                        },#专家信息
                    }
                
                combineDetailSessions.append(sessionDict)

        return combineDetailSessions
    
    
    @classmethod
    async def create_message(cls, db: AsyncSession, user_id: str, **kwargs):
        assert user_id, 'user_id is required'
        assert 'session_id' in kwargs, 'session_id is required'
        kwargs['user_id'] = user_id
        if 'create_time' not in kwargs or kwargs['create_time'] is None:
            kwargs['create_time'] = datetime.now()
        if 'id' not in kwargs or kwargs['id'] is None:
            kwargs['id'] = get_uuid()
        chat_message = AppChatMessage(**kwargs)
        db.add(chat_message)
        await db.flush()
        return chat_message

    @classmethod
    async def get_message_by_id(cls, query_db: AsyncSession, message_id: str) -> AppChatMessage:
        return (
            await query_db.execute(
                select(AppChatMessage).where(AppChatMessage.id == message_id)
            )
        ).scalars().first()
    
    #用户ai消息独立接口
    @classmethod
    async def query_chat_history_ai(
            cls,
            db: AsyncSession,
            user_id: str,
            model: AppMessageQueryModel,
            is_page: bool = True,
            expert_id: str = None
    ):
        assert model and model.session_id, 'session_id is required'
        #条件过滤：用户与专家一对一
        expert_id = expert_id
        print("==111===手机端：入参打印 user_id ==",user_id)

        query = select(AppChatMessage).where(
            #过同一sessionid的对话
            AppChatMessage.session_id == model.session_id,
            #过滤该用户（可能发给多人）与该专家发出的（用户已通过sessionid过滤唯一）对话
            AppChatMessage.user_id == user_id if user_id else True,
            #【ai消息过滤，转入单独接口，过滤掉后无法加载agent报告等消息】
            or_(
                AppChatMessage.sender == "user",
                AppChatMessage.sender == "ai",
            )
            
        ).order_by(AppChatMessage.create_time.desc())

        return await PageUtil.paginate(db, query, model.page_num, model.page_size, is_page)
    
    # 手机端用户对专家历史消息详情（一对一）
    @classmethod
    async def query_app_chat_history(
            cls,
            db: AsyncSession,
            user_id: str,
            model: AppMessageQueryModel,
            is_page: bool = True,
            expert_id: str = None
    ):
        assert model and model.session_id, 'session_id is required'
        #条件过滤：用户与专家一对一
        expert_id = expert_id
        # print("==111===手机端：入参打印 user_id ==",user_id)
        #定义查询条件：提取跟专家有关的消息，message字段中customerInfo中id为expert_id的记录
        json_condition = func.coalesce(  
                            cast(AppChatMessage.message, JSON)  # 转换为JSON类型  
                            .op('->')('customerInfo')  # 提取customerInfo对象  
                            .op('->>')('id'),         # 提取id字段  
                            ''  # 空值处理 
                            ) 

        # 如果没有传入 expert_id，则从 AppChatSession 查询 cs_id做为专家id
        if expert_id is None or expert_id == "":
            # 先执行查询，返回 expIdResult 对象
            expIdResult = session_info = await db.execute(
                select(AppChatSession.info)
                .where(AppChatSession.id == model.session_id)
            )
            session_info = expIdResult.scalar()#取值，不能直接在协程中使用scalar()或all()
            if session_info:
                expert_id = str(session_info.get("cs_id"))  # 假设 info 是 JSON 字段

        # 查用户和专家的所有相关session_id
        sessionIdListSql = (
            select(AppChatSession.id).where(
                AppChatSession.is_delete == 0,
                AppChatSession.user_id == user_id,
                cast(AppChatSession.info['cs_id'], String) == str(expert_id)
            )
            # .distinct()  # 去重
        )
        # 执行查询，获取 session_id 列表
        session_ids_result = await db.execute(sessionIdListSql)
        session_ids = [row[0] for row in session_ids_result]  # 转换为列表

        query = select(AppChatMessage).where(
            #过同一sessionid的对话
            AppChatMessage.session_id.in_(session_ids),
            #过滤该用户（可能发给多人）与该专家发出的（用户已通过sessionid过滤唯一）对话
            or_(

                AppChatMessage.user_id == user_id if user_id else True,
                AppChatMessage.user_id == expert_id if expert_id else True,
            ),
            #【ai消息过滤，转入单独接口，过滤掉后无法加载agent报告等消息】
            or_(
                AppChatMessage.sender == "user",
                AppChatMessage.sender == "service",
            ),
            #过滤用户发给该专家的一对一消息
            json_condition == expert_id if expert_id else True#过滤message 字段customerInfo下id为expert_id的用户（即与该专家有交互的记录）
            
        ).order_by(AppChatMessage.create_time.desc())

        return await PageUtil.paginate(db, query, model.page_num, model.page_size, is_page)

    @classmethod
    async def query_chat_history(
            cls,
            db: AsyncSession,
            user_id: str,
            model: AppMessageQueryModel,
            is_page: bool = True
    ):
        assert model and model.session_id, 'session_id is required'
        query = select(AppChatMessage).where(
            AppChatMessage.user_id == user_id if user_id else True,
            AppChatMessage.session_id == model.session_id,
        ).order_by(AppChatMessage.create_time.desc())
        return await PageUtil.paginate(db, query, model.page_num, model.page_size, is_page)


    #PC-专家端取历史消息
    @classmethod
    async def query_chat_history_admin(
            cls,
            db: AsyncSession,
            model: AppMessageQueryModel,
            is_page: bool = True,
            user_id: str = None,
            expert_id: str = None,
    ) -> Union[Sequence[AppSessionModel], PageRespModel[AppSessionModel]]:
        # print("==111===专家端：入参打印 user_id ==",user_id)
        assert model and model.session_id, 'session_id is required'#session_id为空

        #定义查询条件：提取跟专家有关的消息，message字段中customerInfo中id为expert_id的记录
        json_condition = func.coalesce(
                            cast(AppChatMessage.message, JSON)  # 转换为JSON类型
                            .op('->')('customerInfo')  # 提取customerInfo对象
                            .op('->>')('id'),         # 提取id字段
                            ''  # 空值处理
                            )
        query = select(
            AppChatMessage, AppUser, AppChatSession, AppAgent
        ).join(
            AppChatSession, AppChatMessage.session_id == AppChatSession.id
        ).join(
            AppUser, AppChatSession.user_id == AppUser.id
        ).join(
            AppAgent, AppChatSession.agent_id == AppAgent.id
        ).where(
            #过滤某用户有关的会话
            AppChatSession.user_id == user_id if user_id else True,
            AppChatSession.is_delete == 0,
            #过滤某用户该专家的所有消息
            or_(
                AppChatMessage.user_id == user_id if user_id else True,
                AppChatMessage.user_id == expert_id if expert_id else True,
            ),
            #会话session_id过滤
            AppChatMessage.session_id == model.session_id,
            #过滤ai消息，只保留用户和专家的消息
            or_(
                AppChatMessage.sender == 'user',
                AppChatMessage.sender == 'service',
            )
        ).order_by(AppChatMessage.create_time.asc())

        return await PageUtil.paginate(db, query, model.page_num, model.page_size, is_page,
                                       row_callback=AppMessageAdminModel.from_models_admin)
    
    # #PC-备-专家端取历史消息-非一对一
    # @classmethod
    # async def query_chat_history_admin(
    #         cls,
    #         db: AsyncSession,
    #         model: AppMessageQueryModel,
    #         user_id: str = None,
    #         is_page: bool = True
    # ) -> Union[Sequence[AppSessionModel], PageRespModel[AppSessionModel]]:
    #     # print("==111===专家端：入参打印 user_id ==",user_id)
    #     assert model and model.session_id, 'session_id is required'
    #     query = select(
    #         AppChatMessage, AppUser, AppChatSession, AppAgent
    #     ).join(
    #         AppChatSession, AppChatMessage.session_id == AppChatSession.id
    #     ).join(
    #         AppUser, AppChatSession.user_id == AppUser.id
    #     ).join(
    #         AppAgent, AppChatSession.agent_id == AppAgent.id
    #     ).where(
    #         AppChatMessage.user_id == user_id if user_id else True,
    #         AppChatMessage.session_id == model.session_id,
    #     ).order_by(AppChatMessage.create_time.asc())
    #     return await PageUtil.paginate(db, query, model.page_num, model.page_size, is_page,
    #                                    row_callback=AppMessageAdminModel.from_models_admin)
    
    #【未用，与用户端共用逻辑】专家端取历史消息-一对一
    # @classmethod
    # async def query_expert_to_user_chat_history_detail():
    #     pass


    @classmethod
    async def update_message(cls, db: AsyncSession, param: dict):
        assert 'id' in param, 'id is required'
        if 'update_time' not in param or param['update_time'] is None:
            param['update_time'] = datetime.now()
        await db.execute(update(AppChatMessage), [param])

    @classmethod
    async def query_session_list_admin(cls, db: AsyncSession, model: AppSessionNewQueryModel,
                                       current_user: UserInfoModel,
                                       is_page: bool = True):
        # 构建基础查询条件
        conditions = [
            AppChatSession.user_id == model.user_id if model.user_id else True,
            AppChatSession.id == model.id if model.id else True,
            AppUser.phonenumber == model.phonenumber if model.phonenumber else True,
            AppCompany.company_name.like(f'%{model.company_name}%') if model.company_name else True,
            AppChatSession.session_name.like(f'%{model.key}%') if model.key else True,
            AppChatSession.agent_id == model.agent_id if model.agent_id else True,
            AppChatSession.type == model.type if model.type else True,
        ]

        # 如果不是管理员，添加当前用户过滤条件
        # if current_user and current_user.role_ids != '1':
        if current_user and str(current_user.role_ids) != '1':
            # 先查询与当前咨询师有过BANK会话的用户ID列表
            bank_users_result = await db.execute(
                select(
                    AppChatSession.user_id.distinct()
                ).where(
                    AppChatSession.type == 'BANK',
                    AppChatSession.info['cs_id'].as_string() == str(current_user.user_id)
                )
            )
            bank_users = bank_users_result.scalars().all()

            if bank_users:
                # 只查询这些用户的会话
                conditions.extend([
                    AppChatSession.user_id.in_(bank_users),
                    AppChatSession.info['cs_id'].as_string() == str(current_user.user_id)
                    # AppChatSession.info['cs_id'].as_integer() == current_user.user_id
                ])
            else:
                # 如果没有符合条件的用户，确保查询返回空结果
                conditions.append(False)

        query = (select(
            AppChatSession, AppUser, AppCompany, SysUser
        ).join(
            AppUser, AppChatSession.user_id == AppUser.id
        ).outerjoin(
            AppCompany, AppChatSession.company_id == AppCompany.id
        ).outerjoin(
            SysUser,
            # AppChatSession.info['cs_id'].as_integer() == SysUser.user_id
            AppChatSession.info['cs_id'].as_string() == SysUser.user_id.cast(String)
        ).where(
            *conditions
        ).order_by(
            AppChatSession.update_time.desc()
        ))

        def row_callback(result):
            return [AppSessionAdminModels.from_new_models(*x) for x in result]

        return await PageUtil.paginate(db, query, model.page_num, model.page_size, is_page, row_callback=row_callback)

    #专家端聊天用户列表-PC
    @classmethod
    async def query_chat_list(cls, query_db: AsyncSession, user_id: str):
        return (
            await query_db.execute(
                select(
                    AppChatSession.id,
                    AppChatSession.user_id,
                    func.max(AppChatSession.update_time),
                    AppUser.phonenumber,
                    AppUser.avatar,
                    AppUser.user_name,
                ).join(
                    AppChatMessage, AppChatSession.id == AppChatMessage.session_id
                ).join(
                    AppUser, AppChatSession.user_id == AppUser.id
                ).where(
                    AppChatMessage.user_id == user_id,
                    AppChatSession.is_delete == 0,
                    AppChatMessage.sender == 'user',
                ).group_by(
                    AppChatSession.id,
                    AppChatSession.user_id,
                    AppChatSession.session_name,
                    AppChatSession.company_id,
                    AppChatSession.type,
                    AppUser.phonenumber,
                    AppUser.avatar,
                    AppUser.user_name,
                )
            )
        ).all()

    #专家端聊天用户列表-一对一
    #入参：专家id
    @classmethod
    async def query_expert_chat_list(cls, query_db: AsyncSession, expert_id: str):
        #定义查询条件：提取跟专家有关的消息，message字段中customerInfo中id为expert_id的记录
        json_condition = func.coalesce(  
                            cast(AppChatMessage.message, JSON)  # 转换为JSON类型  
                            .op('->')('customerInfo')  # 提取customerInfo对象  
                            .op('->>')('id'),         # 提取id字段  
                            ''  # 空值处理  
                        ) 
        sqlResult =  (
            await query_db.execute(
                select(
                    AppChatSession,
                    AppChatMessage,
                    AppUser,
                ).join(
                    AppChatMessage, AppChatSession.id == AppChatMessage.session_id
                ).join(
                    AppUser, AppChatSession.user_id == AppUser.id
                ).where(
                    AppChatSession.is_delete == 0,
                    or_(
                        AppChatMessage.user_id == expert_id,#专家收到的
                        json_condition == expert_id#和专家有关的消息，包括发出的和收到的 sender为uer为用户发给专家，service为专家发给用户
                        )
                    # AppChatMessage.sender == 'user',
                ).order_by(AppChatMessage.create_time.desc())  # 添加时间倒序排序
                
            )
            #加角色(无这个表信息？)
            #机构信息：在AppChatSession表里，通过AppChatSession的info字段里
        ).all()
        return sqlResult
    
    @classmethod
    async def query_session_agent_list(
            cls, db: AsyncSession, user_id: str, model: BasePageModel, is_page: bool = True
    ) -> PageRespModel[AppGroupedMessageModel] | list[AppGroupedMessageModel]:
        # 定义别名
        acm = aliased(AppChatMessage)
        acs = aliased(AppChatSession)
        aa = aliased(AppAgent)

        # 子查询：NORMAL 类型，按 agent_id 分组取最新消息
        normal_subquery = (
            select(
                acm.id.label('message_id'),
                acm.session_id.label('session_id'),
                acm.create_time.label('message_create_time'),
                acs.agent_id.label('agent_id'),
                aa.agent_name.label('agent_name'),
                acm.message.label('message'),
                acm.message_type.label('message_type'),
                acs.type.label('type'),
                acs.session_name.label('session_name'),
                literal(None).cast(Integer).label('user_id'),
                func.row_number().over(
                    partition_by=acs.agent_id,
                    order_by=acm.create_time.desc()
                ).label('rn')
            )
            .select_from(acm)
            .join(acs, acm.session_id == acs.id)
            .join(aa, aa.id == acs.agent_id)
            .where(and_(acs.type == 'NORMAL', acs.user_id == user_id))
        ).subquery('normal_subquery')

        # 子查询：BANK 类型，按 session_id 分组取最新消息
        bank_subquery = (
            select(
                acm.id.label('message_id'),
                acm.session_id.label('session_id'),
                acm.create_time.label('message_create_time'),
                acs.agent_id.label('agent_id'),
                aa.agent_name.label('agent_name'),
                acm.message.label('message'),
                acm.message_type.label('message_type'),
                acs.type.label('type'),
                acs.session_name.label('session_name'),
                acs.info['cs_id'].as_integer().label("user_id"),
                func.row_number().over(
                    partition_by=acm.session_id,
                    order_by=acm.create_time.desc()
                ).label('rn')
            )
            .select_from(acm)
            .join(acs, acm.session_id == acs.id)
            .join(aa, aa.id == acs.agent_id)
            .where(and_(acs.type == 'BANK', acs.user_id == user_id))
        ).subquery('bank_subquery')

        # 主查询：合并两个子查询的结果
        final_query = (
            select(normal_subquery.columns).where(normal_subquery.c.rn == 1)
            .union_all(
                select(bank_subquery.columns).where(bank_subquery.c.rn == 1)
            )
        )

        def to_model_list(result):
            return [AppGroupedMessageModel.model_construct(
                message_id=x[0], session_id=x[1], message_create_time=x[2],
                agent_id=x[3], agent_name=x[4], message=x[5], message_type=x[6],
                type=x[7], session_name=x[8], user_id=x[9]) for x in result
            ]

        return await PageUtil.paginate(db, final_query, model.page_num, model.page_size, is_page, to_model_list)

    @classmethod
    async def query_content_count(cls, db: AsyncSession, session_id, content=None):
        if not content:
            content = "尊敬的客户，您好！很高兴为您服务，请问有什么可以为您效劳呢？尽管吩咐"

        stmt = select(func.count()).where(
            AppChatMessage.session_id == session_id,
            AppChatMessage.sender == "service",
            AppChatMessage.message.json_column["content"].astext.contains(content)
        )

        result = await db.execute(stmt)
        count = result.scalar() or 0

        return count
