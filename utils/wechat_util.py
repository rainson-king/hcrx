import json
from functools import lru_cache
import time
import requests
from redis import Redis
from wechatpy import WeChatClient, WeChatClientException, WeChatOAuth
from wechatpy.session.redisstorage import RedisStorage

from config.env import WechatConfig, RedisConfig


def fetch_access_token(self):
    """
    获取 access token
    详情请参考
    https://developers.weixin.qq.com/doc/offiaccount/Basic_Information/Get_access_token.html

    :return: 返回的 JSON 数据包
    """
    return self._fetch_access_token(
        url="https://api.weixin.qq.com/cgi-bin/stable_token?grant_type=client_credential",
        params={
            "grant_type": "client_credential",
            "appid": self.appid,
            "secret": self.secret,
        },
    )


def _fetch_access_token(self, url, params):
    """The real fetch access token"""

    res = self._http.post(url=url, json=params)
    try:
        res.raise_for_status()
    except requests.RequestException as reqe:
        raise WeChatClientException(
            errcode=None,
            errmsg=None,
            client=self,
            request=reqe.request,
            response=reqe.response,
        )
    result = res.json()
    if "errcode" in result and result["errcode"] != 0:
        raise WeChatClientException(
            result["errcode"],
            result["errmsg"],
            client=self,
            request=res.request,
            response=res,
        )

    expires_in = 7200
    if "expires_in" in result:
        expires_in = result["expires_in"]
    self.session.set(self.access_token_key, result["access_token"], expires_in)
    self.expires_at = int(time.time()) + expires_in
    return result

@lru_cache()
def get_wechat_client() -> WeChatClient:

    WeChatClient._fetch_access_token= _fetch_access_token
    WeChatClient.fetch_access_token = fetch_access_token

    return WeChatClient(
        appid=WechatConfig.wechat_app_id,
        secret=WechatConfig.wechat_app_secret,
        session=RedisStorage(
            redis=Redis(
                db=int(RedisConfig.redis_database),
                host=RedisConfig.redis_host,
                port=int(RedisConfig.redis_port),
                username=RedisConfig.redis_username,
                password=RedisConfig.redis_password
            )
        )
    )


def get_wechat_open_client()->WeChatOAuth:
    import os
    run_env = os.getenv("RUN_ENV", "")
    return WeChatOAuth(
        app_id=WechatConfig.wechat_open_app_id,
        secret=WechatConfig.wechat_open_app_secret,
        redirect_uri=f"https://www.22ies.com/proxy/{run_env}/wechat/app/user/loginByCode"
    )

@lru_cache()
def get_wechat_gongzhonghao()->WeChatClient:


    WeChatClient._fetch_access_token= _fetch_access_token
    WeChatClient.fetch_access_token = fetch_access_token

    return WeChatClient(
        appid=WechatConfig.wechat_material_app_id,
        secret=WechatConfig.wechat_material_app_secret,
        session=RedisStorage(
            redis=Redis(
                db=int(RedisConfig.redis_database),
                host=RedisConfig.redis_host,
                port=int(RedisConfig.redis_port),
                username=RedisConfig.redis_username,
                password=RedisConfig.redis_password
            )
        )
    )

def voice_to_text(bytes, voice_id: str, lang: str = 'zh_CN'):
    headers = {
        'Content-Type': 'application/octet-stream'
    }
    token = get_wechat_client().access_token
    params = {
        'access_token': token,
        'format': 'mp3',
        'voice_id': voice_id,
        'lang': lang,
    }
    response = requests.post(
        'https://api.weixin.qq.com/cgi-bin/media/voice/addvoicetorecofortext',
        params=params,
        headers=headers,
        data=bytes,
    )
    upload_result = response.json()
    assert "errcode" in upload_result, "上传语音失败"
    assert upload_result["errcode"] == 0, "上传语音失败" + upload_result['errmsg']
    params = {
        'access_token': token,
        'voice_id': voice_id,
    }

    response = requests.post('https://api.weixin.qq.com/cgi-bin/media/voice/queryrecoresultfortext', params=params)
    parse_str = response.content.decode("UTF-8")
    parse_result = json.loads(parse_str)
    assert "result" in parse_result, "解析语音失败"
    return parse_result["result"]


if __name__ == '__main__':

    WeChatClient._fetch_access_token= _fetch_access_token
    WeChatClient.fetch_access_token = fetch_access_token

    client = WeChatOAuth(
        app_id='wxd0bc2cf1ed70b90e',
        secret='9430bcf98c26da7a397dd7dfd2bf7682',
        redirect_uri='https://www.22ies.com/proxy/dev./wechat/api/docs/',
    )
    print(client.qrconnect_url)