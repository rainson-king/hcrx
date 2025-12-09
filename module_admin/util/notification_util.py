import json

import httpx

from config.env import NotifyMaskConfig
from module_admin.entity.vo.activities_vo import ActivitiesModel
from utils.log_util import logger


async def send_wechat_notification(activity: ActivitiesModel):
    webhook_url = NotifyMaskConfig.ACTIVITY_WEBHOOK_URL

    message = {
        "msgtype": "text",
        "text": {
            "content": (
                "【营销活动通知】\n\n"
                f"活动名称：{activity.activities_name}\n"
                f"活动内容：{activity.activities_description or '无'}\n"
                f"活动人数：{activity.activity_people_num}人\n"
                f"活动成本：{activity.activity_cost}元"
            ),
            "mentioned_list": ["@all"]
        }
    }

    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(webhook_url, json=message)
            if response.status_code != 200:
                logger.error(f"企业微信通知失败，状态码: {response.status_code}, 内容: {response.text}")
    except Exception as e:
        logger.exception(f"发送企业微信消息异常: {str(e)}")


async def send_wechat_notification_partner(partner: dict):
    webhook_url = NotifyMaskConfig.PARTNER_WEBHOOK_URL
    # webhook_url = "https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=560fd683-cbd8-4816-b848-df28ad0dd0b1"

    message = {
        "msgtype": "text",
        "text": {
            "content": (
                f"【服务商入驻通知】\n\n"
                f"服务商名称：{partner['bank_name']}\n"
                f"服务商类别：{partner['type']}\n"
                f"创建时间：{partner['create_time']}\n"
                f"总人数：{partner['total_users']}\n"
                f"启用人数：{partner['active_users']}"
            ),
            "mentioned_list": ["@all"]
        }
    }

    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(webhook_url, json=message)
            if response.status_code != 200:
                logger.error(f"企业微信通知失败，状态码: {response.status_code}, 内容: {response.text}")
    except Exception as e:
        logger.exception(f"发送企业微信消息异常: {str(e)}")
