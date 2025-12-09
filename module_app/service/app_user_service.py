import asyncio
import json
import os
import random
from datetime import datetime, time, timedelta
from typing import Optional
from venv import logger

import jwt
import httpx
from fastapi import Depends, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jwt import InvalidTokenError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.functions import next_value
from starlette.websockets import WebSocket

from config.database import AsyncSessionLocal
from config.enums import RedisInitKeyConfig
from config.env import JwtConfig, WechatConfig
from exceptions.exception import LoginException, AuthException, ServiceException, PermissionException
from module_admin.dao.activity_dao import ActivityDao
from module_admin.dao.dict_dao import DictDataDao
from module_admin.entity.vo.common_vo import BasePageModel
from module_admin.entity.vo.user_vo import SmsLoginModel
from module_admin.service.login_service import LoginService
from module_admin.entity.vo.user_vo import CurrentUserModel, UserInfoModel
from module_app.dao.app_user_dao import AppUserDao
from module_app.entity.do.app_user_do import AppUser, AppUserInvite
from module_app.entity.vo.app_user_vo import AppUserCallbackReqModel, AppUserCallbackResModel, AppUserInfoReqModel, AppUserInviteQueryModel, AppUserInviteTotalResModel, EditAppUserModel, AppUserModel, AppUserQueryModel, AppUserExtendModel, \
    AppUserExtendUpdateModel, CurrentAppUserModel, AppUserEnterCheckModel, AppUserEnterCompany, AppUserEnterPerson
from utils.common_util import AssertUtil, get_redis_config, get_uuid
from utils.log_util import logger
import uuid

oauth2_scheme = HTTPBearer(description="小程序调用python需要提供")


