import asyncio
import json
import math
from datetime import datetime, timedelta

import httpx
import requests

from config.env import FundsAlertConfig
from module_app.dao.app_company_dao import AppCompanyDao
from module_app.entity.do.app_company_do import ApiInterfaceMoney
from module_tool.util.function_business_data_util import logger
from utils.common_util import get_uuid


def get_tianyancha_cishu():
    cookies = {
        'HWWAFSESTIME': '1743151524209',
        'HWWAFSESID': 'e8426739c89a50a4e4',
        'qimo_seosource_0': '%E7%AB%99%E5%86%85',
        'qimo_seokeywords_0': '',
        'uuid_658cce70-d9dc-11e9-96c6-833900356dc6': 'be8f6055-98a1-4421-b050-37f33d8f6b03',
        'sajssdk_2015_cross_new_user': '1',
        'sensorsdata2015jssdkcross': '%7B%22distinct_id%22%3A%22195dbed6cabfa1-0e14821266ae518-26011d51-1821369-195dbed6cac1b37%22%2C%22first_id%22%3A%22%22%2C%22props%22%3A%7B%22%24latest_traffic_source_type%22%3A%22%E7%9B%B4%E6%8E%A5%E6%B5%81%E9%87%8F%22%2C%22%24latest_search_keyword%22%3A%22%E6%9C%AA%E5%8F%96%E5%88%B0%E5%80%BC_%E7%9B%B4%E6%8E%A5%E6%89%93%E5%BC%80%22%2C%22%24latest_referrer%22%3A%22%22%7D%2C%22identities%22%3A%22eyIkaWRlbnRpdHlfY29va2llX2lkIjoiMTk1ZGJlZDZjYWJmYTEtMGUxNDgyMTI2NmFlNTE4LTI2MDExZDUxLTE4MjEzNjktMTk1ZGJlZDZjYWMxYjM3In0%3D%22%2C%22history_login_id%22%3A%7B%22name%22%3A%22%22%2C%22value%22%3A%22%22%7D%7D',
        'qimo_seosource_658cce70-d9dc-11e9-96c6-833900356dc6': '%E7%AB%99%E5%86%85',
        'qimo_seokeywords_658cce70-d9dc-11e9-96c6-833900356dc6': '',
        'qimo_xstKeywords_658cce70-d9dc-11e9-96c6-833900356dc6': '',
        'href': 'https%3A%2F%2Fopen.tianyancha.com%2F',
        'accessId': '658cce70-d9dc-11e9-96c6-833900356dc6',
        'Hm_lvt_23d6403092c656fcea362d3fe90d8665': '1743151526',
        'HMACCOUNT': '1A8116B067B55157',
        'Hm_lpvt_23d6403092c656fcea362d3fe90d8665': '1743151534',
        'pageViewNum': '2',
        'JSESSIONID': 'E2650CD08F510FF9EBD2043922B5AF16',
    }

    headers = {
        'Content-Type': 'application/json;charset=UTF-8',
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36',
    }

    json_data = {
        'mobile': '18249153812',
        'password': 'WOaidabai991215',
        'rememberMe': True,
    }

    response = requests.post(
        'https://open.tianyancha.com/open-security/user/login.json',
        cookies=cookies,
        headers=headers,
        json=json_data,
    )

    token = response.headers.get('Set-Cookie').split(';')[0].split('=')[1]

    cookies1 = {
        'X-TOKEN': token
    }

    params1 = {
        'authSecret': 'cbe408f0-a5ff-4ef7-a400-35577bf51bb2',
    }

    response1 = requests.get(
        'https://open.tianyancha.com/open-admin/invoke/count.json',
        params=params1,
        cookies=cookies1,
        headers=headers,
    )

    tyc_pt_count = response1.json().get('data')['minusCount']

    params3 = {
        'authSecret': 'b886ea48-3a69-4342-a198-b838a0a477fa',
    }

    response3 = requests.get(
        'https://open.tianyancha.com/open-admin/invoke/count.json',
        params=params3,
        cookies=cookies1,
        headers=headers,
    )

    tyc_jh_count = response3.json().get('data')['minusCount']

    return {
        'tyc_pt_count': tyc_pt_count,
        'tyc_jh_count': tyc_jh_count,
        'cookies': cookies1,
        'header': headers
    }


