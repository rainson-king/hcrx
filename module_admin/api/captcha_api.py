import random
import string
import uuid
from datetime import timedelta

from fastapi import APIRouter, Query
from fastapi import Request

from config.enums import RedisInitKeyConfig
from exceptions.exception import ServiceException
from module_admin.entity.vo.login_vo import CaptchaCode
from module_admin.service.captcha_service import CaptchaService
from module_admin.service.login_service import LoginService
from module_admin.service.sms_service import SmsService
from utils.log_util import logger
from utils.rate_util import rate_limiter
from utils.response_util import ResponseUtil

captchaApi = APIRouter()


@captchaApi.get('/captchaImage')
async def get_captcha_image(request: Request):
    captcha_enabled = (
        True
        if await request.app.state.redis.get(f'{RedisInitKeyConfig.SYS_CONFIG.key}:sys.account.captchaEnabled')
           == 'true'
        else False
    )
    register_enabled = (
        True
        if await request.app.state.redis.get(f'{RedisInitKeyConfig.SYS_CONFIG.key}:sys.account.registerUser') == 'true'
        else False
    )
    session_id = str(uuid.uuid4())
    captcha_result = await CaptchaService.create_captcha_image_service()
    image = captcha_result[0]
    computed_result = captcha_result[1]
    await request.app.state.redis.set(
        f'{RedisInitKeyConfig.CAPTCHA_CODES.key}:{session_id}', computed_result, ex=timedelta(minutes=2)
    )
    logger.info(f'编号为{session_id}的会话获取图片验证码成功')

    return ResponseUtil.success(
        model_content=CaptchaCode(
            captchaEnabled=captcha_enabled, registerEnabled=register_enabled, img=image, uuid=session_id
        )
    )


@captchaApi.post("/sendSmsCaptcha")
@rate_limiter(
    limit=20,
    period=timedelta(minutes=5),
    key_prefix="send_sms_rate_limit_5m",
    identifier_fn=lambda args, kwargs: kwargs["phonenumber"],
    exception_instance=ServiceException(message="短信验证码发送过于频繁，请稍后再试")
)
@rate_limiter(
    limit=50,
    period=timedelta(hours=24),
    key_prefix="send_sms_rate_limit_1d",
    identifier_fn=lambda args, kwargs: kwargs["phonenumber"],
    exception_instance=ServiceException(message="短信验证码发送过于频繁，请稍后再试")
)
async def send_sms_captcha(
        request: Request,
        phonenumber: str = Query(..., description="手机号码"),
        captcha_code: str = Query(..., description="图片验证码"),
        uuid: str = Query(..., description="会话编号"),
):
    """
    频率限制5分钟10次 和1天50次
    :param phonenumber 手机号
    :param captcha_code 图片验证码
    :param uuid 会话ID
    """
    await LoginService.check_login_captcha(request, uuid, captcha_code)
    random_code = ''.join(random.sample(string.digits, 6))
    await SmsService.send_verify_code(phonenumber, code=random_code)
    logger.info(f'手机号为{phonenumber}的手机发送短信验证码:{random_code}成功')
    await request.app.state.redis.set(
        f'{RedisInitKeyConfig.SMS_CODE.key}:{phonenumber}', random_code, ex=timedelta(minutes=10)
    )
    return ResponseUtil.success(msg="短信发送成功", data=uuid)


@captchaApi.post("/sendAppSmsCaptcha")
@rate_limiter(
    limit=20,
    period=timedelta(minutes=5),
    key_prefix="send_sms_rate_limit_5m",
    identifier_fn=lambda args, kwargs: kwargs["phonenumber"],
    exception_instance=ServiceException(message="短信验证码发送过于频繁，请稍后再试")
)
@rate_limiter(
    limit=50,
    period=timedelta(hours=24),
    key_prefix="send_sms_rate_limit_1d",
    identifier_fn=lambda args, kwargs: kwargs["phonenumber"],
    exception_instance=ServiceException(message="短信验证码发送过于频繁，请稍后再试")
)
async def send_sms_captcha(
        request: Request,
        phonenumber: str = Query(..., description="手机号码"),
        captcha_code: str = Query(..., description="图片验证码"),
        uuid: str = Query(..., description="会话编号"),
):
    """
    频率限制5分钟10次 和1天50次
    :param phonenumber 手机号
    :param captcha_code 图片验证码
    :param uuid 会话ID
    """
    await LoginService.check_login_captcha(request, uuid, captcha_code)
    random_code = ''.join(random.sample(string.digits, 6))
    await SmsService.send_verify_code(phonenumber, code=random_code)
    logger.info(f'手机号为{phonenumber}的手机发送短信验证码:{random_code}成功')
    await request.app.state.redis.set(
        f'{RedisInitKeyConfig.APP_SMS_CODE.key}:{phonenumber}', random_code, ex=timedelta(minutes=10)
    )
    return ResponseUtil.success(msg="短信发送成功", data=uuid)
