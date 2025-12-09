import hashlib
import json
import uuid

import requests
from dotenv import load_dotenv

from config.env import FyopenConfig, get_config, FYOPENSettings
from utils.log_util import logger



class MD5Util:
    """
    MD5工具类
    """
    @classmethod
    def util_md5_sign(cls, obj, appKey):
        """
        MD5签名
        :param obj:         需要签名的json对象
        :param appKey:      应用key--从控制台应用系统中获取
        :return: 签名结果
        """
        sorted_json_str2 = cls.util_sort_json_to_str(obj)
        json_sign = cls.util_digest_to_hex(sorted_json_str2 + appKey)
        return json_sign
    @classmethod
    def util_sort_json_to_str(cls, obj):
        """
        json参数排序
        """
        if not obj:
            return ""
        if isinstance(obj, (int, float, bool, str)):
            return str(obj)
        if isinstance(obj, dict):
            sorted_obj = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
            return sorted_obj
        return str(obj)
    @classmethod
    def util_digest_to_hex(cls, val):
        """
        计算MD5并转换为16进制字符串
        """
        md5 = hashlib.md5()
        md5.update(val.encode('utf-8'))
        return md5.hexdigest()


class FyOpenGatewayApiUtil:

    def __init__(self):
        self.fy_open_gateway_url = FyopenConfig.FYOPEN_HOST
        self.access_token_url = self.fy_open_gateway_url + "/auth/api/token/getAccess"

    def __del__(self):
        pass

    def getAccessToken(self, url, appKey, appSecret):
        """
        请求开放平台网关获取accessToken
        :param url:         调用地址
        :param appKey:      应用key--从控制台应用系统中获取
        :param appSecret:   应用密码--从控制台应用系统中获取
        :return: 返回数据格式参考在线文档说明
        """
        param_map = {
            "appKey": appKey,
            "appSecret": appSecret
        }

        response = requests.post(url, data=param_map)
        return response.json()

    def invokeUrlApi(self, url, headerMap):
        """
        接口调用--url传参
        :param method:      请求方法类型
        :param url:         接口地址，包含url参数
        :param headerMap:   请求头
        :return: 返回数据格式参考在线文档说明
        """
        request = requests.get(url, headers=headerMap)
        if request.status_code == 200:
            return request.text
        return None

    def invokeFormApi(self, url, headerMap, formParams):
        """
        接口调用--form表单提交
        :param url:         接口地址，包含url参数
        :param headerMap:   请求头
        :param formParams:  form表单参数
        :return: 返回数据格式参考在线文档说明
        """
        request = requests.post(url, headers=headerMap, data=formParams)
        if request.status_code == 200:
            return request.text
        return None

    def invokeBodyApi(self, url, headerMap, body):
        """
        接口调用--body提交
        :param url:         接口地址
        :param headerMap:   请求头
        :param body:        body参数
        :return: 返回数据格式参考在线文档说明
        """
        request = requests.post(url, headers=headerMap, data=body)
        if request.status_code == 200:
            return request.text
        return None

    def invokeStreamWriteApi(self, jsonApiResult):

        # 按行分割响应内容
        lines = jsonApiResult.strip().splitlines()
        full_content = ""

        for line in lines:
            # 只处理以"data: "开头的有效行
            if line.startswith("data: "):
                json_str = line[6:].strip()  # 移除"data: "前缀

                # 跳过结束标记
                if json_str == "[DONE]":
                    continue

                try:
                    # 解析JSON
                    data_obj = json.loads(json_str)

                    # 提取content内容
                    if "choices" in data_obj and data_obj["choices"]:
                        choice = data_obj["choices"][0]
                        if "delta" in choice and "content" in choice["delta"]:
                            content = choice["delta"]["content"]
                            full_content += content
                except json.JSONDecodeError:
                    logger.error(f"JSON解析错误: {json_str}")
                    continue

        # 将完整内容写入文件
        with open("ht.txt", "w", encoding="utf-8") as f:
            f.write(full_content)