def get_weifengqi_money():
    import requests

    headers = {
        'accept': 'application/json, text/plain, */*',
        'accept-language': 'zh-CN,zh;q=0.9',
        'content-type': 'application/json',
        'dnt': '1',
        'origin': 'https://www.wfq2020.com',
        'priority': 'u=1, i',
        'referer': 'https://www.wfq2020.com/',
        'sec-ch-ua': '"Chromium";v="134", "Not:A-Brand";v="24", "Google Chrome";v="134"',
        'sec-ch-ua-mobile': '?0',
        'sec-ch-ua-platform': '"Windows"',
        'sec-fetch-dest': 'empty',
        'sec-fetch-mode': 'cors',
        'sec-fetch-site': 'same-site',
        'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36',
    }

    json_data = {
        'loginSource': 'UniversalChangeVsa',
        'mobile': '15810185309',
        'userId': '',
        'userName': '15810185309',
        'type': 2,
        'password': 'a123456789',
    }

    response = requests.post(
        'https://api.wfq2020.com/channel-api/external-channel/open/integration/temporaryVsa/login',
        headers=headers,
        json=json_data,
    )

    json_data1 = {
        'loginSource': 'UniversalChangeVsa',
        'mobile': '15810185309',
        'userId': '21738',
        'userName': '华城瑞讯（北京）信息科技有限公司-1',
        'type': 2,
        'password': 'a123456789',
    }

    response1 = requests.post(
        'https://api.wfq2020.com/channel-api/external-channel/open/integration/auth/compatibleLogin/pwd',
        headers=headers,
        json=json_data1,
    )

    headers1 = {

        'channel-user-token': response1.json()['data']['accessToken'],
        'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36',
    }

    response3 = requests.get('https://api.wfq2020.com/rpa-channel-api/external-channel/basic/home/getAccountInfo',
                             headers=headers1)

    response4 = requests.get(
        'https://api.enterpriseservice.cn/cloud-credit2-api/external-channel/basic/channel_admin/precharge_account/consume_detail?item_id=&undefined=&start_time=2024-12-28+16:35:08&end_time=2025-03-28+16:35:08&relate_user_id=&company_name=&promote_type=&belong_staff_id=&belong_site_id=&channelid=10572&channel_id=10572',
        headers=headers1,
    )

    return {
        'wfq_rpa_money': response3.json().get('data')['balance'],
        'wfq_app_money': response4.json().get('data')['balance'] * 20,
        "header": headers1
    }


# 7天内的税价
def get_weifengqi_shui_money(current, size, start_time, end_time, headers1):
    wfq_rpa_days_shui_money = 0
    while True:
        params3 = {
            'current': current,
            'size': size,
            'startTime': start_time,
            'endTime': end_time,
        }

        response5 = requests.get(
            'https://api.wfq2020.com/rpa-channel-api/external-channel/basic/account/consumeEnt',
            params=params3,
            headers=headers1,
        )

        data = response5.json().get('data', {})
        records1 = data.get('records', [])

        pages1 = data.get('pages', 0)

        for record in records1:
            wfq_rpa_days_shui_money += record.get('consumptionAmount', 0)

        # 检查是否有更多数据
        if pages1 < current:
            break

        current += 1
    return wfq_rpa_days_shui_money


# 7天内的工商价
def get_weifengqi_gongshang_money(current, size, start_time, end_time, headers1):
    wfq_rpa_days_gs_money = 0
    while True:
        params3 = {
            'current': current,
            'size': size,
            'startTime': start_time,
            'endTime': end_time,
        }

        response6 = requests.get(
            'https://api.wfq2020.com/rpa-channel-api/external-channel/basic/account/consumeSequen',
            params=params3,
            headers=headers1,
        )

        data = response6.json().get('data', {})
        records = data.get('records', [])

        pages = data.get('pages', 0)

        for record in records:
            wfq_rpa_days_gs_money += record.get('consumptionAmount', 0)

        # 检查是否有更多数据
        if pages < current:
            break

        current += 1

    return wfq_rpa_days_gs_money


def get_weifengqi_app_days_money(start_time, end_time, header):
    wfq_app_days_money = 0
    max_time = None
    previous_max_time = None
    while True:

        params = {
            'start_time': f'{start_time} 00:00:00',
            'end_time': f'{end_time} 23:59:59',
            'channelid': '10572',
            'channel_id': '10572'
        }
        if max_time is not None:
            params['max_time'] = max_time

        response = requests.get(
            'https://api.enterpriseservice.cn/cloud-credit2-api/external-channel/basic/channel_admin/precharge_account/consume_detail',
            params=params,
            headers=header,
        )
        data = response.json().get('data', {})
        details = data.get('details', [])

        # 如果 details 为空，跳出循环
        if not details:
            break

        if data.get('total') == 0:
            break

        for detail in details:
            amount_str = detail.get('amount', '')
            if amount_str:
                amount = float(amount_str.lstrip('-'))  # 去掉前面的 '-'
                wfq_app_days_money += amount * 20
            else:
                wfq_app_days_money += 0

        max_time = data.get('max_time')
        if max_time is None:
            break

        if max_time == previous_max_time:
            break

        # 临时存储 比较用
        previous_max_time = max_time

        if len(details) < 20:
            break

    return wfq_app_days_money