class AppUserService:

    @classmethod
    async def login_by_openid(
            cls, query_db: AsyncSession,
            openid: str
    ) -> AppUser:
        """
        根据openid查询用户信息
        :param query_db:
        :param openid:
        :return:
        """
        wechat_user = await AppUserDao.get_by_open_id(query_db, openid)
        if not wechat_user:
            raise LoginException(data='', message='用户不存在')
        if not wechat_user.user_id:
            raise LoginException(data='', message='用户不存在')
        user = await AppUserDao.get_user_by_id(query_db, wechat_user.user_id)
        if not user:
            raise LoginException(data='', message='系统内部错误,请联系管理员')
        if user.status == 0:
            raise LoginException(data='', message='用户不存在')
        return user

    @classmethod
    async def do_login(cls, db: AsyncSession, app_user: AppUser, **kwargs):
        from server import redis_instance as redis
        access_token_expires = timedelta(minutes=JwtConfig.jwt_expire_minutes)
        session_id = get_uuid()
        access_token = await LoginService.create_access_token(
            data={
                'user_id': app_user.id,
                'user_name': app_user.user_name,
                'phone': app_user.phonenumber,
                'session_id': session_id,
                **kwargs
            },
            expires_delta=access_token_expires
        )
        same_time_login = await get_redis_config("sys.wechat.same_time_login", "1")
        redis_key = f'{RedisInitKeyConfig.ACCESS_TOKEN.key}:app_{session_id if same_time_login else app_user.id}'
        await redis.set(redis_key, access_token, ex=timedelta(minutes=JwtConfig.jwt_redis_expire_minutes))
        await AppUserService.edit_user(db, EditAppUserModel(id=app_user.id, login_date=datetime.now()))
        return access_token

    @classmethod
    async def do_logout(cls, token: str) -> CurrentAppUserModel:
        """
        登出
        :param db:
        :param session_id:
        :return:
        """
        from server import redis_instance as redis
        current_user = await cls.get_current_app_user_by_query_token(token)
        session_id = current_user.session_id
        same_time_login = await get_redis_config("sys.wechat.same_time_login", "1")
        redis_key = f'{RedisInitKeyConfig.ACCESS_TOKEN.key}:app_{session_id if same_time_login else current_user.id}'
        await redis.delete(redis_key)
        return current_user

    @classmethod
    async def logout(
            cls,
            credentials: Optional[HTTPAuthorizationCredentials] = Depends(oauth2_scheme),
    ) -> CurrentAppUserModel:
        token = credentials.credentials
        return await cls.do_logout(token)

    @classmethod
    async def login_by_unionid(
            cls, query_db: AsyncSession,
            union_id: str
    ) -> AppUser:
        wechat_user = await AppUserDao.get_by_union_id(query_db, union_id)
        if not wechat_user:
            raise LoginException(data='', message='用户不存在')
        if not wechat_user.user_id:
            raise LoginException(data='', message='用户不存在')
        user = await AppUserDao.get_user_by_id(query_db, wechat_user.user_id)
        if not user:
            raise AuthException(data='', message='系统内部错误,请联系管理员')
        if user.status == 0:
            raise LoginException(data='', message='用户不存在')
        return user

    @classmethod
    async def update_union_id_by_openid(cls, query_db: AsyncSession, openid: str, union_id: str):
        wechat_user = await AppUserDao.get_by_open_id(query_db, openid)
        if not wechat_user:
            return
        if wechat_user.wechat_union_id:
            return
        wechat_user.wechat_union_id = union_id
        await query_db.commit()

    @classmethod
    async def edit_user(cls, query_db: AsyncSession, params: EditAppUserModel) -> None:
        """
        修改用户信息
        :param query_db:
        :param params:
        :return:
        """
        try:
            user = await AppUserDao.get_user_by_id(query_db, params.id)
            if params.login_date:
                user.login_date = params.login_date
            if params.avatar:
                user.avatar = params.avatar
            if params.user_name:
                user.user_name = params.user_name
            await query_db.commit()
        except Exception:
            await query_db.rollback()
            logger.exception(f'修改用户信息失败,{params}')
            # raise LoginException(data='', message='系统内部错误,请联系管理员')

    @classmethod
    async def update_app_user_type(cls, query_db: AsyncSession, user_id: str, mobile: str, user_type: int) -> None:
        """
        更新appUser用户类型
        """
        if user_id or mobile:
            try:
                if user_id:
                    user = await AppUserDao.get_user_by_id(query_db, user_id)
                else:
                    user = await AppUserDao.get_by_phone(query_db, mobile)
                
                user.user_type = user_type
                await query_db.commit()
                logger.info(f"更新用户类型成功, user_id:{user_id}, mobile:{mobile}, user_type:{user_type}")
            except Exception:
                await query_db.rollback()
                logger.exception(f"更新用户类型失败, user_id:{user_id}, mobile:{mobile}, user_type:{user_type}")
        else:
            logger.info(f"更新用户类型参数为空, user_id:{user_id}, mobile:{mobile}, user_type:{user_type}")

    @classmethod
    async def register_by_phone(
            cls,
            query_db: AsyncSession,
            phone: str,
            openid: str = None,
            invite_id: str = None,
            union_id: str = None,
            source: int | None = None,
    ) -> (bool, AppUser):
        """
        根据openid和手机号注册用户
        :param request:
        :param query_db:
        :param openid:
        :param phone:
        :param invite_id
        :param union_id
        :return:
        """
        try:
            user_wechat = None
            if union_id:
                user_wechat = await AppUserDao.get_by_union_id(query_db, union_id)
                if not user_wechat:
                    # 如果wechat_user存在
                    user_wechat = await AppUserDao.add_user_wechat(query_db, open_id=openid, union_id=union_id)
                if user_wechat.user_id:
                    # 如果wechat_user存在，但是app_user不存在
                    raise LoginException(data='', message='请先解绑微信,然后重试')
            exists_app_user = await AppUserDao.get_by_phone(query_db, phone)
            add_user = False
            if not exists_app_user:
                # 如果app_user不存在，但是wechat_user存在
                add_user = True
                create_time = datetime.now()
                origin_user = await AppUserDao.get_origin_by_phone(query_db, phone)
                report_count = await get_redis_config('sys.wechat.defaultReportCount') or "1"
                report_count = int(report_count)
                business_count = await get_redis_config('sys.wechat.defaultBusinessReportCount') or "1"
                business_count = int(business_count)
                other_report_count = await get_redis_config('sys.wechat.defaultOtherReportCount') or "1"
                other_report_count = int(other_report_count)
                days = await get_redis_config('sys.wechat.defaultVipExpireTime') or "30"
                days = int(days)
                vip_expire_time = create_time + timedelta(days=days)
                if origin_user:
                    report_count = 0
                    business_count = 0
                    other_report_count = 0
                    vip_expire_time = create_time

                exists_app_user = await AppUserDao.add_user(
                    query_db,
                    phone=phone,
                    create_time=create_time,
                    update_time=create_time,
                    username=await get_redis_config('sys.wechat.defaultNickname') or phone,
                    avatar=await get_redis_config('sys.wechat.defaultAvatar') or "",
                    vip_expire_time=vip_expire_time,
                    report_count=report_count,
                    business_report_count=business_count,
                    other_report_count=other_report_count,
                    source=(source if source is not None else 0)
                )
                if not origin_user:
                    # 增加源用户
                    await AppUserDao.add_user_origin(query_db, exists_app_user, create_time)
                if invite_id:
                    invite_user = await AppUserDao.get_user_by_id(query_db, invite_id)
                    if invite_user:
                        reward_report_count = 0 if origin_user else 1
                        await AppUserDao.add_user_invite(
                            query_db,
                            invite_user=invite_user,
                            new_user=exists_app_user,
                            create_time=create_time,
                            reward_report_count=reward_report_count
                        )
                        if reward_report_count > 0:
                            invite_user.report_count += reward_report_count
                        invite_user.invite_count += 1
            user_id = exists_app_user.id
            if union_id and user_wechat:
                await AppUserDao.edit_user_wechat(query_db, {"id": user_wechat.id, "user_id": user_id})
            await query_db.commit()
            asyncio.create_task(cls._assign_benefits_from_activities_after_register(phone, user_id))
            return add_user, await AppUserDao.get_user_by_id(query_db, user_id)
        except:
            await query_db.rollback()
            logger.exception(f'注册失败,{phone}')
            raise LoginException(data='', message='系统内部错误,请联系管理员')

    @classmethod
    async def _assign_benefits_from_activities_after_register(cls, phone: str, user_id: str):
        from config.database import AsyncSessionLocal
        async with AsyncSessionLocal() as db:
            now = datetime.now()
            activities = await ActivityDao.get_activities_by_phone_and_not_expired(db, phone, now)
            if not activities:
                return

            user = await AppUserDao.get_user_by_phone_and_check_reactivation(db, phone)
            if not user:
                return

            # 收集所有权益
            max_vip_expire_date = None
            total_business_report = 0
            total_finance_report = 0
            # 2025年5月13日09:17:59 新增
            total_other_report = 0

            for activity in activities:
                benefit_types = activity.benefit_type or []
                report_counts = activity.report_counts or {}

                # VIP 时间：取最大截止时间
                if 1 in benefit_types and activity.membership_expire_date:
                    if activity.membership_expire_date > now:
                        if max_vip_expire_date is None or activity.membership_expire_date > max_vip_expire_date:
                            max_vip_expire_date = activity.membership_expire_date

                # 报告类权益累加
                if 2 in benefit_types:
                    total_business_report += report_counts.get('business', 0)
                if 3 in benefit_types:
                    total_finance_report += report_counts.get('finance', 0)
                # 2025年5月13日09:17:59 新增
                if 4 in benefit_types:
                    total_other_report += report_counts.get('other', 0)

                # 更新生效人数
                # 生效人数是否等于 活动参与人数，避免生效账号重新激活时,在把他的次数加进来
                if activity.effective_people_num != activity.activity_people_num:
                    activity.effective_people_num += 1
                    db.add(activity)

            # 设置用户 VIP 时间
            if max_vip_expire_date:
                if not user.vip_expire_time or user.vip_expire_time < now:
                    # 当前无 VIP 或已过期，直接使用活动 VIP 时间
                    user.vip_expire_time = max_vip_expire_date
                else:
                    # 用户已有 VIP 未过期 → 叠加逻辑
                    remaining_seconds = (user.vip_expire_time - now).total_seconds()
                    activity_seconds = (max_vip_expire_date - now).total_seconds()

                    if activity_seconds > 0:
                        final_vip_expire = now + timedelta(
                            seconds=remaining_seconds + activity_seconds
                        )
                        user.vip_expire_time = final_vip_expire

            # 设置报告数量
            user.business_report_count += total_business_report
            user.report_count += total_finance_report
            user.other_report_count += total_other_report

            db.add(user)
            await db.commit()
            await db.refresh(user)

    @classmethod
    async def unbind_wechat(cls, query_db: AsyncSession, union_id: str) -> None:
        try:
            user_wechat = await AppUserDao.get_by_union_id(query_db, union_id)
            await AppUserDao.edit_user_wechat(query_db, {"id": user_wechat.id, "user_id": None})
            await query_db.commit()
        except Exception:
            logger.exception(f'解绑失败,{union_id}')
            await query_db.rollback()
            raise ServiceException(message='系统内部错误,请联系管理员')

    @classmethod
    async def get_current_app_user(
            cls,
            credentials: Optional[HTTPAuthorizationCredentials] = Depends(oauth2_scheme),
    ) -> AppUserModel:
        token = credentials.credentials
        return await cls.get_current_app_user_by_query_token(token)

    @classmethod
    async def get_current_app_vip_user(
            cls,
            credentials: Optional[HTTPAuthorizationCredentials] = Depends(oauth2_scheme),
    ) -> AppUserModel:
        model = await cls.get_current_app_user(credentials)
        if model.vip_expire_time < datetime.now() and model.vip_user != 0:
            raise PermissionException(data='', message='vip expired')
        return model

    @classmethod
    async def get_current_app_user_by_query_token(
            cls,
            token: str = Query(..., description='token')
    ) -> CurrentAppUserModel:
        from server import redis_instance as redis
        if not token:
            raise AuthException(message="请登录后重试")
        try:
            payload = jwt.decode(
                token,
                JwtConfig.jwt_secret_key,
                algorithms=[JwtConfig.jwt_algorithm]
            )
            user_id: str = payload.get('user_id')
            session_id: str = payload.get('session_id')
            if not user_id:
                logger.warning('用户token不合法')
                raise AuthException(data='', message='用户token不合法')
        except InvalidTokenError:
            logger.warning('用户token已失效，请重新登录')
            raise AuthException(data='', message='用户token已失效，请重新登录')
        same_time_login = await get_redis_config("sys.wechat.same_time_login", "1")
        redis_key = f'{RedisInitKeyConfig.ACCESS_TOKEN.key}:app_{session_id if same_time_login else user_id}'
        redis_token = await redis.get(redis_key)
        if token != redis_token:
            logger.debug(f"token失效, redis_key:{redis_key}，redis_token: {redis_token}， token: {token}")
            raise AuthException(data='', message='用户token已失效，请重新登录')
        async with AsyncSessionLocal() as query_db:
            model: AppUserModel = await cls.get_user_model_by_id(query_db, user_id)
            if not model:
                raise AuthException(data='', message='用户不存在')
            if not model.avatar:
                model.avatar = WechatConfig.wechat_default_avatar
            if model.status == 0:
                raise AuthException(data='', message='用户不存在')
            model: CurrentAppUserModel = CurrentAppUserModel.model_construct(**model.__dict__)
            model.session_id = session_id
            return model

    @classmethod
    async def get_current_app_user_by_token(
            cls,
            websocket: WebSocket,
            token: str = Query(..., description='token')
    ) -> AppUserModel:
        try:
            return await cls.get_current_app_user_by_query_token(token)
        except Exception as e:
            await websocket.accept()
            await websocket.send_text(
                json.dumps({'success': False, 'msg': 'invalid token'}))
            await websocket.close()
            raise e

    @classmethod
    async def get_user_model_by_id(
            cls,
            query_db: AsyncSession,
            user_id: str
    ) -> AppUserModel:
        app_user = await AppUserDao.get_user_by_id(query_db, user_id)
        user_wechat = await AppUserDao.get_wechat_by_user_id(query_db, user_id)
        if app_user.user_type == 0:
            user_role = 0
            expert_id = 0
        else:
            user_role, expert_id = await AppUserDao.query_user_role(query_db, app_user.phonenumber)
        return AppUserModel(
            id=app_user.id,
            user_name=app_user.user_name,
            avatar=app_user.avatar,
            phonenumber=app_user.phonenumber,
            vip_expire_time=app_user.vip_expire_time,
            open_id=user_wechat.wechat_open_id,
            union_id=user_wechat.wechat_union_id,
            status=app_user.status,
            vip_user=app_user.vip_user,
            report_count=app_user.report_count,
            invite_count=app_user.invite_count,
            business_report_count=app_user.business_report_count,
            other_report_count=app_user.other_report_count,
            user_role=user_role,
            expert_id=expert_id,
        )

    @classmethod
    async def get_user_detail_by_phone(
            cls,
            query_db: AsyncSession,
            phonenumber: str,
            userType: int = 0
    ):

        url_prev = os.getenv("ENTER_URL_PREV")

        url = f"{url_prev}api/outside/user/getUserBaseInfo"

        body = {
            "mobile": phonenumber,
            "userRole": userType
        }
        logger.info(f"向外部接口{url}发送：{body}")
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(url, json=body, timeout=1000)
        except httpx.HTTPError as e:
            return False, f"请求外部接口失败：{e}"

        return_data = {
            "data": {},
            "userType": 0,
        }

        if response.status_code == 200:
            try:
                res_data = response.json()
                logger.info(f"外部接口返回:{res_data}")
                api_code = res_data.get("code")
                if api_code == 0:
                    status = 0
                    api_data = res_data.get("data")
                    api_userType = api_data.get("userType")
                    api_enterInfo = api_data.get("enterInfo")
                    api_inviteInfo = api_data.get("inviteInfo")
                    api_generalInfo = api_data.get("generalInfo")

                    if api_userType == 1:
                        return_data = {
                            "userType": api_userType,
                            "data": api_enterInfo or {}
                        }
                    elif api_userType == 2:
                        return_data = {
                            "userType": api_userType,
                            "data": api_inviteInfo or {}
                        }
                    elif api_userType == 3:
                        return_data = {
                            "userType": api_userType,
                            "data": api_generalInfo or {}
                        }
                    else:
                        return_data = {
                            "userType": 0,
                            "data": {}
                        }
                else:
                    status = 0
                    message = f'外部接口返回内容报错：{res_data.get("msg", "")}'
                    logger.error(message)
            except Exception as e:
                status = 0
                message = f"解析数据失败：{response.content}  {e}"
                logger.error(message)
        else:
            status = 0
            message = f"请求接口失败：{response.status_code}"
            logger.error(message)

        return return_data

    @classmethod
    async def save_callback_record(
            cls,
            query_db: AsyncSession,
            model: AppUserCallbackReqModel,
            current_user: UserInfoModel
    ):
        logger.info(f"save_callback_record start model:{model}, current_user:{current_user.nick_name}")
        selId = model.selId

        appUserInfo = await AppUserDao.get_user_by_id(query_db, selId)
        if not appUserInfo:
            raise ValueError("该用户不存在")
        
        try:
            userInfo = {
                "id": selId,
                "user_callback_state": 1,
                "version": appUserInfo.version
            }
            await AppUserDao.edit(query_db, userInfo)
            print("app user update finish")

            callbackInfo = {
                "user_id": selId,
                "customer_user_id": current_user.user_id,
                "customer_name": current_user.nick_name,
                "callback_mobile": appUserInfo.phonenumber,
                "callback_remark": model.callback_remark,
                "callback_content": model.callback_content,
                "create_time": datetime.now()
            }
            await AppUserDao.saveCallbackRecord(query_db, callbackInfo)
            await query_db.commit()
        except Exception as e:
            logger.exception(f'保存用户{selId}回访记录信息失败,{e}')
            await query_db.rollback()
            raise e

        logger.info(f"save_callback_record end model:{model}, current_user:{current_user.nick_name}")

    @classmethod
    async def query_callback_record(
            cls,
            query_db: AsyncSession,
            selId: str,
            current_user: UserInfoModel
    ):
        logger.info(f"query_callback_record start selId:{selId}")
        userCallbackInfo = await AppUserDao.query_callback_record(query_db, selId)
        result = [
            AppUserCallbackResModel.model_construct(**item.__dict__)
            for item in userCallbackInfo
        ]
        logger.info(f"query_callback_record end selId:{selId}")
        return result

    @classmethod
    async def get_business_list(
            cls,
            query_db: AsyncSession
    ):

        url_prev = os.getenv("ENTER_URL_PREV")
        url = f"{url_prev}api/outside/user/getBusinessList"

        logger.info(f"向外部接口{url}发送请求")
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(url, timeout=1000)
        except httpx.HTTPError as e:
            return False, f"请求外部接口失败：{e}"

        return_data = []

        if response.status_code == 200:
            try:
                res_data = response.json()
                api_code = res_data.get("code")
                if api_code == 0:
                    return_data = res_data.get("data") or []
                else:
                    message = f'外部接口返回内容报错：{res_data.get("msg", "")}'
                    logger.error(message)
            except Exception as e:
                message = f"解析数据失败：{response.content}  {e}"
                logger.error(message)
        else:
            message = f"请求接口失败：{response.status_code}"
            logger.error(message)

        return return_data

    @classmethod
    async def saveRemark(
            cls,
            query_db: AsyncSession,
            selId: str,
            remark: str,
            current_user: UserInfoModel
    ):
        logger.info(f"saveRemark start selId:{selId}, remark:{remark}, current_user:{current_user}")

        appUserInfo = await AppUserDao.get_user_by_id(query_db, selId)
        if not appUserInfo:
            raise ValueError("该用户不存在")
        
        try:
            userInfo = {
                "id": selId,
                "remark": remark,
                "user_callback_state": 1,
                "version": appUserInfo.version
            }
            await AppUserDao.edit(query_db, userInfo)
            await query_db.commit()
        except Exception as e:
            logger.exception(f'保存用户{selId}备注信息失败,{e}')
            await query_db.rollback()
            raise e

        logger.info(f"saveRemark end selId:{selId}, remark:{remark}, current_user:{current_user}")

    @classmethod
    async def upd_invite_user_info(
            cls,
            query_db: AsyncSession,
            model: AppUserInfoReqModel,
            current_user: UserInfoModel
    ):

        url_prev = os.getenv("ENTER_URL_PREV")
        url = f"{url_prev}api/outside/user/updateUserInfo"
        body = {
            **model.model_dump(),
            "operatorName": current_user.user_name,
            "operatorId": current_user.user_id
        }

        logger.info(f"向外部接口{url}发送请求")
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(url, json=body, timeout=1000)
        except httpx.HTTPError as e:
            return False, f"请求外部接口失败：{e}"

        if response.status_code == 200:
            try:
                res_data = response.json()
                logger.info(f"外部接口返回:{res_data}")
                api_code = res_data.get("code")
                if api_code == 0:
                    logger.info(f"外部接口请求成功")
                else:
                    message = f'外部接口返回内容报错：{res_data.get("msg", "")}'
                    logger.error(message)
                    raise ValueError(f'{res_data.get("msg", "")}')
            except Exception as e:
                message = f"解析数据失败：{response.content}  {e}"
                logger.error(message)
                raise ValueError("接口请求失败")
        else:
            message = f"请求接口失败：{response.status_code}"
            logger.error(message)

    @classmethod
    async def send_user_to_outside(cls, mobile, second_sign=False):
        from server import redis_instance as redis
        url_prev = os.getenv("MARKETING_URL")

        url = f"{url_prev}power/api.data/syncAppUser"

        body = {
            "flag": 0,
            "mobile": mobile,
            "tokenParam": ""
        }
        logger.info(f"向外部接口发送：{body}")
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(url, json=body, timeout=1000)
        except httpx.HTTPError as e:
            return False, f"请求外部接口失败：{e}"

        if response.status_code == 200:
            try:
                data = response.json()
                status = data.get("status")
                message = data.get("message")
                logger.info(f"外部接口返回:{data}")
            except Exception as e:
                status = 0
                message = f"解析数据失败：{response.content}  {e}"
        else:
            status = 0
            message = f"请求接口失败：{response.status_code}"

        if status != 1:
            if second_sign is False:
                # 记录一下失败数据和原因
                key = f"outside_fail:{mobile}"
                await redis.set(key, f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S.%f')} {message}")
            else:
                # 二次失败，记录，不再处理
                key = f"outside_second_fail:{mobile}"
                await redis.set(key, f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S.%f')} {message}")
                del_key = f"outside_fail:{mobile}"
                await redis.delete(del_key)
            return False
        else:
            return True


    @classmethod
    async def get_by_id(cls, db: AsyncSession, user_id: str) -> AppUser:
        return await AppUserDao.get_user_by_id(db, user_id)

    @classmethod
    async def query(cls, db: AsyncSession, model: AppUserQueryModel, current_user: UserInfoModel,
                    is_page: bool = False):
        return await AppUserDao.query(db, model, current_user, is_page)

    @classmethod
    async def query_invite_user_list(cls, db: AsyncSession, 
                                     model: AppUserInviteQueryModel):
        logger.info(f"query_invite_user_list start model:{model} ")
        
        # 地铁推广周期
        dict_data_list = await DictDataDao.query_dict_data_list(db, "subway_invite_range")
        range_dict = {dict_data.dict_label: dict_data.dict_value for dict_data in dict_data_list}
        start_time_dt = datetime.combine(datetime.strptime(range_dict["start_time"], "%Y-%m-%d"), time(00, 00, 00))
        end_time_dt = datetime.combine(datetime.strptime(range_dict["end_time"], "%Y-%m-%d"), time(23, 59, 59))
        result = await AppUserDao.query_invite_user_list(db, model, start_time_dt, end_time_dt)
        def hide_phone(phone):
            # 先转为字符串（避免传入数字类型报错），再切片, 去除首尾空格
            phone_str = str(phone).strip()
            # 前3位 + **** + 后4位（长度不足11位时返回原字符串）
            return phone_str[:3] + "****" + phone_str[-4:] if len(phone_str) == 11 else phone_str
        if result:
            for idx, item in enumerate(result.rows):
                item["rowNo"] = idx + 1
                item["phonenumber"] = hide_phone(item["phonenumber"])
                
        logger.info(f"query_invite_user_list end model:{model} ")
        return result

    @classmethod
    async def query_invite_total(cls, db: AsyncSession, model: AppUserInviteQueryModel):
        logger.info(f"query_invite_total start model:{model}")
        
        # 地铁推广周期
        dict_data_list = await DictDataDao.query_dict_data_list(db, "subway_invite_range")
        range_dict = {dict_data.dict_label: dict_data.dict_value for dict_data in dict_data_list}
        start_time_str = range_dict["start_time"]
        end_time_str = range_dict["end_time"]
        intersect_start = max(start_time_str, model.begin_time) if model.begin_time else start_time_str
        intersect_end = min(end_time_str, model.end_time) if model.end_time else end_time_str
        if intersect_start > intersect_end:
            logger.info(f"查询时间无法相交【（{start_time_str}--{end_time_str}），（{model.begin_time}--{model.end_time}）】，没有满足条件的数据")
            return AppUserInviteTotalResModel(
                invite_count=0,
                user_count=0,
                profit_amount="0"
            )

        url_prev = os.getenv("ENTER_URL_PREV")
        url = f"{url_prev}api/outside/invite/manage/getMetroInviteTotal"
        body = {}
        if model.phonenumber:
            body["mobile"] = model.phonenumber
        if intersect_start:
            body["startTime"] = intersect_start
        if intersect_end:
            body["endTime"] = intersect_end
        logger.info(f"向外部接口{url}发送：{body}")
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(url, json=body, timeout=1000)
        except httpx.HTTPError as e:
            return False, f"请求外部接口失败：{e}"

        return_data = {}

        if response.status_code == 200:
            try:
                res_data = response.json()
                logger.info(f"外部接口返回:{res_data}")
                api_code = res_data.get("code")
                if api_code == 0:
                    return_data = res_data.get("data")
                else:
                    message = f'外部接口返回内容报错：{res_data.get("msg", "")}'
                    logger.error(message)
            except Exception as e:
                message = f"解析数据失败：{response.content}  {e}"
                logger.error(message)
        else:
            message = f"请求接口返回失败：{response.status_code}"
            logger.error(message)

        logger.info(f"query_invite_total end model:{model}")
        return return_data

    @classmethod
    async def get_by_phone(cls, db: AsyncSession, phonenumber: str) -> AppUser:
        return await AppUserDao.get_by_phone(db, phonenumber)

    @classmethod
    async def delete_user(cls, query_db: AsyncSession, user_id: str, union_id: str):
        try:
            app_user = await AppUserDao.get_user_by_id(query_db, user_id)
            AssertUtil.true_service(app_user.status == 1, "用户已删除")
            now = datetime.now()
            app_user.status = 0
            app_user.update_time = now
            user_wechat = await AppUserDao.get_by_union_id(query_db, union_id)
            # 解绑
            await AppUserDao.edit_user_wechat(query_db, {"id": user_wechat.id, "user_id": None})
            await query_db.commit()
        except Exception as e:
            logger.exception(f'删除用户失败,{user_id}')
            await query_db.rollback()
            raise e

    @classmethod
    async def get_origin_by_phone(cls, query_db, phonenumber):
        return await AppUserDao.get_origin_by_phone(query_db, phonenumber)

    @classmethod
    async def query_invite(cls, query_db: AsyncSession, model: BasePageModel, user_id: str, is_page: bool = False):
        return await AppUserDao.query_invite(query_db, model, user_id, is_page)

    @classmethod
    async def count_reward_report_count(cls, query_db: AsyncSession, user_id: str):
        return await AppUserDao.count_reward_report_count(query_db, user_id)

    @classmethod
    async def get_invite_by_user_id(cls, query_db, user_id) -> AppUserInvite | None:
        return await AppUserDao.get_invite_by(query_db, user_id)

    @classmethod
    async def get_user_extend_by_user_id(cls, db: AsyncSession, user_id: str) -> AppUserExtendModel:
        extend = await AppUserDao.get_user_extend_by_user_id(db, user_id)
        if not extend:
            try:
                extend = await AppUserDao.create_user_extend(db, user_id)
                await db.commit()
                await db.refresh(extend)
                return AppUserExtendModel.model_construct(**extend.__dict__)
            except Exception as e:
                await db.rollback()
                logger.exception(f"创建用户扩展信息失败，user_id={user_id}")
                raise e
        return AppUserExtendModel.model_construct(**extend.__dict__)

    @classmethod
    async def update_user_extend(
            cls,
            db: AsyncSession,
            user_id: str,
            model: AppUserExtendUpdateModel
    ) -> AppUserExtendModel:
        extend_data = model.model_dump(exclude_unset=True)
        await AppUserDao.update_user_extend(db, user_id, **extend_data)
        await db.commit()
        return await cls.get_user_extend_by_user_id(db, user_id)

    @classmethod
    async def authenticate_by_phonenumber(cls, query_db, model: SmsLoginModel):
        from server import redis_instance as redis
        if await redis.get(
                f'{RedisInitKeyConfig.APP_SMS_CODE.key}:{model.phonenumber}') != model.sms_code:
            raise AuthException(message="短信验证码错误")
        user = await AppUserDao.get_by_phone(query_db, model.phonenumber)
        if not user:
            logger.warning('用户不存在')
            raise LoginException(message="用户不存在")
        return user

    @classmethod
    async def register_by_phonenumber(cls, query_db, model: SmsLoginModel, invite_id: str = None, unionid: str = None,
                                      openid: str = None):
        user = await AppUserDao.get_by_phone(query_db, model.phonenumber)
        if user:
            logger.warning('用户已存在')
            raise AuthException(message="用户已存在")
        return await cls.register_by_phone(query_db, phone=model.phonenumber, invite_id=invite_id, openid=openid,
                                           union_id=unionid)

    @classmethod
    async def rel_by_phonenumber(cls, query_db: AsyncSession, model: SmsLoginModel, openid="", union_id="",
                                 invite_id=None):
        from server import redis_instance as redis
        if await redis.get(f'{RedisInitKeyConfig.APP_SMS_CODE.key}:{model.phonenumber}') != model.sms_code:
            raise AuthException(message="短信验证码错误")
        user = await AppUserDao.get_by_phone(query_db, model.phonenumber)
        if user:
            wechat_user = await AppUserDao.get_wechat_by_user_id(query_db, user.id)
            if wechat_user:
                AssertUtil.true_service(not wechat_user.wechat_union_id or wechat_user.wechat_union_id == union_id,
                                        "手机号已经和其他微信绑定")
                await AppUserDao.edit_user_wechat(query_db, {"id": wechat_user.id, "wechat_union_id": union_id})
                return False, user
            await AppUserDao.add_user_wechat(query_db, open_id=openid, union_id=union_id, user_id=user.id)
            return False, user
        return await cls.register_by_phone(
            query_db,
            phone=model.phonenumber,
            invite_id=invite_id,
            openid=openid,
            union_id=union_id
        )

    # 入驻
    @classmethod
    async def check_enter(
            cls, query_db: AsyncSession, user_id: str
    ) -> AppUserEnterCheckModel:
        """
        检查是否需要入驻提醒
        :param query_db: 查询句柄
        :param user_id: 用户id
        :return: AppUserEnterCheckModel user_id是否需要提醒
        """
        user_enter = await AppUserDao.get_user_enter_by_id(query_db, user_id)
        # 如果没查到，说明是未入驻，进行提醒
        if not user_enter:
            res = AppUserEnterCheckModel(
                user_id=user_id,
                need_reminder=True
            )
        else:
            # 已入驻不需要提醒
            if user_enter.enter_sign != 0:
                res = AppUserEnterCheckModel(
                    user_id=user_id,
                    need_reminder=False
                )
            else:
                # 删除时间判断
                res = AppUserEnterCheckModel(
                    user_id=user_id,
                    need_reminder=True
                )
        return res

    @classmethod
    async def refuse_enter(
            cls, query_db: AsyncSession, user_id: str
    ):
        """
        暂不入驻
        :param query_db: 数据库句柄
        :param user_id: 用户id
        :return:
        """
        # 生成下次提醒时间
        next_time = datetime.now() + timedelta(hours=24)
        logger.info(next_time)
        user_enter = await AppUserDao.get_user_enter_by_id(query_db, user_id)
        logger.info(user_enter)
        # 如果没查到，说明是未入驻，创建
        if not user_enter:
            await AppUserDao.add_user_enter(query_db, user_id, enter_sign=0, reminder_time=next_time)
        else:
            data = {
                "user_id": user_id,
                "enter_sign": 0,
                "reminder_time": next_time,
            }
            await AppUserDao.update_user_enter(query_db, data)
        await query_db.commit()
        return None

    @classmethod
    async def completely_company(
            cls, query_db: AsyncSession, user_id: str, company_data: AppUserEnterCompany, token: str
    ):
        """
        完善公司信息
        :param query_db: 数据库句柄
        :param user_id: userid
        :param company_data: 公司信息
        :return:
        """

        url_prev = os.getenv("ENTER_URL_PREV")
        if not url_prev or url_prev == "":
            raise ServiceException(message='未配置入驻系统地址')

        uri = "api/enterprise/completelyCompany"
        url = url_prev + uri
        result = {}
        try:
            logger.info(f"准备发送数据到外部系统: {url}")
            logger.debug(f"请求数据: {company_data}")

            # 构建请求头
            headers = {
                "Content-Type": "application/json",
                "Authorization": token,
            }
            logger.debug(f"请求header: {headers}")

            # 发送POST请求
            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.post(url, headers=headers,
                                             json=company_data.dict(exclude_none=True))
                if response.status_code != 200:
                    raise ServiceException(
                        message=f"外部系统调用失败: {response.status_code}-{response.text}"
                    )
                response.raise_for_status()
                result = response.json()
                logger.info(f"外部系统返回：{result}")
        except httpx.HTTPError as e:
            logger.error(f"外部系统HTTP错误: {str(e)}")
            raise ServiceException(
                message=f"外部系统调用失败: {str(e)}"
            )
        except json.JSONDecodeError as e:
            logger.error(f"响应JSON解析错误: {str(e)}")
            raise ServiceException(
                message="外部系统返回数据格式错误"
            )
        except Exception as e:
            logger.error(f"未知错误: {str(e)}")
            raise ServiceException(
                message=f"系统内部错误: {str(e)}"
            )
        else:

            if result.get("code") != 0:
                raise ServiceException(
                    message=f"调用接口失败 {result.get('msg') or ''}"
                )

            # 更新user_enter表
            data = {
                "user_id": user_id,
                "enter_sign": 2,
            }
            await AppUserDao.update_user_enter(query_db, data)
            await query_db.commit()

            return True

    @classmethod
    async def completely_person(
            cls, query_db: AsyncSession, user_id: str, company_data: AppUserEnterPerson, token: str
    ):
        """
        完善个人信息
        :param query_db: 数据库句柄
        :param user_id: userid
        :param company_data: 个人信息
        :return:
        """

        url_prev = os.getenv("ENTER_URL_PREV")
        if not url_prev or url_prev == "":
            raise ServiceException(message='未配置入驻系统地址')

        uri = "api/enterprise/completelyUser"
        url = url_prev + uri
        result = {}
        try:

            if company_data.busiLongTerm == 1:
                company_data.busiLongTerm = True
            else:
                company_data.busiLongTerm = False

            if company_data.idLongTerm == 1:
                company_data.idLongTerm = True
            else:
                company_data.idLongTerm = False

            logger.info(f"准备发送数据到外部系统: {url}")
            logger.debug(f"请求数据: {company_data}")

            # 构建请求头
            headers = {
                "Content-Type": "application/json",
                "Authorization": token,
            }

            try:
                company_data.materials = json.dumps(company_data.materials)
            except Exception as e:
                logger.error(f"资质转json失败:{e}")
                company_data.materials = json.dumps([])

            # 发送POST请求
            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.post(url, headers=headers,
                                             json=company_data.dict(exclude_none=True))
                if response.status_code != 200:
                    raise ServiceException(
                        message=f"外部系统调用失败: {response.status_code}-{response.text}"
                    )
                response.raise_for_status()
                result = response.json()
                logger.debug(f"外部系统返回：{result}")
        except httpx.HTTPError as e:
            logger.error(f"外部系统HTTP错误: {str(e)}")
            raise ServiceException(
                message=f"外部系统调用失败: {str(e)}"
            )
        except json.JSONDecodeError as e:
            logger.error(f"响应JSON解析错误: {str(e)}")
            raise ServiceException(
                message="外部系统返回数据格式错误"
            )
        except Exception as e:
            logger.error(f"未知错误: {str(e)}")
            raise ServiceException(
                message=f"系统内部错误: {str(e)}"
            )
        else:

            if result.get("code") != 0:
                raise ServiceException(
                    message=f"调用接口失败 {result.get('msg') or ''}"
                )

            # 更新user_enter表
            data = {
                "user_id": user_id,
                "enter_sign": 2,
            }
            await AppUserDao.update_user_enter(query_db, data)
            await query_db.commit()

            return True

    @classmethod
    async def get_region(cls, type: int, token: str):
        url_prev = os.getenv("ENTER_URL_PREV")
        if not url_prev or url_prev == "":
            raise ServiceException(message='未配置入驻系统地址')

        uri = f"api/systemRegion/getListAll/{type}"
        url = url_prev + uri
        result = {}
        try:
            logger.info(f"准备发送数据到外部系统: {url}")
            # logger.debug(f"请求数据: {company_data}")

            # 构建请求头
            headers = {
                "Content-Type": "application/json",
                "Authorization": token,
            }

            # 发送请求
            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.post(url, headers=headers)
                if response.status_code != 200:
                    raise ServiceException(
                        message=f"外部系统调用失败: {response.status_code}-{response.text}"
                    )
                response.raise_for_status()
                result = response.json()
                # logger.debug(f"外部系统返回：{result}")
                logger.debug(f"外部系统返回：{response.status_code}")
        except httpx.HTTPError as e:
            logger.error(f"外部系统HTTP错误: {str(e)}")
            raise ServiceException(
                message=f"外部系统调用失败: {str(e)}"
            )
        except json.JSONDecodeError as e:
            logger.error(f"响应JSON解析错误: {str(e)}")
            raise ServiceException(
                message="外部系统返回数据格式错误"
            )
        except Exception as e:
            logger.error(f"未知错误: {str(e)}")
            raise ServiceException(
                message=f"系统内部错误: {str(e)}"
            )
        else:

            if result.get("code") != 0:
                raise ServiceException(
                    message=f"调用接口失败 {result.get('msg') or ''}"
                )
            else:
                return result.get("data", [])

    @classmethod
    async def get_business(cls, type: int, token: str):
        url_prev = os.getenv("ENTER_URL_PREV")
        if not url_prev or url_prev == "":
            raise ServiceException(message='未配置入驻系统地址')

        uri = f"api/systemBusiness/getListAll/{type}"
        url = url_prev + uri
        result = {}
        try:
            logger.info(f"准备发送数据到外部系统: {url}")
            # logger.debug(f"请求数据: {company_data}")

            # 构建请求头
            headers = {
                "Content-Type": "application/json",
                "Authorization": token,
            }

            # 发送请求
            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.post(url, headers=headers)
                if response.status_code != 200:
                    raise ServiceException(
                        message=f"外部系统调用失败: {response.status_code}-{response.text}"
                    )
                response.raise_for_status()
                result = response.json()
                logger.debug(f"外部系统返回：{result}")
        except httpx.HTTPError as e:
            logger.error(f"外部系统HTTP错误: {str(e)}")
            raise ServiceException(
                message=f"外部系统调用失败: {str(e)}"
            )
        except json.JSONDecodeError as e:
            logger.error(f"响应JSON解析错误: {str(e)}")
            raise ServiceException(
                message="外部系统返回数据格式错误"
            )
        except Exception as e:
            logger.error(f"未知错误: {str(e)}")
            raise ServiceException(
                message=f"系统内部错误: {str(e)}"
            )
        else:

            if result.get("code") != 0:
                raise ServiceException(
                    message=f"调用接口失败 {result.get('msg') or ''}"
                )
            else:
                return result.get("data", [])

    @classmethod
    async def select_enter_info(cls, token: str):
        url_prev = os.getenv("ENTER_URL_PREV")
        if not url_prev or url_prev == "":
            raise ServiceException(message='未配置入驻系统地址')

        uri = f"api/enterprise/getEnterpriseInfo"
        url = url_prev + uri
        result = {}
        try:
            logger.info(f"准备发送数据到外部系统: {url}")
            # logger.debug(f"请求数据: {company_data}")

            # 构建请求头
            headers = {
                "Content-Type": "application/json",
                "Authorization": token,
            }

            # 发送请求
            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.post(url, headers=headers)
                if response.status_code != 200:
                    raise ServiceException(
                        message=f"外部系统调用失败: {response.status_code}-{response.text}"
                    )
                response.raise_for_status()
                result = response.json()
                logger.debug(f"外部系统返回：{result}")
        except httpx.HTTPError as e:
            logger.error(f"外部系统HTTP错误: {str(e)}")
            raise ServiceException(
                message=f"外部系统调用失败: {str(e)}"
            )
        except json.JSONDecodeError as e:
            logger.error(f"响应JSON解析错误: {str(e)}")
            raise ServiceException(
                message="外部系统返回数据格式错误"
            )
        except Exception as e:
            logger.error(f"未知错误: {str(e)}")
            raise ServiceException(
                message=f"系统内部错误: {str(e)}"
            )
        else:

            if result.get("code") != 0:
                raise ServiceException(
                    message=f"调用接口失败 {result.get('msg') or ''}"
                )
            else:
                data = result.get("data", {})

                if not data.get("id"):
                    data = {}
                else:
                    # 资质格式转化
                    try:
                        data["materials"] = json.loads(data.get("materials", ""))
                    except json.JSONDecodeError as e:
                        logger.error("materials json解析失败")
                        data["materials"] = []
                    # 是否长期有效转化
                    if data.get("idLongTerm") and data.get("idLongTerm") == True:
                        data["idLongTerm"] = 1
                    else:
                        data["idLongTerm"] = 2

                    if data.get("busiLongTerm") and data.get("busiLongTerm") == True:
                        data["busiLongTerm"] = 1
                    else:
                        data["busiLongTerm"] = 2

                    # 图片格式处理
                    if data.get("businessLicense"):

                        data["businessLicenseOption"] = [cls.make_image_option(data.get("businessLicense"))]
                    else:
                        data["businessLicenseOption"] = []

                    if data.get("portraitPicUrl"):
                        data["portraitPicUrlOption"] = [cls.make_image_option(data.get("portraitPicUrl"))]
                    else:
                        data["portraitPicUrlOption"] = []

                    if data.get("emblemPicUrl"):
                        data["emblemPicUrlOption"] = [cls.make_image_option(data.get("emblemPicUrl"))]
                    else:
                        data["emblemPicUrlOption"] = []

                    if len(data["materials"]) != 0:
                        materialsOption = []
                        for material_url in data["materials"]:
                            materialsOption.append(cls.make_image_option(material_url))

                        data["materialsOption"] = materialsOption
                    else:
                        data["materialsOption"] = []

                    if data.get("avatar"):
                        data["avatarOption"] = [cls.make_image_option(data.get("avatar"))]
                    else:
                        data["avatarOption"] = []

                return data

    @classmethod
    def make_image_option(cls, file_url):
        file_full_name = file_url.rsplit("/", 1)[-1]
        file_full_name_spilt = file_full_name.split("_", 1)
        if len(file_full_name_spilt) == 2:
            file_name = file_full_name_spilt[0]
            uid = file_full_name_spilt[1]
        else:
            file_name = file_full_name_spilt
            uid = str(uuid.uuid4()).replace("-", "")
        fileOption = {
            "message": "上传成功",
            "name": file_name,
            "status": "success",
            "type": "image",
            "uid": uid or str(uuid.uuid4()).replace('-', ''),
            "url": file_url
        }

        return fileOption
