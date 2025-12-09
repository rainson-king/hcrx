from datetime import datetime
from fileinput import filename
from typing import Union

from sqlalchemy.ext.asyncio import AsyncSession

from config.env import get_config, OssConfig
from module_admin.service.common_service import CommonService
from module_app.dao.app_file_dao import AppFileDao
from module_app.entity.do.app_file_do import AppFile
from module_app.entity.vo.app_common_vo import IdCardOcrResultModel, LicenceOcrResultModel
from module_app.dao.app_user_dao import AppUserDao
from module_app.entity.vo.app_file_vo import AppFileModel, AppFileQueryModel
from module_app.service.app_company_service import AppCompanyService
from utils.common_util import get_uuid, AssertUtil
from utils.log_util import logger
from utils.page_util import PageRespModel

from fastapi import HTTPException
from datetime import datetime, timedelta
from wsgiref.handlers import format_date_time
from time import mktime
import hashlib
import base64
import hmac
from urllib.parse import urlencode
import os
import traceback
import json
import re
import requests
import httpx

from config.enums import RedisInitKeyConfig


class Url:
    def __init__(this, host, path, schema):
        this.host = host
        this.path = path
        this.schema = schema
        pass


class AppCommonService:
    @classmethod
    async def get_idcard_info_with_ocr(cls, id_card_front_url: str, id_card_back_url: str) -> IdCardOcrResultModel:
        result_dict = {}

        # 识别正面
        res, ocr_result = await cls.get_info_with_ocr("idcard", id_card_front_url)
        if res is False:
            logger.error(f"身份证正面识别失败：{ocr_result}")
        else:

            result_dict = await cls.analyze_idcard_info(result_dict, ocr_result)

        # 识别反面
        res, ocr_result = await cls.get_info_with_ocr("idcard", id_card_back_url)
        if res is False:
            logger.error(f"身份证反面识别失败：{ocr_result}")
        else:
            result_dict = await cls.analyze_idcard_info(result_dict, ocr_result)

        res_data = IdCardOcrResultModel.model_construct(**result_dict)

        return res_data

    @classmethod
    async def analyze_idcard_info(cls, result_dict, ocr_result):
        object_list = ocr_result.get("object_list", [])
        if len(object_list) == 0:
            logger.error(f"识别失败：未获取到识别的信息")
            return result_dict

        region_list = object_list[0].get("region_list", [])
        if len(region_list) == 0:
            logger.error(f"识别失败：未获取到识别的区域信息")
            return result_dict

        for item in region_list:
            item_key = item["type"]
            item_value = item["text_block_list"][0]["value"]

            if item_key == "Address":
                try:
                    addr_list = item_value.split("|")
                    addr_list.reverse()
                    addr = "".join(addr_list)
                    result_dict["address"] = addr
                except Exception as e:
                    logger.error(f"身份证地址组合失败：{item_value}， {e}")
                    result_dict["address"] = ""
            if item_key == "Birthday":
                result_dict["birthday"] = item_value
            if item_key == "Gender":
                result_dict["gender"] = item_value
            if item_key == "ID":
                result_dict["idcard_number"] = item_value
            if item_key == "Name":
                result_dict["name"] = item_value
            if item_key == "Nation":
                result_dict["nation"] = item_value
            if item_key == "Validity-period":
                try:
                    start_date, end_date = item_value.split("-")
                    result_dict["start_date"] = start_date
                    result_dict["end_date"] = end_date
                    if end_date == "长期":
                        result_dict["long_term"] = True
                    else:
                        result_dict["long_term"] = False
                except Exception as e:
                    logger.error(f"身份证有效期分割失败：{item_value}， {e}")
                    result_dict["start_date"] = ""
                    result_dict["end_date"] = ""
                    result_dict["long_term"] = False
            if item_key == "Issuing-authority":
                result_dict["issuing_authority"] = item_value

        return result_dict

    @classmethod
    async def get_licence_info_with_ocr(cls, licence_url: str) -> LicenceOcrResultModel:
        result_dict = {}

        # 识别正面
        res, ocr_result = await cls.get_info_with_ocr("licence", licence_url)
        if res is False:
            logger.error(f"营业执照识别失败：{ocr_result}")
        else:
            result_dict = await cls.analyze_licence_info(result_dict, ocr_result)

        res_data = LicenceOcrResultModel.model_construct(**result_dict)

        return res_data

    @classmethod
    async def analyze_licence_info(cls, result_dict, ocr_result):
        object_list = ocr_result.get("object_list", [])
        if len(object_list) == 0:
            logger.error(f"识别失败：未获取到识别的信息")
            return result_dict

        region_list = object_list[0].get("region_list", [])
        if len(region_list) == 0:
            logger.error(f"识别失败：未获取到识别的区域信息")
            return result_dict

        for item in region_list:
            item_key = item["type"]
            item_value = item["text_block_list"][0]["value"]

            if item_key == "Code":
                result_dict["code"] = item_value
            if item_key == "Company-name":
                result_dict["company_name"] = item_value
            if item_key == "Corporate-residence":
                result_dict["corporate_residence"] = item_value
            if item_key == "Date":
                result_dict["sign_date"] = item_value
            if item_key == "Operating-period":
                try:
                    start_date, end_date = item_value.split("至")
                    result_dict["start_date"] = start_date.strip()
                    result_dict["end_date"] = end_date.strip()
                    if end_date == "长期":
                        result_dict["long_term"] = True
                    else:
                        result_dict["long_term"] = False
                except Exception as e:
                    logger.error(f"营业日期分割失败：{item_value} 错误：{e}")
                    result_dict["start_date"] = ""
                    result_dict["end_date"] = ""
                    if "长期" in item_value:
                        result_dict["long_term"] = True
                    else:
                        result_dict["long_term"] = False

            if item_key == "Registered-capital":
                result_dict["registered_capital"] = item_value
            if item_key == "Type":
                result_dict["type"] = item_value

        return result_dict

    @classmethod
    async def get_info_with_ocr(cls, type, image_url):
        if type == "idcard":
            ocr_url = "http://api.xf-yun.com/v1/private/s5ccecfce"
        elif type == "licence":
            ocr_url = "http://api.xf-yun.com/v1/private/sff4ea3cf"
        else:
            return False, f"未知的ocr识别方式:{type}"

        # 读文件
        res, data = await cls._read_file_bytes(image_url)
        if res is False:
            return False, data
        else:
            image_bytes = data

        # 处理url
        APIKey = os.getenv("XF_OCR_APIKey")
        APISecret = os.getenv("XF_OCR_APISecret")
        APPId = os.getenv("XF_OCR_APPID")
        request_url = await cls.assemble_ws_auth_url(ocr_url, "POST", APIKey, APISecret)

        headers = {'content-type': "application/json", 'host': 'api.xf-yun.com', 'app_id': APPId}
        body = await cls.get_params_body(type, APPId, image_bytes)
        if body is None:
            return False, f"未知的ocr识别方式:{type}"
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(request_url, json=body, headers=headers, timeout=1000)
                response.raise_for_status()
        except httpx.HTTPError as e:
            return False, f"请求外部接口失败：{e}"

        # logger.info("resp=>" + response.content.decode())
        tempResult = json.loads(response.content.decode())
        finalResult = base64.b64decode(tempResult['payload']['result']['text']).decode()
        finalResult = finalResult.replace(" ", "").replace("\n", "").replace("\t", "").strip()
        # logger.info("text字段Base64解码后=>" + finalResult)

        try:
            finalResult_clean = re.sub(r'("image_data"\s*:\s*")[^"]*"', r'\1"', finalResult)
            finalResult_clean = finalResult_clean.replace(r"\n", "|").replace('\x00', '').strip()
            finalResult_dict = json.loads(finalResult_clean)
        except json.decoder.JSONDecodeError as e:
            return False, f"json解析失败：{e}"

        if finalResult_dict.get("error_code") != 0:
            logger.error(f"ocr识别失败：{finalResult_dict.get('error_code')}, {finalResult_dict.get('error_msg')}")
            return False, finalResult_dict.get("error_msg")

        return True, finalResult_dict

    @classmethod
    async def _read_file_bytes(cls, url):
        try:
            # 使用 httpx 异步客户端发送 GET 请求
            async with httpx.AsyncClient() as client:
                response = await client.get(url, timeout=300)
                response.raise_for_status()
        except httpx.HTTPError as e:
            return False, f"请求图片失败：{e}"

        if response.status_code != 200:
            return False, f"请求图片失败：{response.status_code}"

        content_type = response.headers.get("content-type", "")
        if not content_type.startswith("image/"):
            return False, f"该路由地址不是图片"

        image_bytes = response.content

        return True, image_bytes

    @classmethod
    async def assemble_ws_auth_url(cls, requset_url, method="POST", api_key="", api_secret=""):
        u = await cls.parse_url(requset_url)
        host = u.host
        path = u.path
        now = datetime.now()
        date = format_date_time(mktime(now.timetuple()))
        # print(date)
        # date = "Thu, 12 Dec 2019 01:57:27 GMT"
        signature_origin = "host: {}\ndate: {}\n{} {} HTTP/1.1".format(host, date, method, path)
        # print(signature_origin)
        signature_sha = hmac.new(api_secret.encode('utf-8'), signature_origin.encode('utf-8'),
                                 digestmod=hashlib.sha256).digest()
        signature_sha = base64.b64encode(signature_sha).decode(encoding='utf-8')
        authorization_origin = "api_key=\"%s\", algorithm=\"%s\", headers=\"%s\", signature=\"%s\"" % (
            api_key, "hmac-sha256", "host date request-line", signature_sha)
        authorization = base64.b64encode(authorization_origin.encode('utf-8')).decode(encoding='utf-8')
        # print(authorization_origin)
        values = {
            "host": host,
            "date": date,
            "authorization": authorization
        }

        return requset_url + "?" + urlencode(values)

    @classmethod
    async def parse_url(cls, requset_url):
        stidx = requset_url.index("://")
        host = requset_url[stidx + 3:]
        schema = requset_url[:stidx + 3]
        edidx = host.index("/")
        if edidx <= 0:
            return None
        path = host[edidx:]
        host = host[:edidx]
        u = Url(host, path, schema)
        return u

    @classmethod
    async def get_params_body(cls, type, APP_ID, image_bytes):
        if type == "idcard":
            params_body = {
                "header": {
                    "app_id": APP_ID,
                    "status": 3,
                },
                "parameter": {
                    "s5ccecfce": {
                        "template_list": "id_card",
                        "result": {
                            "encoding": "utf8",
                            "compress": "raw",
                            "format": "json"
                        }
                    }
                },
                "payload": {
                    "s5ccecfce_data_1": {
                        "image": str(base64.b64encode(image_bytes), 'UTF-8'),
                        "status": 3
                    }
                }
            }
        elif type == "licence":
            params_body = {
                "header": {
                    "app_id": APP_ID,
                    "status": 3,
                },
                "parameter": {
                    "sff4ea3cf": {
                        "template_list": "bus_license",
                        "result": {
                            "encoding": "utf8",
                            "compress": "raw",
                            "format": "json"
                        }
                    }
                },
                "payload": {
                    "sff4ea3cf_data_1": {
                        "encoding": "jpg",
                        "image": str(base64.b64encode(image_bytes), 'UTF-8'),
                        "status": 3
                    }
                }
            }
        else:
            params_body = None

        return params_body


