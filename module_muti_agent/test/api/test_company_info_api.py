import requests
import json

# 替换成你的天眼查 API Token


# 随便找一个测试关键词：可以是公司名 / 统一社会信用代码
import os
import json
import requests

# ---- 配置区 ----
# 建议从环境变量里读，方便和线上保持一致
TOKEN = "cbe408f0-a5ff-4ef7-a400-35577bf51bb2"
TEST_COMPANY_CODE = "华城瑞讯(北京)信息科技有限公司"  # 或者统一社会信用代码，比如: "91110108551385082L"

def test_business_data():
    # "http://open.api.tianyancha.com/services/open/ic/baseinfo/normal"
    base_url = "http://open.api.tianyancha.com/services/open/ic/baseinfoV2/2.0"
    params = {
        "keyword": TEST_COMPANY_CODE
    }
    headers = {
        "Authorization": TOKEN
    }

    print("=== TianYanCha baseinfo/normal 接口连通性测试 ===")
    print("Request URL:", base_url)
    print("Params:", params)

    try:
        resp = requests.get(base_url, headers=headers, params=params, timeout=10)
        print("HTTP Status Code:", resp.status_code)

        # 不是 200 直接看原始响应
        if resp.status_code != 200:
            print("❌ 非 200 响应，返回内容：")
            print(resp.text)
            return

        # 尝试解析 JSON
        try:
            data = resp.json()
        except json.JSONDecodeError:
            print("❌ 返回不是合法 JSON：")
            print(resp.text)
            return

        # 业务码检查
        error_code = data.get("error_code")
        reason = data.get("reason")
        print("error_code:", error_code)
        print("reason:", reason)

        if error_code == 0:
            print("✅ 接口联通成功，Token 有效。返回关键信息预览：")
            result = data.get("result", {})
            print(result)
            # 打印部分关键字段，确认结构
            preview = {
                "name": result.get("name"),
                "id": result.get("id"),
                "creditCode": result.get("creditCode"),
                "regNumber": result.get("regNumber"),
                "regStatus": result.get("regStatus"),
                "industry": result.get("industry"),
            }
            print(preview)
        else:
            print("⚠️ 业务错误，请检查 Token/权限/参数：")
            print(json.dumps(data, ensure_ascii=False, indent=2))

    except requests.exceptions.RequestException as e:
        print("❌ 请求异常：", str(e))

if __name__ == "__main__":
    if not TOKEN or TOKEN == "YOUR_TYC_API_TOKEN":
        print("⚠️ 请先在环境变量 TYC_API_TOKEN 中配置真实的天眼查 Token 或直接修改脚本中的 TOKEN。")
    test_business_data()
