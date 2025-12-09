import base64
import json
from datetime import timedelta

from fastapi import APIRouter, Depends, Request, Query, Body
from sqlalchemy.ext.asyncio import AsyncSession

from config.env import JwtConfig
from config.get_db import get_db
from exceptions.exception import LoginException, ServiceException, AuthException
from module_admin.entity.vo.common_vo import BasePageModel
from module_admin.entity.vo.login_vo import Token
from module_admin.entity.vo.user_vo import SmsLoginModel, WxRelSmsModel
from module_app.entity.vo.app_user_vo import EditAppUserModel, AppUserModel, EditAppUserProfileModel, InviteModel, \
    AppUserReportModel, CurrentAppUserModel
from module_app.service.app_user_service import AppUserService
from utils.log_util import logger
from utils.page_util import PageRespModel
from utils.rate_util import rate_limiter
from utils.response_util import ResponseUtil
from utils.wechat_util import get_wechat_client, get_wechat_open_client

appUserApi = APIRouter(prefix='/app/user')


@appUserApi.get(
    '/loginByWechat',
    response_model=Token,
    summary="根据wx.login获取的code来登录,无需携带token"
)
async def login_by_wechat(
        request: Request,
        code: str = Query(..., description="wx.login获取的code"),
        query_db: AsyncSession = Depends(get_db)
):
    client = get_wechat_client()
    result = client.wxa.code_to_session(code)
    logger.info(f'获取成功:{result}')
    try:
        # 先补全用户的unionid信息
        await AppUserService.update_union_id_by_openid(query_db, result['openid'], result['unionid'])
        # 在用unionid登录
        app_user = await AppUserService.login_by_unionid(query_db, result['unionid'])
        access_token = await AppUserService.do_login(query_db, app_user, openid=result['openid'],
                                                     union_id=result['unionid'])
        return ResponseUtil.success(msg='登录成功', dict_content={'access_token': access_token, 'token_type': "Bearer"})
    except LoginException as e:
        logger.exception(f'登录失败')
        return ResponseUtil.error(msg='登录失败', data=Token(access_token=result['openid'], token_type='openid'))


@appUserApi.get('/getWechatQrloginUrl', response_model=dict, summary="获取二维码登录")
async def get_qrlogin_url():
    client = get_wechat_open_client()
    return ResponseUtil.success(data={'url': client.qrconnect_url})


@appUserApi.get("/loginByWechatCode",
                summary="用户扫码跳转登录,如果返回500 登录失败,并且data有数据,那么要跳转关联手机号页面关联手机号")
async def login_by_code(
        request: Request,
        query_db: AsyncSession = Depends(get_db),
        code: str = Query(..., description="获取accesstoken的code"),
        state: str = Query(None, description=""),
        origin_id: str = Query(None, description="推荐人id"),
):
    client = get_wechat_open_client()
    result = client.fetch_access_token(code)
    logger.info(f'获取成功:{result}')
    try:
        app_user = await AppUserService.login_by_unionid(query_db, result['unionid'])
        access_token = await AppUserService.do_login(query_db, app_user, openid=result['openid'],
                                                     union_id=result['unionid'])
        return ResponseUtil.success(msg='登录成功', dict_content={'access_token': access_token, 'token_type': "Bearer"})
    except LoginException as e:
        logger.exception(f'登录失败:{result}')
        result.update({"origin_id": origin_id})
        d=base64.b64encode(json.dumps(result).encode()).decode()
        logger.exception(f'登录失败:{d}')
        return ResponseUtil.success(msg='登录失败',dict_content={"code":303}, data=d)
    except AuthException as e:
        logger.exception(f'登录失败:{result}')
        return ResponseUtil.error(msg='登录失败')


@appUserApi.post('/relPhoneBySmsCode', summary="微信关联手机验证码")
async def rel_phone_by_sms_code(
        query_db: AsyncSession = Depends(get_db),
        model: WxRelSmsModel = Body(..., description='短信登录信息')
):
    try:
        json_str = base64.b64decode(model.token).decode()
        d = json.loads(json_str)

    except Exception as e:
        logger.exception(f'登录失败')
        return ResponseUtil.error(msg='登录失败,解析token失败')
    try:
        add_user, app_user = await AppUserService.rel_by_phonenumber(
            query_db,
            model=model,
            invite_id=d['origin_id'],
            openid=d['openid'],
            union_id=d['unionid']
        )
        access_token = await AppUserService.do_login(query_db, app_user, openid=d['openid'], union_id=d['unionid'])
        return ResponseUtil.success(
            msg='登录成功',
            data=Token(
                access_token=access_token,
                expires_in=JwtConfig.jwt_redis_expire_minutes,
                token_type="Bearer"
            ),
            rows=add_user
        )
    except Exception as e:
        logger.exception(f'关联失败')
        return ResponseUtil.error(msg='关联失败' + str(e))


