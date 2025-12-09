import os

import requests
import httpx
from utils.common_util import AssertUtil
from utils.log_util import logger


async def notify_report_authorized(report_id: str, company_code: str) -> bool:
    return await generate_agent_report(report_id, company_code)
    # try:
    #     node_url = os.getenv("NODE_SERVICE_ENDPOINT")
    #     node_auth = os.getenv("NODE_SERVICE_AUTH")
    #     headers = {'Authorization': "Basic " + node_auth, 'Content-Type': 'application/json'}
    #     json_data = {'reportId': report_id, 'type': 'financing', "companyCode": company_code}
    #     response = requests.post(f'{node_url}/api/report/generate-auth', headers=headers, json=json_data, timeout=10)
    #     response.raise_for_status()
    #     result = response.json()
    #     AssertUtil.true_service("code" in result and result["code"] == 200, "通知node失败:" + response.text)
    #     return True
    # except:
    #     logger.exception(f"通知node出错,report_id:{report_id}")
    #     return False


async def notify_report_authorized_other_report(report_id: str, url: str) -> bool:
    return await generate_final_eight_report(report_id, url)


async def generate_agent_report(report_id: str, company_code: str) -> bool:
    try:
        node_url = os.getenv("NODE_SERVICE_ENDPOINT")
        node_auth = os.getenv("NODE_SERVICE_AUTH")
        headers = {'Authorization': "Basic " + node_auth, 'Content-Type': 'application/json'}
        json_data = {
            "reportId": report_id,
            "type": "FinancingAuth",
            "payload": {"companyCode": company_code}
        }
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.post(f'{node_url}/api/report/generate-agent-report', headers=headers,
                                         json=json_data)
            response.raise_for_status()
            result = response.json()
            AssertUtil.true_service("code" in result and result["code"] == 200, "通知node失败:" + response.text)
            return True
    except:
        logger.exception(f"通知node出错,report_id:{report_id}")
        return False


async def generate_final_eight_report(report_id, url: str) -> bool:
    try:
        node_url = os.getenv("NODE_SERVICE_ENDPOINT")
        node_auth = os.getenv("NODE_SERVICE_AUTH")
        headers = {'Authorization': "Basic " + node_auth, 'Content-Type': 'application/json'}
        json_data = {
            "reportId": report_id,
            "payload": {"url": url}
        }
        try:
            safe_log = {
                "endpoint": f"{node_url}/api/report/generate-financing-other-report",
                "reportId": report_id,
                "url_len": len(url) if url else 0
            }
            logger.info(f"[node_service.final_eight] 请求准备: {safe_log}")
        except Exception:
            logger.exception("[node_service.final_eight] 请求准备日志异常")
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.post(f'{node_url}/api/report/generate-financing-other-report', headers=headers,
                                         json=json_data)
            response.raise_for_status()
            result = response.json()
            AssertUtil.true_service("code" in result and result["code"] == 200, "通知node失败:" + response.text)
            try:
                logger.info(f"[node_service.final_eight] 请求成功: status={response.status_code}, code={result.get('code')}")
            except Exception:
                logger.exception("[node_service.final_eight] 成功日志异常")
            return True
    except:
        logger.exception(f"通知node出错,report_id:{report_id}")
        return False
