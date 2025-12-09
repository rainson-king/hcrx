import asyncio
import os
import uuid
from typing import Dict, Any

from config.database import AsyncSessionLocal
from config.env import TianYanChaConfig, WeiFengQiConfig
from module_app.entity.do.app_company_do import ApiCallInfo
from module_tool.util.adress_util import PROVINCE_CAPITALS
from module_tool.util.function_business_data_util import fetch_data, logger, save_api_call_info
from utils.common_util import get_uuid


class AppCompanyNameService:

    @classmethod
    def searchCompanyNameWFQ(cls, company_name: str, user_id: str, page_num: int = 1, page_size: int = 100) -> Dict[
        str, Any]:
        """
            从 TianYanCha 获取企业名称，并进行“假”分页。
            （TianYanCha API 实际上不支持分页，但我们仍然接受 pageNum 和 pageSize 参数，
             并模拟分页行为。 如果未找到任何结果，则 total 为 0，否则为 1。）
            """
        import requests

        params = {
            'secretKey': WeiFengQiConfig.WEIFENGQI_REPORT_SECRET_KEY,
            'interfaceCode': WeiFengQiConfig.WEIFENGQI_REPORT_INTERFACE_CODE,
            'query_name': company_name,
        }

        api_url = 'https://api.enterpriseservice.cn/mini-program-index-api/third_info/blur_basic_detail'
        try:

            response = requests.get(
                url=api_url,
                params=params)
            result = response.json()
            return {
                "total": result['data']['total'],
                'rows': [{"companyName": x['name'], "companyCode": x['credit_code']} for x in
                         result['data']['data'][(page_num - 1) * page_size:page_num * page_size]],
                'pageNum': page_num, 'pageSize': page_size,
                'hasNext': result['data']['total'] > page_num * page_size
            }
        except Exception as e:
            logger.exception("查询企业接口报错")
            return {"total": 0, "pageNum": page_num, "pageSize": page_size, "rows": [], "hasNext": False}
        finally:
            asyncio.create_task(save_api_call_info(url=api_url, params=params, user_id=user_id))

    @classmethod
    def searchCompanyNameTianYan(cls, company_name: str, user_id: str, page_num: int = 1, page_size: int = 100) -> Dict[
        str, Any]:
        """
            从 TianYanCha 获取企业名称，并进行“假”分页。
            （TianYanCha API 实际上不支持分页，但我们仍然接受 pageNum 和 pageSize 参数，
             并模拟分页行为。 如果未找到任何结果，则 total 为 0，否则为 1。）
            """
        import requests
        token = TianYanChaConfig.TIANYAN_TOKEN #
        headers = {'Authorization': token}

        if company_name in PROVINCE_CAPITALS:
            company_name = company_name + 'a'

        params = {
            'word': company_name,
        }

        api_url = 'http://open.api.tianyancha.com/services/open/search/2.0'
        try:

            response = requests.get(
                url=api_url,
                params=params,
                headers=headers)
            result = response.json()
            return {
                "total": result['result']['total'],
                'rows': [{"companyName": x['name'], "companyCode": x['creditCode']} for x in
                         result['result']['items'][(page_num - 1) * page_size:page_num * page_size]
                         if x.get('creditCode') != ''],
                'pageNum': page_num, 'pageSize': page_size,
                'hasNext': result['result']['total'] > page_num * page_size
            }
        except Exception as e:
            logger.exception("查询企业接口报错")
            return {"total": 0, "pageNum": page_num, "pageSize": page_size, "rows": [], "hasNext": False}
        finally:
            asyncio.create_task(save_api_call_info(url=api_url, params=params, user_id=user_id))


if __name__ == '__main__':
    print(AppCompanyNameService.searchCompanyNameTianYan("小米", user_id='b45ed59602f011f0a25fde33fdbe77d2'))