@appUserApi.post('/loginBySmsCode', summary="手机验证码登录,没注册过的会直接注册")
@rate_limiter(
    limit=10,
    period=timedelta(minutes=1),
    key_prefix="sms_app_login_limit_1m",
    identifier_fn=lambda args, kwargs: kwargs['form_data'].phonenumber,
    exception_instance=ServiceException(message='您已超出登录限制，请稍后再试')
)
async def login_by_sms_code(
        query_db: AsyncSession = Depends(get_db),
        form_data: SmsLoginModel = Body(..., description='短信登录信息'),
        origin_id: str = Query(None, description="推荐人id"),
):
    origin_id=form_data.origin_id or origin_id
    try:
        app_user = await AppUserService.authenticate_by_phonenumber(query_db, form_data)
        access_token = await AppUserService.do_login(query_db, app_user)
        return ResponseUtil.success(msg='登录成功', dict_content={'access_token': access_token, 'token_type': "Bearer"})
    except LoginException as e:
        add_user, app_user = await AppUserService.register_by_phonenumber(query_db, model=form_data,
                                                                          invite_id=origin_id)
        access_token = await AppUserService.do_login(query_db, app_user)
        return ResponseUtil.success(
            msg='登录成功',
            data=Token(
                access_token=access_token,
                expires_in=JwtConfig.jwt_redis_expire_minutes,
                token_type="Bearer"
            ),
            rows=add_user
        )
    except AuthException as e:
        logger.exception(f'登录失败')
        return ResponseUtil.error(msg='登录失败')


@appUserApi.get('/registerByWechatCode', response_model=Token,
                summary="根据getRealtimePhoneNumber授权后获取到的code和openid来注册/绑定用户,无需携带token，支持记录注册来源")
async def register_by_wechat_code(
        login_code: str = Query(..., description="获取opend_id的code"),
        mobile_code: str = Query(..., description="getRealtimePhoneNumber授权后获取到的code"),
        origin_id: str = Query(None, description="推荐人id"),
        source: int = Query(0, description="注册来源（整型枚举，默认0）"),
        query_db: AsyncSession = Depends(get_db)
):
    assert login_code, 'open_id不能为空'
    assert mobile_code, 'code不能为空'
    logger.info(f"推荐人注册,mobile_code,{mobile_code},login_code,{login_code},origin_id:{origin_id}")
    client = get_wechat_client()
    result_mobile = client.wxa.get_phone_number(mobile_code)
    logger.info(f'获取手机号成功:{result_mobile}')
    result_open_id = client.wxa.code_to_session(login_code)
    logger.info(f'获取open_id成功:{result_open_id}')
    open_id = result_open_id['openid']
    union_id = result_open_id['unionid'] if "unionid" in result_open_id else ""
    add_user, app_user = await AppUserService.register_by_phone(
        query_db,
        openid=open_id,
        phone=result_mobile['phone_info']['purePhoneNumber'],
        invite_id=origin_id,
        union_id=union_id,
        source=source
    )
    access_token = await AppUserService.do_login(query_db, app_user, openid=open_id, unionid=union_id)
    return ResponseUtil.success(
        msg='登录成功',
        data=Token(
            access_token=access_token,
            expires_in=JwtConfig.jwt_redis_expire_minutes,
            token_type="Bearer"
        ),
        rows=add_user
    )

#企小叮普通用户登录
@appUserApi.get('/getUserInfo', response_model=AppUserReportModel, summary="根据token获取用户信息,需携带token")
async def get_user_info(
        current_user: AppUserModel = Depends(AppUserService.get_current_app_user)
):
    return ResponseUtil.success(msg='success', data=current_user)


@appUserApi.get('/inviteList', response_model=PageRespModel[InviteModel], summary="用户邀请列表")
async def get_user_router(
        user: AppUserModel = Depends(AppUserService.get_current_app_user),
        model: BasePageModel = Depends(BasePageModel.as_query),
        query_db: AsyncSession = Depends(get_db)
):
    result = await AppUserService.query_invite(query_db, model, user.id, True)
    return ResponseUtil.success(
        msg='success', data=result,
        dict_content={
            "reward_report_count": await AppUserService.count_reward_report_count(query_db, user.id)
        }
    )


@appUserApi.post('/update', response_model=None, summary="更新用户头像和user_name,需携带token")
async def get_user_info(
        data: EditAppUserProfileModel = Body(..., description="用户名称和头像必传一个或者多个"),
        current_user: AppUserModel = Depends(AppUserService.get_current_app_user),
        query_db: AsyncSession = Depends(get_db)
):
    if data.user_name or data.avatar:
        await AppUserService.edit_user(query_db, EditAppUserModel(id=current_user.id, **data.model_dump()))
    return ResponseUtil.success(msg='success', data=None)


@appUserApi.delete('/unbindWechat', response_model=None, summary="微信号和手机号解绑,并使token失效")
async def unbind_wechat(
        current_user: CurrentAppUserModel = Depends(AppUserService.logout),
        query_db: AsyncSession = Depends(get_db)
):
    # 数据库解除绑定
    await AppUserService.unbind_wechat(query_db, current_user.union_id)
    return ResponseUtil.success(msg='success', data=None)


@appUserApi.get("/logout", response_model=None, summary="退出登录,需携带token")
async def logout(
        _: CurrentAppUserModel = Depends(AppUserService.logout)
):
    return ResponseUtil.success(msg='success', data=None)


@appUserApi.delete("/deleteUser", response_model=None, summary="删除/注销用户,需携带token")
async def delete_user(
        request: Request,
        current_user: AppUserModel = Depends(AppUserService.logout),
        query_db: AsyncSession = Depends(get_db)
):
    await AppUserService.delete_user(query_db, current_user.id, current_user.union_id)
    return ResponseUtil.success(msg='success', data=None)