def get_putong_tianyancha_cishu(ps, pn, tianyan_start_time, tianyan_end_time, ty_header, ty_cookies):
    ty_pt_days_count = 0
    params = {
        'ps': ps,
        'pn': pn,
        'startTime': tianyan_start_time,
        'endTime': tianyan_end_time,
        'billingMode': '2',
        'authSecret': 'cbe408f0-a5ff-4ef7-a400-35577bf51bb2',
    }

    response = requests.get('https://open.tianyancha.com/open-admin/org/order.json', params=params, cookies=ty_cookies,
                            headers=ty_header)

    data = response.json().get('data', {})
    records = data.get('items', [])
    for record in records:
        ty_pt_days_count += record.get('icount', 0)

    return ty_pt_days_count


def get_juhe_tianyancha_cishu(ps, pn, tianyan_start_time, tianyan_end_time, ty_header, ty_cookies):
    ty_ju_days_count = 0

    params = {
        'ps': ps,
        'pn': pn,
        'startTime': tianyan_start_time,
        'endTime': tianyan_end_time,
        'billingMode': '2',
        'authSecret': 'b886ea48-3a69-4342-a198-b838a0a477fa',
    }

    response = requests.get('https://open.tianyancha.com/open-admin/org/order.json', params=params, cookies=ty_cookies,
                            headers=ty_header)

    data = response.json().get('data', {})
    records = data.get('items', [])
    for record in records:
        ty_ju_days_count += record.get('icount', 0)

    return ty_ju_days_count