class FyOpenApplyUtil:
    """
    法研应用系统api类
    """

    def __init__(self):
        self.appKey = FyopenConfig.FYOPEN_APP_KEY
        self.appSecret = FyopenConfig.FYOPEN_APP_SECRET
        self.appId = FyopenConfig.FYOPEN_APP_ID
        self.app_token = None
        self.fy_open_gateway_url = FyopenConfig.FYOPEN_HOST
        self.access_token_url = self.fy_open_gateway_url + "/auth/api/token/getAccess"
    def get_access_token(self, appKey, appSecret):
        """
        请求开放平台网关获取accessToken
        :param url:         调用地址
        :param appKey:      应用key--从控制台应用系统中获取
        :param appSecret:   应用密码--从控制台应用系统中获取
        :return: 返回数据格式参考在线文档说明
        """
        param_map = {
            "appKey": appKey,
            "appSecret": appSecret
        }

        response = requests.post(self.access_token_url, data=param_map)
        return response.json()
    def get_task_result(self, user_id, task_id):
        logger.info(f"法研获取任务结果:{task_id},{user_id}")
        return self._execute_apply(
            dict(user_id=user_id, task_id=task_id, private_key=FyopenConfig.PRIVATE_KEY),
            "/354347/contract/check/hgrag_getData"
        )

    def create_task(
            self, user_id: str, content: str, stream: bool = False, model="中国法研LLM", position="甲方",
            user_rule="", knowledge="1"
    ):
        logger.info(f"法研创建任务:{user_id}")
        fy_obj = dict(
            user_id=user_id,
            stream=stream,
            messages=[
                {
                    "role": "user",
                    "content": content
                }
            ],
            model=model,
            private_key=FyopenConfig.PRIVATE_KEY,
            position=position,
            user_rule=user_rule,
            knowledge=knowledge
        )
        return self._execute_apply(fy_obj, "/354347/contract/check/hgrag_uploadData")

    def _execute_apply(self, obj, url):
        if self.app_token is None:
            self.app_token = self.get_access_token( self.appKey, self.appSecret)

        # 构建请求头
        header_map = {
            # 请求id，每次请求需重新生成，保证唯一。用于做重复请求验证
            "FYDN-OP-RequestId": str(uuid.uuid4()).replace("-", ""),
            # 签名串，使用在线文档中的MD5Util示例加密生成
            "FYDN-OP-Sign": MD5Util.util_md5_sign(obj, self.appKey),
            # 需要从getAccessToken返回结果中解析出accessKey，返回结构样例参考在线文档
            "FYDN-OP-AccessToken": self.app_token['data']['accessKey'],
            "FYDN-OP-AppID": self.appId,
            # 调用的环境（prod:线上环境，默认；test:测试环境）
            "FYDN-OP-Env": "prod",
            # 用户所在系统的唯一标识
            "FYDN-OP-UserId": "",
            "Content-Type": "application/json"
        }

        # 以下url、参数等为示例，以实际调用的信息为准
        # /*--------------------------------json传参-----------------------------------*/
        # jsonApiUrl = url
        # header_map["Content-Type"] = "application/json"
        body = json.dumps(obj)
        jsonApiResult = self.invokeBodyApi(url, header_map, body)

        return json.loads(jsonApiResult)

    def invokeBodyApi(self, url, headerMap, body):
        """
        接口调用--body提交
        :param url:         接口地址
        :param headerMap:   请求头
        :param body:        body参数
        :return: 返回数据格式参考在线文档说明
        """
        request = requests.post(self.fy_open_gateway_url+ url, headers=headerMap, data=body)
        request.raise_for_status()
        return request.text
if __name__ == '__main__':
    load_dotenv("./../../.env.dev")
    FyopenConfig = FYOPENSettings()
    fy_open_apply_util = FyOpenApplyUtil()
    result=fy_open_apply_util.get_task_result("dbe18d0e5c9411f0bfb7dae58c9f1cf8","653b09ed-c70a-49cf-8b31-389d962f6492")
    print(result)

