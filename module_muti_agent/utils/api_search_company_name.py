from typing import Any, Dict, List, Optional
import os
import httpx


async def async_search_company_topn_names(
    company_name: str,
    topn: int = 3,
    *,
    base_url: str = "http://open.api.tianyancha.com/services/open/search/2.0",
    timeout: float = 10.0,
    token: Optional[str] = None,
    client: Optional["httpx.AsyncClient"] = None,
) -> Dict[str, Any]:
    """
    查询天眼查并返回前 topn 个公司名称（精简版入口，只用这一个即可）。

    返回统一结构:
    {
        "ok": True/False,
        "status_code": int 或 None,
        "error": None 或 str,
        "companies": [name1, name2, ...]
    }
    """
    # 优先使用入参 token，其次环境变量
    # token = token or os.getenv("TIANYANCHA_TOKEN")
    token = "cbe408f0-a5ff-4ef7-a400-35577bf51bb2"
    if not token:
        return {
            "ok": False,
            "status_code": None,
            "error": "Missing TIANYANCHA_TOKEN",
            "companies": [],
        }

    # 合法化 topn
    if not isinstance(topn, int) or topn <= 0:
        topn = 1

    created_client = False
    if client is None:
        client = httpx.AsyncClient(timeout=timeout)
        created_client = True

    try:
        resp = await client.get(
            base_url,
            params={"word": company_name},
            headers={"Authorization": token},
        )

        status_code = resp.status_code
        # 尝试解析 JSON，不行就用文本错误信息
        try:
            raw = resp.json()
        except Exception:
            raw = resp.text

        if not (200 <= status_code < 300):
            return {
                "ok": False,
                "status_code": status_code,
                "error": raw,
                "companies": [],
            }

        # 天眼查结构解析
        data = raw or {}
        result = data.get("result") or {}
        items: List[Dict[str, Any]] = result.get("items") or []

        companies = [
            item.get("name", "")
            for item in items[:topn]
            if item.get("name")
        ]

        return {
            "ok": True,
            "status_code": status_code,
            "error": None,
            "companies": companies,
        }

    except Exception as e:
        return {
            "ok": False,
            "status_code": None,
            "error": str(e),
            "companies": [],
        }
    finally:
        if created_client:
            await client.aclose()