def get_days_of_tianyancha_weifengqi_money():
    results = get_weifengqi_money()
    tyResult = get_tianyancha_cishu()

    ty_header = tyResult["header"]
    ty_cookies = tyResult["cookies"]
    tyc_pt_count = tyResult["tyc_pt_count"]
    tyc_jh_count = tyResult["tyc_jh_count"]

    wfq_rpa_money = results["wfq_rpa_money"]
    wfq_app_money = results["wfq_app_money"]
    header = results["header"]
    # 计算时间范围
    weifeng_end_time = datetime.now().strftime('%Y-%m-%d')
    weifeng_start_time = (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d')
    current = 1
    size = 30

    # tianyan
    tianyan_end_time = datetime.now().strftime('%Y%m%d')
    tianyan_start_time = (datetime.now() - timedelta(days=7)).strftime('%Y%m%d')
    ps = 10
    pn = 1

    wfq_rpa_days_shui_money = get_weifengqi_shui_money(current, size, weifeng_start_time, weifeng_end_time, header)
    wfq_rpa_days_gs_money = get_weifengqi_gongshang_money(current, size, weifeng_start_time, weifeng_end_time, header)
    wfq_app_days_money = get_weifengqi_app_days_money(weifeng_start_time, weifeng_end_time, header)

    wfq_rpa_days_moneys = wfq_rpa_days_shui_money + wfq_rpa_days_gs_money

    tyc_pt_days_count = get_putong_tianyancha_cishu(ps, pn, tianyan_start_time, tianyan_end_time, ty_header, ty_cookies)
    tyc_ju_days_count = get_juhe_tianyancha_cishu(ps, pn, tianyan_start_time, tianyan_end_time, ty_header, ty_cookies)

    if wfq_rpa_days_moneys != 0:
        wfq_rpa_days_money = round(wfq_rpa_days_moneys / 7, 2)
    else:
        wfq_rpa_days_money = 0

    if wfq_app_days_money != 0:
        wfq_app_days_money = round(wfq_app_days_money / 7, 2)
    else:
        wfq_app_days_money = 0

    if tyc_pt_days_count != 0:
        tyc_pt_days_cishu = math.ceil(tyc_pt_days_count / 7)
    else:
        tyc_pt_days_cishu = 0

    if tyc_ju_days_count != 0:
        tyc_ju_days_cishu = math.ceil(tyc_ju_days_count / 7)
    else:
        tyc_ju_days_cishu = 0

    return {
        'wfq_rpa_money': wfq_rpa_money,
        'wfq_app_money': wfq_app_money,
        "wfq_rpa_days_money": wfq_rpa_days_money,
        "wfq_app_days_money": wfq_app_days_money,
        'tyc_pt_count': tyc_pt_count,
        'tyc_jh_count': tyc_jh_count,
        "tyc_pt_days_cishu": tyc_pt_days_cishu,
        "tyc_ju_days_cishu": tyc_ju_days_cishu,
    }


class AppMoneyService:
    # 微风企RPA机器人
    wfq_rpa_url = FundsAlertConfig.WEIFENGQI_RPA_URL
    wfq_app_url = FundsAlertConfig.WEIFENGQI_APP_URL
    tyc_pt_url = FundsAlertConfig.TIANYANCHA_PUTONG_URL
    tyc_jh_url = FundsAlertConfig.TIANYANCHA_JUHE_URL
    other_yc_url = FundsAlertConfig.MORE_YICHANG_URL

    # 一级预警
    wfq_rpa_yu_one_money = FundsAlertConfig.WEIFENGQI_RPA_YUJING_ONE_MONEY
    wfq_app_yu_one_money = FundsAlertConfig.WEIFENGQI_APP_YUJING_ONE_MONEY
    tyc_pt_yu_one_count = FundsAlertConfig.TIANYANCHA_PUTONG_YUJING_ONE_COUNT
    tyc_jh_yu_one_count = FundsAlertConfig.TIANYANCHA_JUHE_YUJING_ONE_COUNT

    # 二级预警
    wfq_rpa_yu_two_money = FundsAlertConfig.WEIFENGQI_RPA_YUJING_TWO_MONEY
    wfq_app_yu_two_money = FundsAlertConfig.WEIFENGQI_APP_YUJING_TWO_MONEY
    tyc_pt_yu_two_count = FundsAlertConfig.TIANYANCHA_PUTONG_YUJING_TWO_COUNT
    tyc_jh_yu_two_count = FundsAlertConfig.TIANYANCHA_JUHE_YUJING_TWO_COUNT

    # 紧急预警
    wfq_rpa_yu_three_money = FundsAlertConfig.WEIFENGQI_RPA_YUJING_THREE_MONEY
    wfq_app_yu_three_money = FundsAlertConfig.WEIFENGQI_APP_YUJING_THREE_MONEY
    tyc_pt_yu_three_count = FundsAlertConfig.TIANYANCHA_PUTONG_YUJING_THREE_COUNT
    tyc_jh_yu_three_count = FundsAlertConfig.TIANYANCHA_JUHE_YUJING_THREE_COUNT

    @classmethod
    async def getApiCallCostSum(cls, query_db, level: int):
        logger.info(f"定时执行获取金额预警-等级{level}级预警")
        # 获取所有统计结果
        results = await AppCompanyDao.get_api_call_money(query_db)

        TY_SHIJI = get_tianyancha_cishu()
        tyc_pt_count = TY_SHIJI["tyc_pt_count"]
        tyc_jh_count = TY_SHIJI["tyc_jh_count"]

        WFQ_SHIJI = get_weifengqi_money()
        wfq_rpa_money = WFQ_SHIJI["wfq_rpa_money"]
        wfq_app_money = WFQ_SHIJI["wfq_app_money"]

        # 初始化预警列表
        alerts = []

        # 根据不同的预警级别添加预警
        if level == 1:
            # 一级预警
            if cls.wfq_rpa_yu_two_money < wfq_rpa_money <= cls.wfq_rpa_yu_one_money:
                alerts.append({
                    "url": cls.wfq_rpa_url,
                    "title": "❗️微风企RPA金额一级预警",
                    "content": f"**微风企RPA余额已不足** （剩余额度：**{wfq_rpa_money}** 元）"
                               f"（当前消耗：**{results['rpa_total_cost']}** 元），请及时充值。"
                })
            if cls.tyc_pt_yu_two_count < tyc_pt_count - results['ty_calls'] <= cls.tyc_pt_yu_one_count:
                alerts.append({
                    "url": cls.tyc_pt_url,
                    "title": "❗️天眼查普通接口调用量一级预警",
                    "content": f"**天眼查普通接口**调用次数即将达限（剩余额度：**{tyc_pt_count - results['ty_calls']}** 次）"
                               f"（当前消耗：**{results['ty_calls']}** 次），请及时处理。"
                })
            if cls.tyc_jh_yu_two_count < tyc_jh_count - results['ty_026_calls'] <= cls.tyc_jh_yu_one_count:
                alerts.append({
                    "url": cls.tyc_jh_url,
                    "title": "❗️天眼查组合接口调用量一级预警",
                    "content": f"**天眼查组合接口**调用次数即将达限（剩余额度：**{tyc_jh_count - results['ty_026_calls']}** 次）"
                               f"（当前消耗：**{results['ty_026_calls']}** 次），请及时处理。"
                })
            if cls.wfq_app_yu_two_money < wfq_app_money <= cls.wfq_app_yu_one_money:
                alerts.append({
                    "url": cls.wfq_app_url,
                    "title": "❗️微风企APP金额一级预警",
                    "content": f"**小程序端余额已不足**（剩余额度：**{wfq_app_money}** 元）"
                               f"（当前消耗：**{results['id_total_cost']}** 元），请及时充值。"
                })
        elif level == 2:
            # 二级预警
            if cls.wfq_rpa_yu_three_money < wfq_rpa_money <= cls.wfq_rpa_yu_two_money:
                alerts.append({
                    "url": cls.wfq_rpa_url,
                    "title": "❗️微风企RPA金额二级预警",
                    "content": f"**微风企RPA余额已不足** （剩余额度：**{wfq_rpa_money}** 元）"
                               f"（当前消耗：**{results['rpa_total_cost']}** 元），请及时充值。"
                })
            if cls.tyc_pt_yu_three_count < tyc_pt_count - results['ty_calls'] <= cls.tyc_pt_yu_two_count:
                alerts.append({
                    "url": cls.tyc_pt_url,
                    "title": "❗️天眼查普通接口调用量二级预警",
                    "content": f"**天眼查普通接口**调用次数即将达限（剩余额度：**{tyc_pt_count - results['ty_calls']}** 次）"
                               f"（当前消耗：**{results['ty_calls']}** 次），请及时处理。"
                })
            if cls.tyc_jh_yu_three_count < tyc_jh_count - results['ty_026_calls'] <= cls.tyc_jh_yu_two_count:
                alerts.append({
                    "url": cls.tyc_jh_url,
                    "title": "❗️天眼查组合接口调用量二级预警",
                    "content": f"**天眼查组合接口**调用次数即将达限（剩余额度：**{tyc_jh_count - results['ty_026_calls']}** 次）"
                               f"（当前消耗：**{results['ty_026_calls']}** 次），请及时处理。"
                })
            if cls.wfq_app_yu_three_money < wfq_app_money <= cls.wfq_app_yu_two_money:
                alerts.append({
                    "url": cls.wfq_app_url,
                    "title": "❗️微风企APP金额二级预警",
                    "content": f"**小程序端余额已不足**（剩余额度：**{wfq_app_money}** 元）"
                               f"（当前消耗：**{results['id_total_cost']}** 元），请及时充值。"
                })
        elif level == 3:
            # 紧急预警
            if wfq_rpa_money <= cls.wfq_rpa_yu_three_money:
                alerts.append({
                    "url": cls.wfq_rpa_url,
                    "title": "❗️微风企RPA金额紧急预警",
                    "content": f"**微风企RPA余额已不足** （剩余额度：**{wfq_rpa_money}** 元）"
                               f"（当前消耗：**{results['rpa_total_cost']}** 元），请及时充值。"
                })
            if tyc_pt_count - results['ty_calls'] <= cls.tyc_pt_yu_three_count:
                alerts.append({
                    "url": cls.tyc_pt_url,
                    "title": "❗️天眼查普通接口调用量紧急预警",
                    "content": f"**天眼查普通接口**调用次数即将达限（剩余额度：**{tyc_pt_count - results['ty_calls']}** 次）"
                               f"（当前消耗：**{results['ty_calls']}** 次），请及时处理。"
                })
            if tyc_jh_count - results['ty_026_calls'] <= cls.tyc_jh_yu_three_count:
                alerts.append({
                    "url": cls.tyc_jh_url,
                    "title": "❗️天眼查组合接口调用量紧急预警",
                    "content": f"**天眼查组合接口**调用次数即将达限（剩余额度：**{tyc_jh_count - results['ty_026_calls']}** 次）"
                               f"（当前消耗：**{results['ty_026_calls']}** 次），请及时处理。"
                })
            if wfq_app_money <= cls.wfq_app_yu_three_money:
                alerts.append({
                    "url": cls.wfq_app_url,
                    "title": "❗️微风企APP金额紧急预警",
                    "content": f"**小程序端余额已不足**（剩余额度：**{wfq_app_money}** 元）"
                               f"（当前消耗：**{results['id_total_cost']}** 元），请及时充值。"
                })

        # 如果没有触发任何预警则直接返回
        if not alerts:
            return {"status": "no alert"}

        # 发送所有预警消息
        headers = {
            "Content-Type": "application/json; charset=utf-8",
        }

        async with httpx.AsyncClient() as client:
            tasks = []
            for alert in alerts:
                payload = {
                    "msg_type": "interactive",
                    "card": {
                        "config": {"wide_screen_mode": True},
                        "header": {
                            "template": "red" if "金额" in alert["title"] else "orange",
                            "title": {"content": alert["title"], "tag": "plain_text"}
                        },
                        "elements": [
                            {
                                "tag": "div",
                                "text": {
                                    "content": alert["content"],
                                    "tag": "lark_md"
                                }
                            },
                            {
                                "tag": "markdown",
                                "content": "<at id=all></at> 请相关负责人员及时处理"
                            }
                        ]
                    }
                }
                tasks.append(
                    client.post(alert["url"],
                                json=payload,  # 直接传递字典
                                headers=headers)
                )

            # 并发发送所有预警
            responses = await asyncio.gather(*tasks)
            return [response.json() for response in responses]

    @classmethod
    async def get_days_calls(cls, query_db):
        logger.info("定时执行当天消耗预警")
        other_data = get_days_of_tianyancha_weifengqi_money()
        tyc_pt_count = other_data["tyc_pt_count"]  # 当天的
        tyc_jh_count = other_data["tyc_jh_count"]  # 当天的
        tyc_pt_days_cishu = other_data["tyc_pt_days_cishu"]  # 日均消耗天眼查普通
        tyc_ju_days_cishu = other_data["tyc_ju_days_cishu"]  # 日均消耗天眼查聚合
        wfq_rpa_money = other_data["wfq_rpa_money"]
        wfq_app_money = other_data["wfq_app_money"]
        wfq_rpa_days_money = other_data["wfq_rpa_days_money"]  # 微风企rpa日均消耗
        wfq_app_days_money = other_data["wfq_app_days_money"]  # 微风企小程序日均消耗
        # 初始化预警列表
        alerts = []
        # 去数据库查询有没有数据，没有就执行查询，如果有就直接返回 ApiInterfaceMoney
        api_interface_money = await AppCompanyDao.get_api_interface_money_fields(query_db)
        if api_interface_money:
            # 如果存在数据，则更新数据
            api_interface_money.tyc_pt_count = tyc_pt_count
            api_interface_money.tyc_jh_count = tyc_jh_count
            api_interface_money.tyc_pt_days_cishu = tyc_pt_days_cishu
            api_interface_money.tyc_ju_days_cishu = tyc_ju_days_cishu
            api_interface_money.wfq_rpa_money = wfq_rpa_money
            api_interface_money.wfq_app_money = wfq_app_money
            api_interface_money.wfq_rpa_days_money = wfq_rpa_days_money
            api_interface_money.wfq_app_days_money = wfq_app_days_money
            api_interface_money.updated_at = datetime.now()
        else:
            # 如果不存在数据，则插入新数据
            new_api_interface_money = ApiInterfaceMoney(
                id=get_uuid(),
                wfq_rpa_money=wfq_rpa_money,
                wfq_app_money=wfq_app_money,
                wfq_rpa_days_money=wfq_rpa_days_money,
                wfq_app_days_money=wfq_app_days_money,
                tyc_pt_count=tyc_pt_count,
                tyc_jh_count=tyc_jh_count,
                tyc_pt_days_cishu=tyc_pt_days_cishu,
                tyc_ju_days_cishu=tyc_ju_days_cishu,
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
            query_db.add(new_api_interface_money)

        await query_db.commit()
        # 消耗速率预警
        # 微风企RPA消耗速率预警
        rpa_xiaohao = wfq_rpa_money * 0.8
        if wfq_rpa_days_money >= rpa_xiaohao:
            alerts.append({
                "url": cls.wfq_app_url,
                "title": "❗️微风企APP消耗速率预警",
                "content": f"**微风企日均消耗超过余额80% **（剩余额度：**{wfq_rpa_money}** 元）"
                           f"（当天消耗：**{wfq_rpa_days_money}** 元），请及时处理。"
            })

        # 天眼查普通消耗速率预警
        tyc_pt_xiaohao = tyc_pt_count * 0.8
        if tyc_pt_days_cishu >= tyc_pt_xiaohao:
            alerts.append({
                "url": cls.tyc_pt_url,
                "title": "❗️天眼查普通接口调用量消耗速率预警",
                "content": f"**天眼查普通接口**日均调用率超过余额80%（剩余额度：**{tyc_pt_count}** 次）"
                           f"（当天消耗：**{tyc_pt_days_cishu}** 次），请及时处理。"
            })
        # 天眼查聚合消耗速率预警
        tyc_jh_xiaohao = tyc_jh_count * 0.8
        if tyc_ju_days_cishu >= tyc_jh_xiaohao:
            alerts.append({
                "url": cls.tyc_jh_url,
                "title": "❗️天眼查组合接口调用量消耗速率预警",
                "content": f"**天眼查组合接口***日均调用率超过余额80%（剩余额度：**{tyc_jh_count}** 次）"
                           f"（当天消耗：**{tyc_ju_days_cishu}** 次），请及时处理。"
            })
        # 微风企RPA消耗速率预警
        wfq_app_xiaohao = wfq_app_money * 0.8
        if wfq_rpa_days_money >= wfq_app_xiaohao:
            alerts.append({
                "url": cls.wfq_app_url,
                "title": "❗️微风企APP消耗速率预警",
                "content": f"**微风企APP**日均消耗超过余额80%（剩余额度：**{wfq_app_money}** 元）"
                           f"（当天消耗：**{wfq_rpa_days_money}** 元），请及时处理。"
            })

        # 如果没有触发任何预警则直接返回
        if not alerts:
            return {"status": "no alert"}

        # 发送所有预警消息
        headers = {
            "Content-Type": "application/json; charset=utf-8",
        }

        async with httpx.AsyncClient() as client:
            tasks = []
            for alert in alerts:
                payload = {
                    "msg_type": "interactive",
                    "card": {
                        "config": {"wide_screen_mode": True},
                        "header": {
                            "template": "red" if "金额" in alert["title"] else "orange",
                            "title": {"content": alert["title"], "tag": "plain_text"}
                        },
                        "elements": [
                            {
                                "tag": "div",
                                "text": {
                                    "content": alert["content"],
                                    "tag": "lark_md"
                                }
                            },
                            {
                                "tag": "markdown",
                                "content": "<at id=all></at> 请相关负责人员及时处理"
                            }
                        ]
                    }
                }

                tasks.append(
                    client.post(alert["url"],
                                json=payload,  # 直接传递字典
                                headers=headers)
                )

            # 并发发送所有预警
            responses = await asyncio.gather(*tasks)
            return [response.json() for response in responses]

    @classmethod
    async def get_hour_calls(cls, query_db, hours: int = None):

        logger.info(f"定时执行小时预警{hours}")
        # 初始化预警列表
        alerts = []

        api_interface_money = await AppCompanyDao.get_api_interface_money_fields(query_db)
        if api_interface_money:
            # 如果存在数据，拿数据

            tyc_pt_days_cishu = api_interface_money.tyc_pt_days_cishu
            tyc_ju_days_cishu = api_interface_money.tyc_ju_days_cishu
            wfq_rpa_days_money = float(api_interface_money.wfq_rpa_days_money)  # 将 Decimal 转换为 float
            wfq_app_days_money = float(api_interface_money.wfq_app_days_money)  # 将 Decimal 转换为 float

        else:
            return {"status": "no alert"}

        # 最近一小时消耗速率预警
        # 微风企RPA消耗速率小时预警
        hour_results = await AppCompanyDao.get_api_call_daysOrHour_money(query_db, hours=hours)
        rpa_hour_xiaohao = wfq_rpa_days_money * 0.5
        if wfq_rpa_days_money != 0 and hour_results['rpa_total_cost'] >= rpa_hour_xiaohao:
            alerts.append({
                "url": cls.wfq_app_url,
                "title": "❗️微风企RPA近一小时消耗速率预警",
                "content": f"**微风企小时消耗超过日均消耗50%（日消耗为：**{wfq_rpa_days_money} ** 元）"
                           f"（近一小时消耗：**{hour_results['rpa_total_cost']} ** 元），请及时处理。"
            })

        # 天眼查普通消耗速率小时预警
        tyc_pt_hour_xiaohao = tyc_pt_days_cishu * 0.5
        if tyc_pt_days_cishu != 0 and hour_results['ty_calls'] >= tyc_pt_hour_xiaohao:
            alerts.append({
                "url": cls.tyc_pt_url,
                "title": "❗️天眼查普通接口调用量近一小时消耗速率预警",
                "content": f"**天眼查普通接口**小时消耗超过日均消耗50%（日消耗为：**{tyc_pt_days_cishu}** 次）"
                           f"（近一小时消耗：**{hour_results['ty_calls']} ** 次），请及时处理。"
            })

        # 天眼查聚合消耗速率小时预警
        tyc_jh_hour_xiaohao = tyc_ju_days_cishu * 0.5
        if tyc_ju_days_cishu != 0 and hour_results['ty_026_calls'] >= tyc_jh_hour_xiaohao:
            alerts.append({
                "url": cls.tyc_jh_url,
                "title": "❗️天眼查组合接口调用量近一小时消耗速率预警",
                "content": f"**天眼查组合接口**小时消耗超过日均消耗50%（日消耗为：**{tyc_ju_days_cishu}** 次）"
                           f"（近一小时消耗：**{hour_results['ty_026_calls']} ** 次），请及时处理。"
            })

        # 微风企APP消耗速率小时预警
        wfq_app_hour_xiaohao = wfq_app_days_money * 0.5
        if wfq_app_days_money != 0 and hour_results['id_total_cost'] >= wfq_app_hour_xiaohao:
            alerts.append({
                "url": cls.wfq_app_url,
                "title": "❗️微风企APP近一小时消耗速率预警",
                "content": f"**微风企APP**小时消耗超过日均消耗50%（日消耗为：**{wfq_app_days_money}** 元）"
                           f"（近一小时消耗：**{hour_results['id_total_cost']} ** 元），请及时处理。"
            })

        # 如果没有触发任何预警则直接返回
        if not alerts:
            return {"status": "no alert"}

        # 发送所有预警消息
        headers = {
            "Content-Type": "application/json; charset=utf-8",
        }

        async with httpx.AsyncClient() as client:
            tasks = []
            for alert in alerts:
                payload = {
                    "msg_type": "interactive",
                    "card": {
                        "config": {"wide_screen_mode": True},
                        "header": {
                            "template": "red" if "金额" in alert["title"] else "orange",
                            "title": {"content": alert["title"], "tag": "plain_text"}
                        },
                        "elements": [
                            {
                                "tag": "div",
                                "text": {
                                    "content": alert["content"],
                                    "tag": "lark_md"
                                }
                            },
                            {
                                "tag": "markdown",
                                "content": "<at id=all></at> 请相关负责人员及时处理"
                            }
                        ]
                    }
                }

                tasks.append(
                    client.post(alert["url"],
                                json=payload,  # 直接传递字典
                                headers=headers)
                )

            # 并发发送所有预警
            responses = await asyncio.gather(*tasks)
            return [response.json() for response in responses]

    @classmethod
    async def get_high_calls(cls, query_db):

        logger.info("定时执行高频预警")
        # 初始化预警列表
        alerts = []

        # 获取高频调用的接口信息
        high_freq_calls = await AppCompanyDao.get_high_frequency_hour_calls(query_db)

        for call in high_freq_calls:
            user_id = call.user_id
            url_name = call.url_name
            app_call_id = call.app_call_id
            total_calls = call.total_calls

            # 根据接口类型生成预警信息
            if app_call_id.startswith('TY_'):
                alerts.append({
                    "url": FundsAlertConfig.TIANYANCHA_PUTONG_URL,
                    "title": "❗️天眼查普通接口调用量高频预警",
                    "content": f"**用户ID: {user_id}** 的接口 **{url_name}** 在过去10分钟内被调用了 ** {total_calls} ** 次，超过阈值，请及时处理。"
                })
            elif app_call_id.startswith('JH_'):
                alerts.append({
                    "url": FundsAlertConfig.TIANYANCHA_JUHE_URL,
                    "title": "❗️天眼查组合接口调用量高频预警",
                    "content": f"**用户ID: {user_id}** 的接口 **{url_name}** 在过去10分钟内被调用了 ** {total_calls} ** 次，超过阈值，请及时处理。"
                })
            elif app_call_id.startswith('ID_'):
                alerts.append({
                    "url": FundsAlertConfig.WEIFENGQI_APP_URL,
                    "title": "❗️微风企APP接口调用量高频预警",
                    "content": f"**用户ID: {user_id}** 的接口 **{url_name}** 在过去10分钟内被调用了 ** {total_calls} ** 次，超过阈值，请及时处理。"
                })
            elif app_call_id.startswith('RPA_'):
                alerts.append({
                    "url": FundsAlertConfig.WEIFENGQI_RPA_URL,
                    "title": "❗️微风企RPA接口调用量高频预警",
                    "content": f"**用户ID: {user_id}** 的接口 **{url_name}** 在过去10分钟内被调用了 ** {total_calls} ** 次，超过阈值，请及时处理。"
                })

        # 如果没有触发任何预警则直接返回
        if not alerts:
            return {"status": "no alert"}

        # 发送所有预警消息
        headers = {
            "Content-Type": "application/json; charset=utf-8",
        }

        async with httpx.AsyncClient() as client:
            tasks = []
            for alert in alerts:
                payload = {
                    "msg_type": "interactive",
                    "card": {
                        "config": {"wide_screen_mode": True},
                        "header": {
                            "template": "red",
                            "title": {"content": alert["title"], "tag": "plain_text"}
                        },
                        "elements": [
                            {
                                "tag": "div",
                                "text": {
                                    "content": alert["content"],
                                    "tag": "lark_md"
                                }
                            },
                            {
                                "tag": "markdown",
                                "content": "<at id=all></at> 请相关负责人员及时处理"
                            }
                        ]
                    }
                }

                tasks.append(
                    client.post(alert["url"],
                                json=payload,  # 直接传递字典
                                headers=headers)
                )

            # 并发发送所有预警
            responses = await asyncio.gather(*tasks)
            return [response.json() for response in responses]
