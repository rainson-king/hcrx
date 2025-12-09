import asyncio
import random
from io import BytesIO

from markitdown import MarkItDown
from requests import Response

from module_agent.utils.sse_utils import sse_data
from utils.common_util import url_to_markdown, AssertUtil


async def read_queue(queue: asyncio.Queue[tuple]):
    max_percent = 0
    while True:
        percent, item = await queue.get()
        if percent == 100:
            yield item
            break
        max_percent = max(max_percent, percent)
        if max_percent > percent:
            continue
        yield item


async def check_ext(file_name):
    AssertUtil.true_service(
        file_name.endswith(".doc") or file_name.endswith(".docx") or file_name.endswith(".pdf"),
        "文件只支持doc,docx,pdf")


async def emit_progress(message:str, queue: asyncio.Queue[tuple], start=0, stop=100,data:dict=None):
    if start>=100:
        await queue.put((start, await sse_data({'progress': start, 'message': message, "data": data})))
        return
    while start < stop:
        await queue.put((start, await sse_data({'progress': start, 'message': message, "data":data})))
        start += 1
        await asyncio.sleep(round(random.uniform(0, 1), 1))



async def parse_md(file_name, content):
    if file_name.endswith('.docx') or file_name.endswith('.doc'):
        parsed_text = await url_to_markdown(content, file_name)
    else:
        md = MarkItDown()
        response = Response()
        response._content = content
        response.raw = BytesIO(content)
        parsed_text = md.convert(response).text_content
    return parsed_text
