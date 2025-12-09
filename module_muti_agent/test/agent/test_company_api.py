import requests

BASE_URL = "http://localhost:9099"
SESSION_ID = "57fb0286cf4611f0975d80d21df62f7a"
TOKEN = (
    "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9."
    "eyJ1c2VyX2lkIjoiN2ZhZDg4YThiNDY0MTFmMGIwNmM5MjJlYzNiMjc0MWUiLCJ1c2VyX25hbWUiOiIxMzMzMTU3NjczMCIsInBo"
    "b25lIjoiMTMzMzE1NzY3MzAiLCJzZXNzaW9uX2lkIjoiMTY5Njg1NWFjZjQzMTFmMDgwZmU1NjQ3M2NhNjlkZmIiLCJvcGVuaWQi"
    "OiJvdTZYUTYtYkdza0dFaDd5YnFoRzJpem15Yi1BIiwidW5pb25faWQiOiJvblpyUTY0ZVBGRF9jTm9FVGRDdWh6OWFnMWRrIiwi"
    "ZXhwIjoxNzY5ODM4NzQ5fQ.B4fcwXnkpC0v2gLUGIoyIqhItlwaNFyGz4UWf3VS7LQ"
)

def test_query_chat():
    url = f"{BASE_URL}/app/chat/query"
    params = {
        "id": SESSION_ID
    }
    headers = {
        # 如果后端要求 "Bearer xxx"，就改成 f"Bearer {TOKEN}"
        "Authorization": f"Bearer {TOKEN}"
    }

    resp = requests.get(url, params=params, headers=headers, timeout=10)
    print("Status:", resp.status_code)
    try:
        print("JSON:", resp.json())
    except Exception:
        print("Text:", resp.text)

if __name__ == "__main__":
    test_query_chat()