class SyncUserJobService:
    @classmethod
    async def sync_user_interval(cls, db, interval=5):
        """
        间隔同步
        :param interval:间隔时间
        :return: 结果：True/False
        """
        # 先获取间隔时间内的数据 冗余1秒
        last_time = datetime.now() - timedelta(seconds=interval+1)
        user_list = await AppUserDao.get_user_list_by_create_time(db, last_time)
        logger.info(f"共查询到{last_time}后{len(user_list)}个新增用户")
        all_num = len(user_list)
        success_num = 0
        failed_num = 0
        for user in user_list:
            phonenumber = user.phonenumber
            logger.info(f"phonenumber:{phonenumber}")
            # 调用
            res = await cls.send_user_to_outside(phonenumber)
            if res:
                success_num += 1
            else:
                failed_num += 1

        logger.info(f"共同步{all_num}条数据，成功{success_num}条，失败{failed_num}条")

        return True

    @classmethod
    async def sync_user_all(cls, db):
        """
        全量同步
        :return: 结果：True/False
        """

        # 全量同步
        user_list = await AppUserDao.get_user_list_by_create_time(db)
        logger.info(f"共查询到{len(user_list)}个用户")
        all_num = len(user_list)
        success_num = 0
        failed_num = 0
        for user in user_list:
            phonenumber = user.phonenumber
            logger.info(f"phonenumber:{phonenumber}")
            # 调用
            res = await cls.send_user_to_outside(phonenumber)
            if res:
                success_num += 1
            else:
                failed_num += 1

        logger.info(f"共同步{all_num}条数据，成功{success_num}条，失败{failed_num}条")

        return True

    @classmethod
    async def sync_user_second(cls, db):
        """
        错误二次同步
        :return: 结果：True/False
        """
        from server import redis_instance as redis

        prefix = "outside_fail:"
        keys = [k async for k in redis.scan_iter(match=f"{prefix}*")]

        logger.info(f"共查询到{len(keys)}个用户")
        all_num = len(keys)
        success_num = 0
        failed_num = 0
        for key in keys:
            phonenumber = key.replace(f"{prefix}", "")
            logger.info(f"phonenumber:{phonenumber}")
            # 调用
            res = await cls.send_user_to_outside(phonenumber, second_sign=True)
            if res:
                success_num += 1
            else:
                failed_num += 1

        logger.info(f"共同步{all_num}条数据，成功{success_num}条，失败{failed_num}条")

        return True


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

class AppRedisService:

    @classmethod
    async def batch_delete_redis(cls, pattern: str):
        """
        批量删除符合 pattern 模式的 Redis 键
        :param pattern: 键的匹配模式（如 "user:*" 匹配所有以 user: 开头的键）
        :return: 删除的键数量
        """
        from server import redis_instance as redis
        deleted = 0
        cursor = 0  # 初始游标
        while True:
            # 迭代扫描键：cursor 为游标，pattern 为匹配模式，count 为每次扫描的预估数量
            cursor, keys = await redis.scan(cursor, match=pattern, count=1000)
            if keys:
                # 批量删除当前批次的键（DEL 命令支持同时删除多个键）
                deleted += await redis.delete(*keys)
            if cursor == 0:
                # 游标为 0 表示扫描结束
                break
        return deleted