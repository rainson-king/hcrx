from http import HTTPStatus

from fastapi import APIRouter, Depends, Request, Path, Query, Body
from utils.response_util import ResponseUtil
from config.get_db import get_db
from module_app.service.app_chat_service import AppChatService # 专家聊天用户列表
from sqlalchemy import cast
from sqlalchemy.dialects.postgresql import JSON 
from sqlalchemy.ext.asyncio import AsyncSession  # 专家聊天用户列表
from sqlalchemy.orm import class_mapper
from module_app.dao.app_chat_dao import AppChatDao#聊天消息表CRUD dao层
from module_app.service.app_agent_service import AppAgentService
from module_app.entity.do.app_session_do import AppChatSession#聊天消息表entity层
import asyncio
import json
#PC端测试
from utils.page_util import PageRespModel
from module_app.entity.vo.app_chat_vo import AppMessageQueryModel
from module_admin.service.login_service import LoginService
from module_admin.entity.vo.user_vo import UserModel

from utils.log_util import logger

#==处理历史消息service==
class ChatHistoryService:
    def __init__(self):
        pass
    
    
    @staticmethod
    def _build_message_preview(message):
        """
        把一条数据库里的 message 变成前端好展示的预览文案
        优先级：
        1. REPORT_AUTH -> 固定文案
        2. 顶层 MESSAGE + 内层 payload.type == image -> 图片
        3. 再看数据库字段 message_type -> file / image
        4. 否则就保持原样
        """
        msg_dict = message.message or {}
        # 拷一份，别直接改原始的，避免影响后面入库/日志
        preview = dict(msg_dict)

        # 0. 先取一下面向DB的类型
        db_type = str(getattr(message, "message_type", "")).lower()
        is_inner_image = False  # 标记一下后面别被覆盖

        # 1. 报告授权，最高优先级
        if msg_dict.get("type") == "REPORT_AUTH":
            preview["content"] = "申请报告授权..."
            return preview

        # 2. 顶层是普通 MESSAGE，要看看里面是不是图片
        if msg_dict.get("type") == "MESSAGE":
            inner = msg_dict.get("content")
            inner_obj = None
            if isinstance(inner, str):
                try:
                    inner_obj = json.loads(inner)
                except Exception:
                    inner_obj = None
            elif isinstance(inner, dict):
                inner_obj = inner

            if isinstance(inner_obj, dict) and str(inner_obj.get("type", "")).lower() == "image":
                # ✅ 真正的业务场景：外层MESSAGE，里层是图片payload
                preview["content"] = "收到一张图片..."
                is_inner_image = True

        # 3. 如果上面已经确认是“内层图片”，就不要再被 DB 的 file 覆盖了
        if not is_inner_image:
            if db_type == "file":
                preview["content"] = "收到一份文件..."
            elif db_type == "image":
                preview["content"] = "收到一张图片..."
        
        return preview


    def as_dict(model):
        """将 SQLAlchemy 模型对象转换为字典"""
        return {
            column.key: getattr(model, column.key)
            for column in class_mapper(model.__class__).mapped_table.c
        }    
    #取最近一条消息和最更新时间接口
    #参数：用户id,专家id
    @classmethod
    async def getLastMessage(cls, query_db: AsyncSession, userId:str, expertId:str):
        #取该用户的所有对话session
        chatDatas = await AppChatDao.get_last_message(query_db,userId,expertId)#
        # 调试日志：打印获取到的原始 content，确认包含所需信息
        try:
            _msg, _sess = chatDatas
            _raw = None
            if hasattr(_msg, 'message') and isinstance(_msg.message, dict):
                _raw = _msg.message.get('content')
            # 避免日志过长：转成字符串后截断
            _raw_str = str(_raw)
            if len(_raw_str) > 500:
                _raw_str = _raw_str[:500] + '...'
            logger.info(f"[getLastMessage] content(raw)={_raw_str}")
        except Exception as e:
            logger.info(f"[getLastMessage] content log error: {e}")

        results = []
        # for row in resultData:
        message,session = chatDatas
        preview = cls._build_message_preview(message)

        rsDict = {}
        rsDict["lastMessageInfo"] = preview
        rsDict["lastMessageInfo"]["create_time"] = message.create_time
        rsDict["lastMessageInfo"]["sender"] = message.sender
        rsDict["sessionInfo"] = {
            "sessionId": message.session_id,
            "updateTime": session.update_time
        }
        results.append(rsDict)
        return results
    
    #根据用户id取所有对话过的专家列表
    #参数：用户id
    @classmethod
    async def getChatExpertListByUserId(self,query_db: AsyncSession, userId:str):
        #取该用户的所有对话session
        experts = await AppChatDao.get_chat_expert_list_by_user_id(query_db,userId)
        
        expertList = []
        uniqueExpertIdSet = set()
        
        for row in experts:
            
            session, message, expert,dept,roleId,role = row

            #去重填加专家列表到结果集
            expertUserId = getattr(expert, "user_id", "")
            if len(str(expertUserId))>0 and expertUserId not in uniqueExpertIdSet:
                uniqueExpertIdSet.add(expertUserId)

                # agent信息查询
                agent_obj = await AppAgentService.get_model_by_id(query_db, session.agent_id)
                agent_name = str(agent_obj.agent_name).split(" · ")[-1] if agent_obj.agent_name else ""
                
                expertDict = {
                        "expertId":getattr(expert, "user_id", ""),
                        "deptId":getattr(expert, "dept_id", ""),
                        "deptName":getattr(dept, "dept_name", ""),
                        "nickName":getattr(expert, "nick_name", ""),
                        "avatar":getattr(expert,"avatar",""),
                        "phonenumber":getattr(expert, "phonenumber", ""),
                        "email":getattr(expert, "email", ""),
                        "sex":getattr(expert, "sex", ""),
                        "status":getattr(expert, "status", "0"),
                        "roleId":getattr(roleId, "role_id", ""),
                        "roleName":getattr(role, "role_name", ""),
                        "agentName":agent_name,
                        "lastMessageInfo":None,
                        "sessionInfo":None
                    }
                #//角色id sys_user_role表、角色名称 sys_role表?,//message要重新组装一下，加入是接收还是发送标记。
                expertList.append(expertDict)

        # #改为串行拼接，并行共用数据库连接会报错
        for expert in expertList:
            messages = await self.getLastMessage(query_db, userId, str(expert["expertId"]))
            if len(messages) > 0:
                expert["lastMessageInfo"] = messages[0]["lastMessageInfo"]
                expert["sessionInfo"] = messages[0]["sessionInfo"]
    
        return expertList

    #对话详情展开
    #参数：用户id,专家id
    @classmethod
    async def getUserToExpertChatDetail(self,query_db: AsyncSession, userId:str, expertId:str):
        #取该用户的所有对话session
        chatDatas = await AppChatDao.get_user_to_expert_chat_detail(query_db,userId, expertId)#

        return chatDatas
    
    #专家端列表
    #入参：专家id
    @classmethod
    async def query_expert_chat_list(cls, query_db: AsyncSession, expert_id: str):#cls换成self
        sqlResult = await AppChatDao.query_expert_chat_list(query_db, expert_id)
        
        resultList = [] 
        uniqueUserIdSet = set()#唯一用户id集合
        for row in sqlResult:
            session,message,appuser = row
            if len(str(uniqueUserIdSet))>0 and session.user_id not in uniqueUserIdSet:#按照用户名过滤去重
                uniqueUserIdSet.add(session.user_id)              

                userName = appuser.user_name
                phonenumber = appuser.phonenumber
                # 手机号中间四位替换
                if len(userName) == 11:
                    userName = userName[:3] + "****" + userName[7:]
                if len(phonenumber) == 11:
                    phonenumber = phonenumber[:3] + "****" + phonenumber[7:]

                # 统一最新消息预览，与 getLastMessage 保持一致
                preview = cls._build_message_preview(message)
                lastMessageInfo = dict(cls._build_message_preview(message))
                lastMessageInfo["create_time"] = message.create_time
                lastMessageInfo["sender"] = message.sender

                # agent信息查询
                agent_obj = await AppAgentService.get_model_by_id(query_db, session.agent_id)
                agent_name = str(agent_obj.agent_name).split(" · ")[-1] if agent_obj.agent_name else ""

                rsDict = {
                    "userId": session.user_id, 
                    "agentName": agent_name,
                    "userName": userName,
                    "avatar": appuser.avatar, 
                    "phonenumber": phonenumber,
                    # "companyInfo":getattr(session.info, "company", {}).get("companyName",""),
                    "companyInfo":session.info.get("company") if session.info else None,
                    "lastMessageInfo": lastMessageInfo,
                    "sessionInfo": {
                        "sessionId": session.id, 
                        "updateTime":session.update_time
                        },
                    }
                resultList.append(rsDict)
        return resultList

    #专家端详情
    @classmethod
    async def getExpertToUserChatDetail(cls, db: AsyncSession, userId:str, expertId:str):
        # return await AppChatDao.query_expert_to_user_chat_history_detail(db, model=model, is_page=is_page)
        #与用户端共用聊天详情dao层逻辑
        chatDatas = await AppChatDao.get_user_to_expert_chat_detail(db,userId, expertId)#

        return chatDatas


