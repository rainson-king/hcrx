import time

from wechatpayv3 import WeChatPay, WeChatPayType

from config.env import WechatConfig
from config.env import WechatPayConfig
from utils.common_util import get_uuid
from utils.log_util import logger

# 请求超时时间配置
TIMEOUT = (WechatPayConfig.wechat_pay_request_connect_timeout, WechatPayConfig.wechat_pay_request_read_timeout)
# 建立连接最大超时时间是10s，读取响应的最大超时时间是30s
if WechatPayConfig.wechat_pay_disable:
    wxpay = None
else:
    wxpay = WeChatPay(
        wechatpay_type=WeChatPayType.MINIPROG,
        mchid=WechatPayConfig.wechat_pay_mchid,
        private_key=WechatPayConfig.wechat_pay_cert_private_key,
        cert_serial_no=WechatPayConfig.wechat_pay_cert_serial_no,
        apiv3_key=WechatPayConfig.wechat_pay_apiv3_key,
        appid=WechatConfig.wechat_app_id,
        cert_dir=WechatPayConfig.wechat_pay_cert_cache_dir,
        logger=logger,
        partner_mode=WechatPayConfig.wechat_pay_partner_model,
        timeout=TIMEOUT,
        public_key_id=WechatPayConfig.wechat_pay_public_key_id,
        public_key=WechatPayConfig.wechat_pay_public_key
    )


def sign_prepay_id(prepay_id: str):
    app_id = WechatConfig.wechat_app_id
    t = str(int(time.time()))
    noncestr = get_uuid().upper()
    package = f'prepay_id={prepay_id}'
    return {
        "prepay_id": prepay_id,
        "nonceStr": noncestr,
        "package": package,
        "timestamp": t,
        "paySign": wxpay.sign([app_id, t, noncestr, package]),
        "signType": "RSA"
    }