import requests
from datetime import datetime, date

# ⚠️ 换成你自己的 webhook 地址，不要泄露到公网仓库
WEBHOOK_URL = "https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=c41c3218-ce7e-4a3e-a745-fc46c329d2d1"


def days_to_new_year(target: date) -> int:
    """计算距离 target 还剩多少天（按日期差，不含当天）"""
    today = date.today()
    return (target - today).days


def send_wecom_text(content: str):
    """往企业微信自定义机器人发送 text 消息"""
    payload = {
        "msgtype": "text",
        "text": {
            "content": content,
            "mentioned_list": [],
            "mentioned_mobile_list": [],
        },
    }
    resp = requests.post(WEBHOOK_URL, json=payload, timeout=5)
    resp.raise_for_status()
    data = resp.json()
    if data.get("errcode") != 0:
        raise RuntimeError(f"Send failed: {data}")
    return data


def main():
    # 你说的过年日期：2026-02-15
    target_date = date(2026, 2, 15)

    left_days = days_to_new_year(target_date)

    # 组装要发到群里的文案
    msg = (
        f"还有{left_days}天过年！\n"
        "兄弟姐妹们，一会日报都发群里 不用@大家"
    )

    print("准备发送内容：")
    print(msg)

    result = send_wecom_text(msg)
    print("发送结果：", result)


if __name__ == "__main__":
    main()
