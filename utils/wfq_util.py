import base64
import json
import os
from typing import Optional
from urllib.parse import quote

from Crypto.Cipher import AES
from pydantic import BaseModel, Field

from utils.log_util import logger


class WfqUtil:
    """
    微风企加解密工具类
    """

    @classmethod
    def redirect_encrypt(cls, content: str, key: str = None) -> str:
        """
        授权时的加密算法,仅支持授权页面
        """
        if key is None:
            key = os.getenv("WFQ_AUTH_CALLBACK_KEY")
        assert key, "请配置环境变量 WFQ_AUTH_CALLBACK_KEY"
        # Base64解码密钥
        bytes_key = base64.b64decode(key)

        # 创建AES加密器（ECB模式）
        cipher = AES.new(bytes_key, AES.MODE_ECB)

        # 处理PKCS7填充（自动填充）
        block_size = AES.block_size
        pad = block_size - len(content.encode()) % block_size
        padded_content = content.encode() + bytes([pad] * pad)

        # 执行加密
        encrypted = cipher.encrypt(padded_content)

        # Base64编码结果
        return base64.b64encode(base64.b64encode(encrypted)).decode()

    @classmethod
    def redirect_decrypt(cls, content: str, key: str = None) -> str:
        """
        授权时的解密算法,仅支持授权页面回调
        """
        if key is None:
            key = os.getenv("WFQ_AUTH_CALLBACK_KEY")
        assert key, "请配置环境变量 WFQ_AUTH_CALLBACK_KEY"
        try:
            # Base64解码密钥和密文
            bytes_key = base64.b64decode(key)
            encrypted_data = base64.b64decode(base64.b64decode(content.encode()).decode())

            # 创建AES解密器（ECB模式）
            cipher = AES.new(bytes_key, AES.MODE_ECB)

            # 执行解密并去除PKCS7填充
            decrypted = cipher.decrypt(encrypted_data)
            unpadded = decrypted[:-decrypted[-1]].decode()

            return unpadded
        except Exception:
            logger.exception(f"解密失败,key:{key},content:{content}")
            return ""

    @classmethod
    def get_redirect_url(
            cls,
            base_url: str,
            orderNo: str,
            company_name: str,
            cburl: str = None,
            urlId: str = None,
            channel_code=None

    ):
        if channel_code is None:
            channel_code = os.getenv("WFQ_AUTH_CALLBACK_CHANNEL_CODE")
        assert channel_code, "请配置环境变量 WFQ_AUTH_CALLBACK_CHANNEL_CODE"
        data = {
            "orderNo": orderNo,
            "companyName": company_name
        }
        if cburl:
            cburl = f"&cburl={quote(cburl)}"
        else:
            cburl = ""
        msg = cls.redirect_encrypt(json.dumps(data))
        return f"{base_url}/authorization/?channelCode={channel_code}&message={msg}{cburl}&url_id={urlId}"


class AuthResultModel(BaseModel):
    tax_no: Optional[str] = Field(description="授权批次号(数据批次号)")
    tax_number: Optional[str] = Field(description="纳税人识别号")
    url_id: Optional[str] = Field(description="授权链接控制参数")
    msg: Optional[str] = Field(description="提示信息")
    ent_name: Optional[str] = Field(description="公司名称")
    create_date: Optional[str] = Field(description="通知时间，格式yyyy-MM-dd HH:mm:ss")
    orderNo: Optional[str] = Field(description="订单号，授权地址带入此参数")
    auth_tax_no: Optional[str] = Field(description="授权批次号(真实授权批次号)")
    user_feedback_state: Optional[str] = Field(
        description="通知类型：-6：授权失败,税号和当前账号绑定的企业不匹配,请检查，-5：短信验证码错误，-4：正在处理中，请勿频繁操作！-3：错误信息未知，请联系客服处理 -2：纳税网站维护中 -1：账号密码错误 2：授权成功 ，-7：税局账户和身份信息有误或未注册，请检查，-8：请重新提交或联系客服处理,-9:实名认证未通过，请认证成功后再提交,-10:登陆已失效，请刷新页面后重试,-11:取msg字段返回信息")
    staff_info: Optional[str] = Field(description="授权员工标识")
    expand: Optional[str] = Field(description="扩展字段(不做逻辑处理仅做透传,授权时通过加密message传入)")
    internal_code: Optional[str] = Field(description="渠道编码号")
    secretKey: Optional[str] = Field(description="加密串")


if __name__ == '__main__':
    # abc = '{"orderNo":"FSD203108011140605800001890001","companyName":"杭州微风企科技有限公司"}'
    test_key = 'SYZXjz5otdNNyig/uKXt+w=='
    # ff = WfqUtil.redirect_encrypt(abc, test_key)
    dd = 'RkRqVTRlbk5jV3ZyZVQ2Z3duSFpIU0dXOXJxVlprRll2RFhoZ2MvN0JSRk12eVluczMybXczZkJheVBEOEZOWHdqV01YTWRmKzVUVmdPTVd5U3dDQkxPY2U1U1FlYU5EbXE1ZEs1Q2VKWWRrUExOcXFxejFUUXhma1VsZmxlNWdWRWRoai9yZkw2b3ZuWWNQb1hzL1lHWnNFandBQVRHd2w1NGY5b3RaOCtzPQ'

    # print(ff)
    print(WfqUtil.redirect_decrypt(dd, test_key))
    # print(WfqUtil.redirect_decrypt(ff, test_key))

    os.environ['WFQ_AUTH_CALLBACK_KEY'] = "SYZXjz5otdNNyig/uKXt+w=="
    print(WfqUtil.get_redirect_url("abc", "杭州微风企科技有限公司", channel_code='8l1qs',
                                   cburl="https://admin-test.22ies.com/api/", urlId="123"))

