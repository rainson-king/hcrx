# -*- coding: utf-8 -*-
import asyncio
import json
import os

from alibabacloud_dysmsapi20170525 import models as dysmsapi_20170525_models
from alibabacloud_dysmsapi20170525.client import Client as Dysmsapi20170525Client
from alibabacloud_tea_openapi import models as open_api_models
from alibabacloud_tea_util import models as util_models

from utils.common_util import AssertUtil
from utils.log_util import logger


class SmsService:

    @staticmethod
    def create_client() -> Dysmsapi20170525Client:

        """
        使用凭据初始化账号Client
        @return: Client
        @throws Exception
        """
        # 工程代码建议使用更安全的无AK方式，凭据配置方式请参见：https://help.aliyun.com/document_detail/378659.html。
        access_key_id = os.getenv('OSS_ACCESS_KEY_ID')
        access_key_secret = os.getenv('OSS_ACCESS_KEY_SECRET')
        config = open_api_models.Config(
            access_key_id=access_key_id,
            access_key_secret=access_key_secret
        )
        # Endpoint 请参考 https://api.aliyun.com/product/Dysmsapi
        config.endpoint = 'dysmsapi.aliyuncs.com'
        return Dysmsapi20170525Client(config)

    @staticmethod
    def send(
            phone_number: str,
            code: str,
            sign_name: str = os.getenv('ALIYUN_SMS_SIGN_NAME', '华城瑞讯信息科技'),
            template_code: str = os.getenv('ALIYUN_SMS_TEMPLATE_CODE', 'SMS_485490428')
    ) -> None:
        client = SmsService.create_client()
        send_sms_request = dysmsapi_20170525_models.SendSmsRequest(
            sign_name=sign_name,
            template_code=template_code,
            phone_numbers=phone_number,
            template_param='{"code":"' + code + '"}'
        )
        runtime = util_models.RuntimeOptions()
        try:
            # 复制代码运行请自行打印 API 的返回值
            client.send_sms_with_options(send_sms_request, runtime)
        except Exception as error:
            logger.exception(error)
            raise error

    @staticmethod
    async def send_verify_code(
            phone_number: str,
            code: str,
            template_code: str = os.getenv('ALIYUN_SMS_VERIFY_TEMPLATE_CODE', 'SMS_485490428')
    ) -> None:
        """
        发送验证码
        """
        await SmsService.send_template(
            phone_number, template_code,
            code=code,
            sign_name=os.getenv('ALIYUN_SMS_SIGN_NAME', '华城瑞讯')
        )

    @staticmethod
    async def send_reg_success_notify(phone_number: str, username: str, service: str):
        """
        发送服务商注册通知
        """
        template_code = os.getenv('ALIYUN_SMS_NOTIFY_TEMPLATE_CODE', 'SMS_485445477')
        await SmsService.send_template(
            phone_number,
            template_code,
            username=username,
            service=service,
            sign_name=os.getenv('ALIYUN_SMS_SIGN_NAME', '华城瑞讯'),
            phone=phone_number
        )

    @staticmethod
    async def send_message_arrived(phone_number: str, waitTime: int):
        """
        发送服务商注册通知
        """
        template_code = os.getenv('ALIYUN_SMS_MESSAGE_ARRIVE_TEMPLATE_CODE', 'SMS_486170112')
        await SmsService.send_template(
            phone_number,
            template_code,
            sign_name=os.getenv('ALIYUN_SMS_SIGN_NAME', '华城瑞讯'),
            waitTime=waitTime
        )

    @staticmethod
    async def send_template(
            phone_number: str,
            template_code: str,
            sign_name: str,
            **kwargs
    ):
        client = SmsService.create_client()
        send_sms_request = dysmsapi_20170525_models.SendSmsRequest(
            sign_name=sign_name,
            template_code=template_code,
            phone_numbers=phone_number,
            template_param=json.dumps(kwargs)
        )
        runtime = util_models.RuntimeOptions()
        # 复制代码运行请自行打印 API 的返回值
        result: dysmsapi_20170525_models.SendSmsResponse = await client.send_sms_with_options_async(send_sms_request,
                                                                                                    runtime)
        AssertUtil.true_service(result.status_code == 200, "发送短信失败" + result.body.__str__())
        if result.body.code != 'OK':
            logger.error(f"短信通知失败,{result.body.__str__()}")
        AssertUtil.true_service(result.body.code == 'OK', "发送短信失败")


if __name__ == '__main__':
    # SmsService.send('17600776604', '1233')
    os.environ['ALIYUN_SMS_SIGN_NAME'] = '华城瑞讯'
    os.environ['OSS_ACCESS_KEY_ID'] = ''
    os.environ['OSS_ACCESS_KEY_SECRET'] = ''
    asyncio.run(SmsService.send_message_arrived('17600776604', 1))
