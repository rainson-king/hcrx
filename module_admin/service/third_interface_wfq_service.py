from datetime import datetime
import json
import os
import time
from typing import Any, List
from module_admin.entity.do.third_interface_do import ThirdWfqReturnFieldInfo
from utils.log_util import logger
import requests
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.dao.third_interface_dao import ThirdWfqInterfaceBaseInfoDao, ThirdWfqInterfaceDetailInfoDao, ThirdWfqReturnFieldInfoDao
from module_admin.entity.vo.tyc_parent_vo import ThirdInterfaceWfqReq
from module_admin.entity.vo.wfq_vo import WfqBaseInfo, WfqDetailInfo
from utils.common_util import get_uuid

class ThirdInterfaceWfqService:

    @classmethod
    async def syncThirdInterfaceInfoFromWFQ(cls, query_db: AsyncSession,
                                            model: ThirdInterfaceWfqReq,
                                            userName: str):
        logger.info(f"syncThirdInterfaceInfoFromWFQ userName:{userName}, model:{model}")

        if not model:
            raise ValueError("请求参数不能为空")
        
        if not model.type or model.type not in ["id", "all"]:
            raise ValueError("同步类型不正确")
        
        # 获得请求token
        result = await cls.wfqLogin("false")
        token_key = result["key"]
        token_value = result["value"]

        # 请求头（根据接口要求添加，如 Content-Type 等）
        headers = {
            "Content-Type": "application/json",  # 若传递 JSON 数据，需指定此头
            token_key: token_value
        }

        if model.type == "id":
            logger.info("开始同步微风企指定数据")
            if model.oids is None or len(model.oids) == 0:
                raise ValueError("指定id时, oids 不能为空")
            for oid in model.oids:
                if oid <= 0:
                    logger.info(f"指定id：[{oid}] 不正确")
                    continue
                
                logger.info(f"指定id：{oid} 开始同步微风企数据")
                await cls._syncInterfaceData(query_db, userName, oid, headers)
                logger.info(f"指定id：{oid} 同步微风企数据完成")
            logger.info("同步微风企指定数据完成")
            return
        
        logger.info("开始同步微风企所有数据")

        # 查询微风企所有接口
        # https://api.wfq2020.com/rpa-eip-user-api/apiInfo/productApiInfo
        requestProductApiInfoUrl = os.environ.get("WFQ_GET_PRODUCT_INFO_URL", "https://api.wfq2020.com/rpa-eip-user-api/apiInfo/productApiInfo")

        if not requestProductApiInfoUrl:
            logger.error(f"WFQ productApiInfo , request url[{requestProductApiInfoUrl}] is null")
            raise ValueError("没有配置微风企接口URL")
        
        try:
            logger.info(f"requestProductApiInfoUrl: {requestProductApiInfoUrl}")

            # 请求微风企接口查询产品列表
            response = requests.get(
                url=requestProductApiInfoUrl,
                headers=headers  # 传入请求头
            )

            logger.info(f"WFQ productApiInfo 外部接口返回DATA: {response.text}")
        except Exception as e:
            logger.error(e)
            raise ValueError(f"WFQ productApiInfo 请求外部接口失败:{e}")
        
        if response.status_code != 200:
            logger.info(f"WFQ productApiInfo error end：{response.status_code}")
            raise ValueError(f"WFQ productApiInfo 请求外部接口错误:{response.status_code}")

        try:
            rescode = response.json().get("code")
            resdata = response.json().get("data")
            if rescode != "200":
                msg = response.json().get("message")
                logger.error(f"WFQ productApiInfo end, error:{rescode}, {msg}")
                raise ValueError(f"WFQ productApiInfo 外部接口返回错误:{rescode}, {msg}")

            if not resdata or len(resdata) == 0:
                logger.error(f"WFQ productApiInfo end, resData:{resdata} is null")
                logger.info("同步微风企所有数据完成（空数据）")
                return
            for item in resdata:
                wfqBaseInfo = WfqBaseInfo(**item)
                wfqBaseInfo.name = ""
                wfqBaseInfo.product_name = item["name"]
                wfqBaseInfo.last_sync_time = datetime.now()
                try:
                    wfqBaseInfoSel = await ThirdWfqInterfaceBaseInfoDao.query_wfq_base_info_by_product_code(query_db, wfqBaseInfo.product_code)
                    if wfqBaseInfoSel:
                        updateData = wfqBaseInfo.model_dump(exclude_unset=True)
                        updateData["id"] = wfqBaseInfoSel.id
                        await ThirdWfqInterfaceBaseInfoDao.edit_wfq(query_db, updateData, userName)
                        logger.info(f"WFQ productApiInfo id: {wfqBaseInfoSel.id} updated")
                    else:
                        wfqBaseInfo.show_id = get_uuid()
                        await ThirdWfqInterfaceBaseInfoDao.create_wfq(query_db, wfqBaseInfo, userName)
                        logger.info("WFQ productApiInfo insert")
                    await query_db.commit()
                except Exception as e:
                    await query_db.rollback()
                    raise e
                subList = item["apiInfoSimpList"]
                for subItem in subList:
                    fid = subItem["id"]
                    logger.info(f"WFQ productApiInfo id: {fid} currentTime: {datetime.now()}")
                    # 同步微风企数据
                    await cls._syncInterfaceData(query_db, userName, fid, headers)
                    # 每次执行后休息1秒
                    time.sleep(1)
                logger.info(f"产品:[{wfqBaseInfo.product_name}]的数据同步完成")
            logger.info("同步微风企所有数据完成")    
        except Exception as e:
            logger.error(e)
            raise ValueError(f"WFQ productApiInfo 解析数据失败: {e}")

    @classmethod
    async def wfqLogin(cls, isFlash: str):
        from server import redis_instance as redis
        
        SYNC_TOKEN_REDIS_KEY = "sync:third_interface_wfq:token:key"
        SYNC_TOKEN_REDIS_VALUE = "sync:third_interface_wfq:token:value"

        if isFlash == "true":
            logger.info("强制刷新redis存储的Token数据")
            token_key = None
        else:
            token_key = await redis.get(SYNC_TOKEN_REDIS_KEY)
            token_value = await redis.get(SYNC_TOKEN_REDIS_VALUE)
            logger.info(f"redis get token_key:{token_key}, token_value:{token_value}")
        
        if not token_key:
            # 登录获得token（微风企）的请求URL
            # https://api.wfq2020.com/rpa-eip-user-api/user/doLogin
            requestLoginUrl = os.environ.get("WFQ_GET_LOGIN_TOKEN_URL", "https://api.wfq2020.com/rpa-eip-user-api/user/doLogin")

            if not requestLoginUrl:
                logger.error(f"WFQ login , request url[{requestLoginUrl}] is null")
                raise ValueError("没有配置微风企接口URL")

            try:
                logger.info(f"requestLoginUrl: {requestLoginUrl}")
                # 请求头（根据接口要求添加，如 Content-Type 等）
                headers = {
                    "Content-Type": "application/json",  # 若传递 JSON 数据，需指定此头
                }

                # 请求体数据（根据接口要求选择格式）
                # 方式 1：传递 JSON 数据（推荐，接口通常要求 application/json 格式）
                payload = {
                    "username": "8fgvf",
                    "password": "123456"
                }

                # 请求微风企登录接口获得token
                response = requests.post(
                    url=requestLoginUrl,
                    json=payload,  # 自动将字典转为 JSON 字符串，并设置 Content-Type 为 application/json
                    headers=headers  # 传入请求头
                )

                logger.info(f"WFQ login 外部接口返回DATA: {response.text}")
            except Exception as e:
                logger.error(e)
                raise ValueError(f"WFQ login 请求外部接口失败:{e}")
            
            if response.status_code != 200:
                logger.info(f"WFQ login error end：{response.status_code}")
                raise ValueError(f"WFQ login 请求外部接口错误:{response.status_code}")

            try:
                rescode = response.json().get("code")
                resdata = response.json().get("data")
                if rescode != "200":
                    msg = response.json().get("message")
                    logger.error(f"WFQ login end, error:{rescode}, {msg}")
                    raise ValueError(f"WFQ login 外部接口返回错误:{rescode}, {msg}")

                if not resdata or len(resdata) == 0:
                    logger.error(f"WFQ login end, resData:{resdata} is null")
                    raise ValueError(f"WFQ login 获得token失败: {resdata}")
                
                # 请求header追加token接口
                token_key = resdata.get("key")
                token_value = resdata.get("value")
                await redis.set(SYNC_TOKEN_REDIS_KEY, token_key)
                await redis.set(SYNC_TOKEN_REDIS_VALUE, token_value)
            except Exception as e:
                logger.error(e)
                raise ValueError(f"WFQ login 解析数据失败: {e}")

        return {
            "key": token_key,
            "value": token_value
        }

    @classmethod
    async def _syncInterfaceData(cls, query_db: AsyncSession,
                                 userName: str,
                                 id: int,
                                 headers):
        try:
            # 查询指定接口（微风企）的基本数据
            baseInfo = await cls._requestItemFromWfq(id, headers)
                        
            wfqBaseInfo = WfqBaseInfo(**baseInfo)
            wfqBaseInfo.oid = baseInfo.get("id")
            wfqBaseInfo.last_sync_time = datetime.now()
            wfqBaseInfo.show_id = get_uuid()
            if baseInfo.get("reqMethod") == 2:
                wfqBaseInfo.req_method = "GET"
            elif baseInfo.get("reqMethod") == 1:
                wfqBaseInfo.req_method = "POST"
            else:
                wfqBaseInfo.req_method = str(baseInfo.get("reqMethod"))
            
            await ThirdWfqInterfaceBaseInfoDao.create_wfq(query_db, wfqBaseInfo, userName)

            # 查询指定接口（微风企）的状态码数据
            statusCode = await cls._requestStatusCodeFromWfq(id, headers)
            # 查询指定接口（微风企）的返回例子数据
            resExample = await cls._requestResExampleFromWfq(id, headers)
            # 查询指定接口（微风企）的变更历史数据
            historyRecord = await cls._requestHistoryFromWfq(id, headers)
            wfqDetailInfo = WfqDetailInfo()
            wfqDetailInfo.api_code = baseInfo.get("apiCode", "")
            if baseInfo:
                if baseInfo.get("reqMethod") == 2:
                    wfqDetailInfo.request_param = json.dumps(baseInfo.get("queryParamList"), ensure_ascii=False) if baseInfo.get("queryParamList") else None
                    wfqDetailInfo.request_param_json = baseInfo.get("queryParamList") if baseInfo.get("queryParamList") else {}
                else:
                    if baseInfo.get("paramBodyType") == "raw-json":
                        wfqDetailInfo.request_param = json.dumps(baseInfo.get("paramBodyJson"), ensure_ascii=False) if baseInfo.get("paramBodyJson") else None
                        wfqDetailInfo.request_param_json = baseInfo.get("paramBodyJson") if baseInfo.get("paramBodyJson") else {}
                    else:
                        wfqDetailInfo.request_param = json.dumps(baseInfo.get("paramBodyList"), ensure_ascii=False) if baseInfo.get("paramBodyList") else None
                        wfqDetailInfo.request_param_json = baseInfo.get("paramBodyList") if baseInfo.get("paramBodyList") else {}

                wfqDetailInfo.return_param = json.dumps(baseInfo.get("responseParamsDetailList"), ensure_ascii=False) if baseInfo.get("responseParamsDetailList") else None
                wfqDetailInfo.return_param_json = baseInfo.get("responseParamsDetailList") if baseInfo.get("responseParamsDetailList") else {}
                fieldInfos = await cls._saveWfqFieldHandle(wfqDetailInfo.return_param_json, baseInfo.get("apiCode", ""), userName)
                # 批量保存属性字段
                await ThirdWfqReturnFieldInfoDao.create_wfq_field(query_db, fieldInfos)
            else:
                wfqDetailInfo.request_param = None
                wfqDetailInfo.request_param_json = {}
                wfqDetailInfo.return_param = None
                wfqDetailInfo.return_param_json = {} 
            wfqDetailInfo.status_code = statusCode if statusCode else {}
            
            if resExample:
                wfqDetailInfo.return_example = resExample
                wfqDetailInfo.return_example_json = json.loads(resExample)
            else:
                wfqDetailInfo.return_example = None
                wfqDetailInfo.return_example_json = {}
            if historyRecord:
                wfqDetailInfo.history_record = json.dumps(historyRecord, ensure_ascii=False)
                wfqDetailInfo.history_record_json = historyRecord
            else:
                wfqDetailInfo.history_record = None
                wfqDetailInfo.history_record_json = {}
            await ThirdWfqInterfaceDetailInfoDao.create_wfq_detail(query_db, wfqDetailInfo)
            await query_db.commit()
        except Exception as e:
            await query_db.rollback()
            raise e
    
    @classmethod
    async def _saveWfqFieldHandle(cls, resdata: dict, apiCode: str, userName: str) -> List[ThirdWfqReturnFieldInfo]:
        logger.info(f"_saveWfqFieldHandle start userName:{userName}")
        # json解析成字段属性
        fieldList = await cls._extractAllFields(resdata, apiCode, None, userName, None)
        
        logger.info(f"_saveWfqFieldHandle end userName:{userName}")
        return fieldList
     
    @classmethod
    async def _extractAllFields(cls, data: Any, apiCode: str, parentId: str, userName: str, extendInfo: str):
        """
        递归提取 JSON 结构中所有带 ename 属性的字段名
        :param data: 解析后的 Python 字典/列表
        :return: 列表
        """
        fields = list()  # 创建空列表
        id = parentId
        # 如果是字典，遍历所有值
        if isinstance(data, dict):
            # 若当前字典包含 "ename" 字段
            if "ename" in data:
                if isinstance(data["ename"], str):
                    name = data.get("ename", "")
                    if name in ["data", "message", "code"] and parentId is None:
                        require = 0
                    else:
                        require = 1
                        
                    wfqFieldInfo = ThirdWfqReturnFieldInfo(
                        id=get_uuid(),
                        api_code=apiCode,
                        parent_id=parentId,
                        ename=data.get("ename", ""),
                        name=data.get("name", ""),
                        description=data.get("desc", ""),
                        remark=data.get("remark", ""),
                        type=data.get("type", ""),
                        length=data.get("length") if data.get("length") is not None else "",
                        must=int(data.get("must")) if data.get("must") is not None else 0,
                        eg_value=data.get("egValue", ""),
                        def_value=data.get("defValue", ""),
                        parent_keys=json.dumps(data.get("parentKeys")) if data.get("parentKeys") is not None else json.dumps([]),
                        is_root=data.get("isRoot", 0),
                        require=require,
                        create_by=userName,
                        create_time=datetime.now(),
                        update_time=datetime.now(),
                        update_by=userName,
                        extend_info=extendInfo
                    )
                    fields.append(wfqFieldInfo)
                    id = wfqFieldInfo.id
            # 递归遍历字典的所有值（包括 "_"、"_child" 等嵌套结构）
            for key in data.keys():
                result = await cls._extractAllFields(data[key], apiCode, id, userName, extendInfo)
                fields.extend(result)

        # 如果是列表（如 items 是 Array 类型，可能包含多个子对象），遍历列表元素
        elif isinstance(data, list):
            for item in data:
                fields.extend(await cls._extractAllFields(item, apiCode, id, userName, extendInfo))
        return fields

    @classmethod
    async def _requestItemFromWfq(cls, id: int, headers):

        # 查询指定接口（微风企）的数据
        # https://api.wfq2020.com/rpa-eip-user-api/apiInfo/detail/info?id=326
        requestBaseUrl = os.environ.get("WFQ_GET_BASE_INFO_URL", "https://api.wfq2020.com/rpa-eip-user-api/apiInfo/detail/info?id=")

        if not requestBaseUrl:
            logger.error(f"WFQ base info , request url[{requestBaseUrl}] is null")
            raise ValueError("没有配置微风企接口URL")
        
        try:
            url = requestBaseUrl + str(id)
            logger.info(f"requestBaseUrl: {url}")

            # 请求微风企接口
            response = requests.get(
                url=url,
                headers=headers  # 传入请求头
            )

            # logger.info(f"WFQ base info 外部接口返回DATA: {response.text}")
        except Exception as e:
            logger.error(e)
            raise ValueError(f"WFQ base info 请求外部接口失败:{e}")
        
        if response.status_code != 200:
            logger.info(f"WFQ base info error end：{response.status_code}")
            raise ValueError(f"WFQ base info 请求外部接口错误:{response.status_code}")

        try:
            rescode = response.json().get("code")
            resdata = response.json().get("data")
            if rescode != "200":
                msg = response.json().get("message")
                logger.error(f"WFQ base info end, error:{rescode}, {msg}")
                raise ValueError(f"WFQ base info 外部接口返回错误:{rescode}, {msg}")

            if not resdata or len(resdata) == 0:
                logger.error(f"WFQ base info end, resData:{resdata} is null")
                raise ValueError(f"WFQ base info 获得数据失败: {resdata}")
            return resdata
            
        except Exception as e:
            logger.error(e)
            raise ValueError(f"WFQ base info 解析数据失败: {e}")

    @classmethod
    async def _requestStatusCodeFromWfq(cls, id: int, headers):

        # 查询指定接口（微风企）的状态码数据
        # https://api.wfq2020.com/rpa-eip-user-api/apiInfo/detail/status-code?id=326
        requestStatusCodeUrl = os.environ.get("WFQ_GET_STATUS_CODE_INFO_URL", "https://api.wfq2020.com/rpa-eip-user-api/apiInfo/detail/status-code?id=")

        if not requestStatusCodeUrl:
            logger.error(f"WFQ status-code , request url[{requestStatusCodeUrl}] is null")
            raise ValueError("没有配置微风企接口URL")
        
        try:
            url = requestStatusCodeUrl + str(id)
            logger.info(f"requestStatusCodeUrl: {url}")

            # 请求微风企接口
            response = requests.get(
                url=url,
                headers=headers  # 传入请求头
            )

        except Exception as e:
            logger.error(e)
            raise ValueError(f"WFQ status-code 请求外部接口失败:{e}")
        
        if response.status_code != 200:
            logger.info(f"WFQ status-code error end：{response.status_code}")
            raise ValueError(f"WFQ status-code 请求外部接口错误:{response.status_code}")

        try:
            rescode = response.json().get("code")
            resdata = response.json().get("data")
            if rescode != "200":
                msg = response.json().get("message")
                logger.error(f"WFQ status-code end, error:{rescode}, {msg}")
                raise ValueError(f"WFQ status-code 外部接口返回错误:{rescode}, {msg}")

            if not resdata or len(resdata) == 0:
                logger.error(f"WFQ status-code end, resData:{resdata} is null")
            
            return resdata
            
        except Exception as e:
            logger.error(e)
            raise ValueError(f"WFQ status-code 解析数据失败: {e}")

    @classmethod
    async def _requestResExampleFromWfq(cls, id: int, headers):

        # 查询指定接口（微风企）的返回例子数据
        # https://api.wfq2020.com/rpa-eip-user-api/apiInfo/detail/response-example?id=326
        requestResExampleUrl = os.environ.get("WFQ_GET_RES_EXAM_INFO_URL", "https://api.wfq2020.com/rpa-eip-user-api/apiInfo/detail/response-example?id=")

        if not requestResExampleUrl:
            logger.error(f"WFQ response-example , request url[{requestResExampleUrl}] is null")
            raise ValueError("没有配置微风企接口URL")
        
        try:
            url = requestResExampleUrl + str(id)
            logger.info(f"requestResExampleUrl: {url}")

            # 请求微风企接口
            response = requests.get(
                url=url,
                headers=headers  # 传入请求头
            )

        except Exception as e:
            logger.error(e)
            raise ValueError(f"WFQ response-example 请求外部接口失败:{e}")
        
        if response.status_code != 200:
            logger.info(f"WFQ response-example error end：{response.status_code}")
            raise ValueError(f"WFQ response-example 请求外部接口错误:{response.status_code}")

        try:
            rescode = response.json().get("code")
            resdata = response.json().get("data")
            if rescode != "200":
                msg = response.json().get("message")
                logger.error(f"WFQ response-example end, error:{rescode}, {msg}")
                raise ValueError(f"WFQ response-example 外部接口返回错误:{rescode}, {msg}")

            if not resdata or len(resdata) == 0:
                logger.error(f"WFQ response-example end, resData:{resdata} is null")
                return None
            
            return resdata[0]["content"]
            
        except Exception as e:
            logger.error(e)
            raise ValueError(f"WFQ response-example 解析数据失败: {e}")

    @classmethod
    async def _requestHistoryFromWfq(cls, id: int, headers):

        # 查询指定接口（微风企）的变更历史数据
        # https://api.wfq2020.com/rpa-eip-user-api/apiInfo/change/history/single?current=1&size=15&id=326
        requestHistoryUrl = os.environ.get("WFQ_GET_HISTORY_INFO_URL", "https://api.wfq2020.com/rpa-eip-user-api/apiInfo/change/history/single?current=1&size=15&id=")

        if not requestHistoryUrl:
            logger.error(f"WFQ historySingle , request url[{requestHistoryUrl}] is null")
            raise ValueError("没有配置微风企接口URL")
        
        try:
            url = requestHistoryUrl + str(id)
            logger.info(f"requestHistoryUrl: {url}")

            # 请求微风企接口
            response = requests.get(
                url=url,
                headers=headers  # 传入请求头
            )

        except Exception as e:
            logger.error(e)
            raise ValueError(f"WFQ historySingle 请求外部接口失败:{e}")
        
        if response.status_code != 200:
            logger.info(f"WFQ historySingle error end：{response.status_code}")
            raise ValueError(f"WFQ historySingle 请求外部接口错误:{response.status_code}")

        try:
            rescode = response.json().get("code")
            resdata = response.json().get("data")
            if rescode != "200":
                msg = response.json().get("message")
                logger.error(f"WFQ historySingle end, error:{rescode}, {msg}")
                raise ValueError(f"WFQ historySingle 外部接口返回错误:{rescode}, {msg}")

            if not resdata or len(resdata) == 0:
                logger.error(f"WFQ historySingle end, resData:{resdata} is null")
                return None
            
            return resdata["records"]
            
        except Exception as e:
            logger.error(e)
            raise ValueError(f"WFQ historySingle 解析数据失败: {e}")
