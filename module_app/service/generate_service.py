import asyncio
import os

import httpx

from utils.log_util import logger


class DeerflowService:

    @classmethod
    async def stream(
            cls,
            session_id: str,
            message: str,
            resources: None | list = None,
            auto_accepted_plan: bool = False,
            enable_background_investigation: bool = False,
            max_plan_iterations: int = 1,
            max_step_num: int = 3,
            max_search_results: int = 3,
            post_data: None | dict = None,
            **kwargs,
    ):
        base_url = os.environ.get("DEERFLOW_URL")
        url = f"{base_url}/api/chat/stream"
        data = post_data or {
            "messages": [
                {
                    "role": "user",
                    "content": message
                }
            ],
            "thread_id": session_id,
            "resources": resources or [],
            "auto_accepted_plan": auto_accepted_plan,
            "enable_background_investigation": enable_background_investigation,
            "max_plan_iterations": max_plan_iterations,
            "max_step_num": max_step_num,
            "max_search_results": max_search_results,
            **kwargs
        }

        with httpx.Client() as client:
            with client.stream("POST", url, json=data, timeout=300) as response:
                logger.info(f"df:{data['thread_id']} Status Code: {response.status_code}")
                lines = []
                for line in response.iter_lines():
                    if line == "":
                        if lines:
                            yield ("\n".join(lines)) + "\n\n"
                            lines = []
                    else:
                        lines.append(line)

    @classmethod
    async def download_document(cls, content):
        base_url = os.environ.get("DEERFLOW_URL")
        url = f"{base_url}/api/md2docx"
        data = {"md": content}

        with httpx.Client() as client:
            with client.stream("POST", url, json=data, timeout=300) as response:
                response.raise_for_status()
                for chunk in response.iter_bytes(chunk_size=1024 * 1024):  # 1MB 分块写入
                    yield chunk

async def main():
    async for x in DeerflowService.stream("123", "hello"):
        print(x)


if __name__ == '__main__':
    os.environ['DEERFLOW_URL'] = 'http://localhost:8000'
    asyncio.run(main())
