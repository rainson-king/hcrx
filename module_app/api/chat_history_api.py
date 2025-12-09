from http import HTTPStatus

from fastapi import APIRouter, Depends, Request, Path, Query, Body
from utils.response_util import ResponseUtil
from config.get_db import get_db
from module_app.service.app_chat_service import AppChatService  # 专家聊天用户列表
from module_app.service.chat_history_service import ChatHistoryService  # 专家一对一聊天用户列表
from sqlalchemy import cast
from sqlalchemy.dialects.postgresql import JSON
from sqlalchemy.ext.asyncio import AsyncSession  # 专家聊天用户列表
from sqlalchemy.orm import class_mapper
from module_app.dao.app_chat_dao import AppChatDao  # 聊天消息表CRUD dao层
from module_app.entity.do.app_session_do import AppChatSession  # 聊天消息表entity层
import asyncio
import json
# PC端测试
from utils.page_util import PageRespModel
from module_app.entity.vo.app_chat_vo import AppMessageQueryModel
from module_admin.service.login_service import LoginService
from module_admin.entity.vo.user_vo import UserModel

chatHistoryApi = APIRouter(prefix='/chatHistory')


# dev环境获取聊天列表
# https://admin.dev.22ies.com/api/system/app/chat/message/query?sessionId=5985fc6a888a11f0a7f736d82da23d77

# 临时测试
# 本地查看http://localhost:9099/chatHistory/t1
@chatHistoryApi.get("/t1")
async def getChatUsers(query_db: AsyncSession = Depends(get_db)):
    # testStr1 = "hello fastApi"
    # return ResponseUtil.success(data=testStr1)
    d = await AppChatService.query_chat_list(query_db, str("129"))
    return ResponseUtil.success(data=d)


# #测试专家端历史消息-PC【未测通】
# from utils.page_util import PageRespModel
# from module_app.entity.vo.app_chat_vo import AppMessageQueryModel
# from module_admin.service.login_service import LoginService
# from module_admin.entity.vo.user_vo import UserModel
# @chatHistoryApi.get("/message/query", summary="查询会话历史记录", response_model=PageRespModel[dict])
# async def query_chat_history(
#         model: AppMessageQueryModel = Depends(AppMessageQueryModel.as_query),
#         query_db: AsyncSession = Depends(get_db),
#         _: UserModel = Depends(LoginService.get_current_user_basic),
# ):
#     chatHistoryServiceObj = ChatHistoryService()
#     return ResponseUtil.success(
#         data=await chatHistoryServiceObj.query_chat_history_admin(
#             db=query_db,
#             model=model,
#             is_page=False
#         ),
#         msg="success"
#     )

# ==历史消息-
# 取最近一条消息和最更新时间接口
@chatHistoryApi.get("/getLastMessage")
async def getLastMessage(
        query_db: AsyncSession = Depends(get_db),
        userId: str = Query(default="e25ad2a882e111f0b34e5a7c7bacd28b", description="用户ID"),
        expertId: str = Query(default="129", description="专家ID")
):
    # 当前用户
    # current_user: CurrentUserModel = Depends(LoginService.get_current_user)
    # str(current_user.user.user_id)

    chatHistoryServiceObj = ChatHistoryService()
    d = await chatHistoryServiceObj.getLastMessage(query_db, userId, expertId)  #
    return ResponseUtil.success(data=d)


# ==用户端接口==
# 取用户聊天专家列表
@chatHistoryApi.get("/getChatToExpertList", summary="用户-获取专家对话列表")
async def getChatToExpertList(
        query_db: AsyncSession = Depends(get_db),
        userId: str = Query(description="用户ID")
):
    # 当前用户
    # current_user: CurrentUserModel = Depends(LoginService.get_current_user)
    # str(current_user.user.user_id)

    chatHistoryServiceObj = ChatHistoryService()
    d = await chatHistoryServiceObj.getChatExpertListByUserId(query_db, userId)  #
    return ResponseUtil.success(data=d)


# 用户聊天详情展开
# 参数：用户id,专家id（测试专家id：129、117、127）
@chatHistoryApi.get("/getUserChatDetail")
async def getUserChatDetail(
        query_db: AsyncSession = Depends(get_db),
        userId: str = Query(default="e25ad2a882e111f0b34e5a7c7bacd28b", description="用户ID"),
        expertId: str = Query(default="129", description="专家ID")
):
    # 当前用户
    # current_user: CurrentUserModel = Depends(LoginService.get_current_user)
    # str(current_user.user.user_id)

    chatHistoryServiceObj = ChatHistoryService()
    d = await chatHistoryServiceObj.getUserToExpertChatDetail(query_db, userId, expertId)  #
    return ResponseUtil.success(data=d)


# ==历史消息-
# ==专家端接口==
# 列表
@chatHistoryApi.get("/expertChatList", summary="专家-获取与用户的对话列表")
async def expertChatList(
        query_db: AsyncSession = Depends(get_db),
        expertId: str = Query(default="129", description="专家ID")
):
    # 当前用户
    # current_user: CurrentUserModel = Depends(LoginService.get_current_user)
    #
    chatHistoryServiceObj = ChatHistoryService()
    d = await chatHistoryServiceObj.query_expert_chat_list(query_db, expertId)  # str(current_user.user.user_id)
    return ResponseUtil.success(data=d)


# 专家聊天详情展开
# 参数：用户id,专家id
# （
# 测试用户id号：e25ad2a882e111f0b34e5a7c7bacd28b
# 测试专家id：129
# ）
@chatHistoryApi.get("/getExpertChatDetail")
async def getUserChatDetail(
        query_db: AsyncSession = Depends(get_db),
        userId: str = Query(default="e25ad2a882e111f0b34e5a7c7bacd28b", description="用户ID"),
        expertId: str = Query(default="129", description="专家ID")
):
    # 当前用户
    # current_user: CurrentUserModel = Depends(LoginService.get_current_user)
    # str(current_user.user.user_id)

    chatHistoryServiceObj = ChatHistoryService()
    d = await chatHistoryServiceObj.getExpertToUserChatDetail(query_db, userId, expertId)  #
    return ResponseUtil.success(data=d)

