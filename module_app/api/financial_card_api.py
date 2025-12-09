from http import HTTPStatus

from fastapi import APIRouter, Depends, Request, Path, Query, Body
from utils.response_util import ResponseUtil
from config.get_db import get_db
from module_app.service.app_chat_service import AppChatService  # 专家聊天用户列表
from module_app.service.financial_card_service import FinancialCardService  # 融资卡片 业务逻辑
from sqlalchemy.ext.asyncio import AsyncSession  # 专家聊天用户列表
import json
from langchain_deepseek import ChatDeepSeek
# ==大模型相关
from openai import OpenAI
# 通义
# import dashscope
# from dashscope import Generation
from module_app.dao.app_financial_card_dao import AppFinancialCardDao  # 融资卡片 数据库操作逻辑
from module_app.dao.app_financial_card_dao import AppFinancialCardDao
from module_app.entity.do.app_financial_card_do import AppFinancialCard
from module_app.entity.vo.app_financial_card_vo import ClickProductReqModel, CreateAppFinancialCardModel, AppFinancialCardQueryModel, GetCardListRequest
from module_app.service.app_user_service import AppUserService
from module_app.entity.vo.app_chat_vo import AppSessionModel, AppMessageModel, AppSessionUpdateModel, \
    AppSessionQueryModel, AppMessageQueryModel, TtsModel
from module_app.entity.vo.app_user_vo import AppUserModel
import uuid
from datetime import datetime, timedelta
from utils.log_util import logger

financialCardApi = APIRouter(prefix='/financialCard')


@financialCardApi.get("/sendFinancialQuestion", summary="融资卡片对话，首次请求")
async def sendFinancialQuestion(
        query_db: AsyncSession = Depends(get_db),
        current_user: AppUserModel = Depends(AppUserService.get_current_app_user)
):
    # 消息id取uuid
    messageId = str(uuid.uuid4().hex)
    sessionId = str(uuid.uuid4().hex)
    AIquery = f'''您好！我是企小叮，您的智能融资顾问，很高兴为您服务，提供一站式解决融资方案，为了更好地了解您的企业情况，并为方便您匹配合适的融资方案，我需要咨询您几个问题。\n\n'''

    # 查询用户的已有卡片信息，获取下一个问题
    isComplete, msg = await FinancialCardService.get_next_ask(query_db, current_user.id)
    if isComplete == 1:
        AIquery = msg
    else:
        AIquery += msg

    # 创建融资消息收集首条消息
    app_message_dict = {
        "message": {
            "type": "FINANCING_CARD",
            "content": AIquery,
        },
        "agentName": "financing_agent",
        "createTime": datetime.now(),
        "id": messageId,
        "isComplete": isComplete,
        "messageType": "text",
        "sender": "ai",
        "sessionId": sessionId,
        "userId": current_user.id,
    }
    return ResponseUtil.success(data=app_message_dict)


@financialCardApi.get("/getCardByUserId", summary="获取用户融资卡片")
async def getCardsByUserId(
        query_db: AsyncSession = Depends(get_db),
        userId: str = Query(description="用户ID"),
        current_user: AppUserModel = Depends(AppUserService.get_current_app_user)
):
    """
    #测试用户id:e25ad2a882e111f0b34e5a7c7bacd28b
    根据用户ID查询融资卡片信息
    """
    try:
        financial_service = FinancialCardService()
        card_info = await financial_service.getFinancialCardsByUserId(query_db, userId)
        if not card_info or len(card_info) == 0 :
            card_info = None
        return ResponseUtil.success(data=card_info)
    except Exception as e:
        return ResponseUtil.error(msg=str(e))

@financialCardApi.post("/getFinancialInfo", summary="融资卡片收集对话接口")
async def getFinancialInfo(
        query_db: AsyncSession = Depends(get_db),
        current_user: AppUserModel = Depends(AppUserService.get_current_app_user),
        sessionId: str = Body(description="会话ID"),
        userAnswer: list = Body(default=[], description="对话上下文"),
        invalidNum: int = Body(default=0, description="无效次数")
):
    # 创建一条消息id
    messageId = str(uuid.uuid4().hex)

    # 分析用户消息
    financialInfoObj = FinancialCardService()
    rsCard = await financialInfoObj.analysisMsg(query_db, userAnswer, current_user.id, invalidNum)
    logger.info(f"==分析结果：==rsCard:{rsCard}")

    isCompleteTag = rsCard["isComplete"]
    isRefuseTag = rsCard["isRefuse"]
    resInvalidNum = rsCard["invalidNum"]
    AIAnswer = rsCard["msgCollectMore"]

    if isinstance(rsCard, dict) and "userAnswer" in rsCard:
        # 将融资信息保存到数据库
        payload = rsCard.get("merged_info") or rsCard.get("userAnswer")
        save_result = await financialInfoObj.saveFinancialCard(query_db, payload, current_user.id, isCompleteTag)
    else:
        AIAnswer = "分析融资信息失败"

    # 返回格式修改，是一个对话messages，
    app_message_dict = {
        "message": {
            "type": "FINANCING_CARD",
            "content": AIAnswer,
            "isCompleteTag": isCompleteTag,
            "isRefuseTag": isRefuseTag,
            "invalidNum": resInvalidNum,
        },
        "agentName": "financing_agent",
        "createTime": datetime.now(),
        "id": messageId,
        "messageType": "text",
        "sender": "ai",
        "sessionId": sessionId,
        "userId": current_user.id,
    }

    return ResponseUtil.success(data=app_message_dict)


@financialCardApi.post("/getUserCardList", summary="获取推荐用户融资卡片列表")
async def getUserCardList(
        params: GetCardListRequest,
        query_db: AsyncSession = Depends(get_db),
        current_user: AppUserModel = Depends(AppUserService.get_current_app_user),
):
    # 非专家 返回空列表
    if current_user.expert_id == 0 or not current_user.expert_id:
        return ResponseUtil.success(data={"data": []})
    else:
        expert_id = current_user.expert_id
        data = await FinancialCardService.get_user_card_list(query_db, expert_id, params.maxNum or 3)
        return ResponseUtil.success(data={"data": data})

@financialCardApi.post("/saveClickProduct", summary="记录用户点击产品操作")
async def save_click_product(
        model: ClickProductReqModel = Body(..., description='用户点击产品对象'),
        query_db: AsyncSession = Depends(get_db),
        current_user: AppUserModel = Depends(AppUserService.get_current_app_user),
):
    await FinancialCardService.saveClickProduct(query_db, model, current_user)
    return ResponseUtil.success()
