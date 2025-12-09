import asyncio
import inspect
import io
import json
import os
import re
import subprocess
import tempfile
from asyncio import CancelledError
from functools import wraps
from typing import Any, Dict, List, Literal, Union, Optional, Callable, AsyncIterator
from datetime import datetime, timezone
from typing import Any, Dict, List, Literal, Union

import anyio
import pandas as pd
import qrcode
from fastapi import Request
from openpyxl import Workbook
from openpyxl.styles import Alignment, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
from redis.asyncio import Redis
from sqlalchemy.engine.row import Row

# should pip install sse-starlette==2.4.1
# pip uninstall psycopg psycopg-binary psycopg-c
# pip install "psycopg[binary]"
# pip install volcengine
# when using langgraph studio sse-starlette-2.1.3

from sse_starlette.event import ServerSentEvent, ensure_bytes
from starlette.types import Send

from sse_starlette import ServerSentEvent

from config.database import Base
from config.env import CachePathConfig
from exceptions.exception import ServiceException
import os
import httpx
from utils.log_util import logger
from module_admin.service.redis_stream_service import write_to_stream, read_from_stream, listen_stop
from module_agent.service.ocr_service import ocr_image
from utils.log_util import logger


def worship():
    print("系统启动")


def get_uuid():
    """
    生成uuid
    """
    import uuid
    return uuid.uuid1().hex

# 定义通用转换函数（可复用）
def sqlalchemy_model_to_dict(db_model, exclude_fields=None):
    exclude = exclude_fields or []
    
    """将 SQLAlchemy 模型转为只包含数据库字段的字典"""
    return {
        col.name: getattr(db_model, col.name) 
        for col in db_model.__table__.columns
        if col.name not in exclude  # 排除指定字段
    }

async def get_sysconfig(request: Request, key: str):
    """
    获取配置
    """
    return await get_config_from_redis(request.app.state.redis, key)


async def get_config_from_redis(redis: Redis, key: str, default=None):
    """
    获取配置
    """
    from config.enums import RedisInitKeyConfig
    return await redis.get(f'{RedisInitKeyConfig.SYS_CONFIG.key}:{key}') or default


async def get_redis_config(key, default=None):
    from config.enums import RedisInitKeyConfig
    from server import redis_instance
    return await redis_instance.get(f'{RedisInitKeyConfig.SYS_CONFIG.key}:{key}') or default


async def gen_qrcode(data: str, **kwargs):
    """
        box_size=10,
        border=4,
    """
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        **kwargs
    )
    qr.add_data(data)
    qr.make(fit=True)

    img = qr.make_image(fill_color="black", back_color="white")

    img_byte_io = io.BytesIO()
    img.save(img_byte_io, format='PNG')
    img_byte_io.seek(0)
    return img_byte_io


class SqlalchemyUtil:
    """
    sqlalchemy工具类
    """

    @classmethod
    def base_to_dict(
            cls, obj: Union[Base, Dict],
            transform_case: Literal['no_case', 'snake_to_camel', 'camel_to_snake'] = 'no_case'
    ):
        """
        将sqlalchemy模型对象转换为字典

        :param obj: sqlalchemy模型对象或普通字典
        :param transform_case: 转换得到的结果形式，可选的有'no_case'(不转换)、'snake_to_camel'(下划线转小驼峰)、'camel_to_snake'(小驼峰转下划线)，默认为'no_case'
        :return: 字典结果
        """
        if isinstance(obj, Base):
            base_dict = obj.__dict__.copy()
            base_dict.pop('_sa_instance_state', None)
        elif isinstance(obj, dict):
            base_dict = obj.copy()
        if transform_case == 'snake_to_camel':
            return {CamelCaseUtil.snake_to_camel(k): v for k, v in base_dict.items()}
        elif transform_case == 'camel_to_snake':
            return {SnakeCaseUtil.camel_to_snake(k): v for k, v in base_dict.items()}

        return base_dict

    @classmethod
    def serialize_result(
            cls, result: Any, transform_case: Literal['no_case', 'snake_to_camel', 'camel_to_snake'] = 'no_case'
    ):
        """
        将sqlalchemy查询结果序列化

        :param result: sqlalchemy查询结果
        :param transform_case: 转换得到的结果形式，可选的有'no_case'(不转换)、'snake_to_camel'(下划线转小驼峰)、'camel_to_snake'(小驼峰转下划线)，默认为'no_case'
        :return: 序列化结果
        """
        if isinstance(result, (Base, dict)):
            return cls.base_to_dict(result, transform_case)
        elif isinstance(result, list):
            return [cls.serialize_result(row, transform_case) for row in result]
        elif isinstance(result, Row):
            if all([isinstance(row, Base) for row in result]):
                return [cls.base_to_dict(row, transform_case) for row in result]
            elif any([isinstance(row, Base) for row in result]):
                return [cls.serialize_result(row, transform_case) for row in result]
            else:
                result_dict = result._asdict()
                if transform_case == 'snake_to_camel':
                    return {CamelCaseUtil.snake_to_camel(k): v for k, v in result_dict.items()}
                elif transform_case == 'camel_to_snake':
                    return {SnakeCaseUtil.camel_to_snake(k): v for k, v in result_dict.items()}
                return result_dict
        return result


class CamelCaseUtil:
    """
    下划线形式(snake_case)转小驼峰形式(camelCase)工具方法
    """

    @classmethod
    def snake_to_camel(cls, snake_str: str):
        """
        下划线形式字符串(snake_case)转换为小驼峰形式字符串(camelCase)

        :param snake_str: 下划线形式字符串
        :return: 小驼峰形式字符串
        """
        # 分割字符串
        words = snake_str.split('_')
        # 小驼峰命名，第一个词首字母小写，其余词首字母大写
        return words[0] + ''.join(word.capitalize() for word in words[1:])

    @classmethod
    def transform_result(cls, result: Any):
        """
        针对不同类型将下划线形式(snake_case)批量转换为小驼峰形式(camelCase)方法

        :param result: 输入数据
        :return: 小驼峰形式结果
        """
        return SqlalchemyUtil.serialize_result(result=result, transform_case='snake_to_camel')


class SnakeCaseUtil:
    """
    小驼峰形式(camelCase)转下划线形式(snake_case)工具方法
    """

    @classmethod
    def camel_to_snake(cls, camel_str: str):
        """
        小驼峰形式字符串(camelCase)转换为下划线形式字符串(snake_case)

        :param camel_str: 小驼峰形式字符串
        :return: 下划线形式字符串
        """
        # 在大写字母前添加一个下划线，然后将整个字符串转为小写
        words = re.sub('(.)([A-Z][a-z]+)', r'\1_\2', camel_str)
        return re.sub('([a-z0-9])([A-Z])', r'\1_\2', words).lower()

    @classmethod
    def transform_result(cls, result: Any):
        """
        针对不同类型将下划线形式(snake_case)批量转换为小驼峰形式(camelCase)方法

        :param result: 输入数据
        :return: 小驼峰形式结果
        """
        return SqlalchemyUtil.serialize_result(result=result, transform_case='camel_to_snake')


def bytes2human(n, format_str='%(value).1f%(symbol)s'):
    """Used by various scripts. See:
    http://goo.gl/zeJZl

    >>> bytes2human(10000)
    '9.8K'
    >>> bytes2human(100001221)
    '95.4M'
    """
    symbols = ('B', 'KB', 'MB', 'GB', 'TB', 'PB', 'EB', 'ZB', 'YB')
    prefix = {}
    for i, s in enumerate(symbols[1:]):
        prefix[s] = 1 << (i + 1) * 10
    for symbol in reversed(symbols[1:]):
        if n >= prefix[symbol]:
            value = float(n) / prefix[symbol]
            return format_str % locals()
    return format_str % dict(symbol=symbols[0], value=n)


def bytes2file_response(bytes_info):
    yield bytes_info


def export_list2excel(list_data: List):
    """
    工具方法：将需要导出的list数据转化为对应excel的二进制数据

    :param list_data: 数据列表
    :return: 字典信息对应excel的二进制数据
    """
    df = pd.DataFrame(list_data)
    binary_data = io.BytesIO()
    df.to_excel(binary_data, index=False, engine='openpyxl')
    binary_data = binary_data.getvalue()

    return binary_data


def get_excel_template(header_list: List, selector_header_list: List, option_list: List[dict]):
    """
    工具方法：将需要导出的list数据转化为对应excel的二进制数据

    :param header_list: 表头数据列表
    :param selector_header_list: 需要设置为选择器格式的表头数据列表
    :param option_list: 选择器格式的表头预设的选项列表
    :return: 模板excel的二进制数据
    """
    # 创建Excel工作簿
    wb = Workbook()
    # 选择默认的活动工作表
    ws = wb.active

    # 设置表头文字
    headers = header_list

    # 设置表头背景样式为灰色，前景色为白色
    header_fill = PatternFill(start_color='ababab', end_color='ababab', fill_type='solid')

    # 将表头写入第一行
    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col_num)
        cell.value = header
        cell.fill = header_fill
        # 设置列宽度为16
        ws.column_dimensions[chr(64 + col_num)].width = 12
        # 设置水平居中对齐
        cell.alignment = Alignment(horizontal='center')

    # 设置选择器的预设选项
    options = option_list

    # 获取selector_header的字母索引
    for selector_header in selector_header_list:
        column_selector_header_index = headers.index(selector_header) + 1

        # 创建数据有效性规则
        header_option = []
        for option in options:
            if option.get(selector_header):
                header_option = option.get(selector_header)
        dv = DataValidation(type='list', formula1=f'"{",".join(header_option)}"')
        # 设置数据有效性规则的起始单元格和结束单元格
        dv.add(
            f'{get_column_letter(column_selector_header_index)}2:{get_column_letter(column_selector_header_index)}1048576'
        )
        # 添加数据有效性规则到工作表
        ws.add_data_validation(dv)

    # 保存Excel文件为字节类型的数据
    file = io.BytesIO()
    wb.save(file)
    file.seek(0)

    # 读取字节数据
    excel_data = file.getvalue()

    return excel_data


def get_filepath_from_url(url: str):
    """
    工具方法：根据请求参数获取文件路径

    :param url: 请求参数中的url参数
    :return: 文件路径
    """
    file_info = url.split('?')[1].split('&')
    task_id = file_info[0].split('=')[1]
    file_name = file_info[1].split('=')[1]
    task_path = file_info[2].split('=')[1]
    filepath = os.path.join(CachePathConfig.PATH, task_path, task_id, file_name)

    return filepath


class AssertUtil:
    @classmethod
    def true(cls, test: bool, e: Exception):
        if not test:
            raise e

    @classmethod
    def true_service(cls, test: Union[bool, Any], msg: str, data: any = None):
        cls.true(test, ServiceException(message=msg, data=data))


def validate_phone_number(phone: str) -> bool:
    return bool(re.match(r"^1[3-9]\d{9}$", phone))



async def run_coupled_tasks(coro1, coro2):
    """
    运行两个相互关联的协程任务，当其中一个退出时，另一个也会被取消并退出
    
    Args:
        coro1: 第一个协程
        coro2: 第二个协程
        
    Returns:
        tuple: 两个协程的返回结果
        
    Example:
        async def task1():
            for i in range(5):
                print(f"Task 1: {i}")
                await asyncio.sleep(1)
            print("Task 1 completed")
            
        async def task2():
            for i in range(10):
                print(f"Task 2: {i}")
                await asyncio.sleep(0.5)
            print("Task 2 completed")
            
        # 使用示例
        await run_coupled_tasks(task1(), task2())
    """
    import asyncio
    
    async def wrap_task(task, name):
        try:
            result = await task
            return result
        except asyncio.CancelledError:
            logger.error(f"{name} was cancelled")
            raise
        except Exception as e:
            logger.error(f"{name} encountered an error: {e}")
            raise
    
    # 创建任务
    task1 = asyncio.create_task(wrap_task(coro1, "Task1"))
    task2 = asyncio.create_task(wrap_task(coro2, "Task2"))
    
    # 等待任何一个任务完成
    done, pending = await asyncio.wait([task1, task2], return_when=asyncio.FIRST_COMPLETED)
    
    # 取消还未完成的任务
    for task in pending:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
    
    # 获取已完成任务的结果
    results = []
    for task in done:
        try:
            result = await task
            results.append(result)
        except Exception as e:
            results.append(e)
    
    return tuple(results)


async def download_file_from_url(url: str, target_path: str) -> bool:
    """
    从指定 URL 下载文件到本地路径
    """
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.get(url)
            response.raise_for_status()
            with open(target_path, 'wb') as f:
                for chunk in response.iter_bytes(chunk_size=1024 * 1024):  # 1MB 分块写入
                    if chunk:
                        f.write(chunk)
            return True
    except Exception as e:
        logger.exception(f"下载失败: {e}")
        return False

async def delete_local_file(path: str):
    """
    安全删除本地文件
    """
    try:
        if os.path.exists(path):
            os.remove(path)
            logger.debug(f"已删除本地文件: {path}")
    except Exception as e:
        logger.exception(f"删除文件失败: {e}")

async def sse_ping(self, send: Send) -> None:
    """Periodically send ping messages to keep the connection alive on proxies.
    - frequenccy ca every 15 seconds.
    - Alternatively one can send periodically a comment line (one starting with a ':' character)
    """
    default_send_timeout=self.send_timeout if self.send_timeout else self.DEFAULT_PING_INTERVAL
    while self.active:
        await anyio.sleep(self._ping_interval)
        _sse_ping = (
            self.ping_message_factory()
            if self.ping_message_factory
            else ServerSentEvent(
                comment=f"ping - {datetime.now(timezone.utc)}", sep=self.sep
            )
        )
        ping_bytes = ensure_bytes(_sse_ping, self.sep)
        #logger.debug("ping: %s", ping_bytes)
        with anyio.move_on_after(default_send_timeout) as cancel_scope:
            async with self._send_lock:
                if self.active:
                    await send(
                        {
                            "type": "http.response.body",
                            "body": ping_bytes,
                            "more_body": True,
                        }
                    )
        if cancel_scope and cancel_scope.cancel_called:
            if hasattr(self.body_iterator, "aclose"):
                await self.body_iterator.aclose()
            #中断
            logger.error("sse ping超时中断")
            break


def parse_sse(result: str) -> ServerSentEvent | None:
    if not result or result.strip() == "":
        return None
    lines = result.strip().split("\n")
    sse = ServerSentEvent()
    for line in lines:
        if line.startswith("data: "):
            sse.data = json.loads(line[6:])
        if line.startswith("event: "):
            sse.event = line[7:]
        if line.startswith("id: "):
            sse.id = line[4:]
        if line.startswith("retry: "):
            sse.retry = int(line[7:])
    return sse


def parse_content(data: dict, agent: str, result: dict):
    if "content" not in data:
        return result
    if "content" not in result[agent]:
        result[agent]['content'] = ""
    result[agent]['content'] += data["content"]
    return result


def parse_tool_call(data: dict, agent: str, result: dict) -> str | None:
    if "tool_calls" not in data:
        return None
    if "tool_calls" not in result[agent]:
        result[agent]['tool_calls'] = {}
    tool_calls = data["tool_calls"]
    tool_call_id = None
    for tool_call in tool_calls:
        tool_call_name = tool_call["name"]
        tool_call_id= tool_call["id"]
        if not tool_call_name:
            return None
        if tool_call_id not in result[agent]['tool_calls']:
            result[agent]['tool_calls'][tool_call_id] = {"id": tool_call_id, "name": tool_call_name, "args": ""}
    return tool_call_id


def parse_tool_call_chunks(data: dict, agent: str, tool_call_name: str, result: dict):
    if "tool_call_chunks" not in data:
        return result
    if tool_call_name == "":
        return result
    chunks = data["tool_call_chunks"]
    for chunk in chunks:
        result[agent]['tool_calls'][tool_call_name]['args'] += chunk['args']


def parse_lines(lines: list[str]):
    result_dict = {}
    tool_call_name = ""
    for line in lines:
        if not line:
            continue
        sse = parse_sse(line)
        event_type = sse.event
        data = sse.data
        if event_type == "interrupt":
            result_dict['interrupt'] = {
                "id": data["id"], "content": data["content"],
                "finish_reason": data["finish_reason"], "options": data["options"]}
            continue
        agent = data['agent']
        if agent not in result_dict:
            result_dict[agent] = {}
        parse_content(data, agent, result_dict)
        buf_tool_call_name = parse_tool_call(data, agent, result_dict)
        if buf_tool_call_name:
            tool_call_name = buf_tool_call_name
        parse_tool_call_chunks(data, agent, tool_call_name, result_dict)
        if "finish_reason" in data and tool_call_name:
            result_dict[agent]['tool_calls'][tool_call_name]['args'] = json.loads(
                result_dict[agent]['tool_calls'][tool_call_name]['args'])
            tool_call_name = ""
    if "planner" in result_dict and 'content' in result_dict['planner']:
        if result_dict['planner']['content'].startswith("```") and result_dict['planner']['content'].endswith("```"):
            result_dict['planner']['content'] = result_dict['planner']['content'][8:-3]
        try:
            result_dict['planner']['content'] = json.loads(result_dict['planner']['content'])
        except:
            pass
    return result_dict

async def auto_await(func:Callable,*args, **kwargs):
        if inspect.iscoroutinefunction(func):
            return await func(*args, **kwargs)
        else:
            return func(*args, **kwargs)

class AsyncResponse:
    def __init__(self, func: AsyncIterator[str], *args, **kwargs):
        self.que=asyncio.Queue()
        self.func = func

    async def event_generator(self):
        asyncio.create_task(self.stream())
        try:
            while True:
                item = await self.que.get()
                if item == "___END___":
                    break
                yield item
        except asyncio.CancelledError:
            logger.info("客户端断开连接")
    async def stream(self):
        async for item in self.func:
            await self.que.put(item)
        await self.que.put("___END___")


class AsyncCacheResponse:
    prefix="chat_cache:"
    def __init__(self, func: AsyncIterator[str], user_id: str):
        self.user_id = user_id
        self.func = func
        self.stream_name=f'{self.prefix}{self.user_id}'
        self.que = asyncio.Queue()
    async def event_generator(self):
        asyncio.create_task(self.stream())
        try:
            while True:
                item = await self.que.get()
                if item == "___END___":
                    break
                yield item
        except asyncio.CancelledError:
            logger.error(f"客户端断开连接,{self.stream_name}")
    async def stream(self):
        async def wrap():
            try:
                async with write_to_stream(self.stream_name) as put:
                    async for item in self.func:
                        await self.que.put(item)
                        await put({"data": item})
                    await self.que.put("___END___")
            except CancelledError:
                logger.error(f"生产被终止,{self.stream_name}")
                await self.que.put("___END___")
                raise
        await run_coupled_tasks(wrap(), listen_stop(self.stream_name))



def convert_doc_to_docx(doc_path, docx_path):
    command = ['libreoffice', '--headless', '--convert-to', 'docx', doc_path, '--outdir',
               os.path.dirname(docx_path)]

    subprocess.run(command, check=True)

async def url_to_markdown(content, name:str)->str:
    import tempfile
    with tempfile.TemporaryDirectory() as tmp_dir:
        local_path = os.path.join(tmp_dir, name)
        with open(local_path, 'wb') as f:
            f.write(content)

        if name.endswith('.doc'):
            # 先转成 .docx
            new_name = os.path.splitext(name)[0] + '.docx'
            converted_path = os.path.join(tmp_dir, new_name)
            convert_doc_to_docx(local_path,converted_path)

            local_path = converted_path
        return await docx_to_markdown_pandoc(local_path)

async def docx_to_markdown_pandoc(file_path: str) -> str:
    import pypandoc
    """
    使用 pandoc 将 .docx 文件转换为 Markdown 格式

    :param file_path: 本地文件路径或临时路径
    :return: Markdown 格式的字符串
    """
    with tempfile.TemporaryDirectory() as tmp_dir:
        output = pypandoc.convert_file(file_path, 'gfm',extra_args=[f'--extract-media={tmp_dir}'])
        # logger.debug(f"测试:{output}")
        for rootPath,dirs,files in os.walk(tmp_dir):
            # logger.debug(f"测试1:{rootPath}，{dirs}, {files}")
            for file in files:
                # logger.debug(f"测试2：{file}")
                if file.endswith('.png') or file.endswith(".jpeg") or file.endswith('.jpg') or file.endswith('.bmp'):
                    file_path = os.path.join(rootPath, file)
                    # logger.debug(f"测试3：{file_path}")
                    #把markdown里面的占位符替换成base64
                    # response=await ocr_image(file_path)
                    # # logger.debug(f"测试4：{response}")
                    # result=response['data']['text']
                    # 暂时不识别图片内容
                    result = ""
                    output = re.sub(r'<img\b[^>]*src="([^"]*)"[^>]*>', result, output)
    return output

def redis_cache(enabled: bool = False, ttl: int = 3600, key: Optional[str] = None):
    """
    缓存可以支持json_dumps 的结果否则会报错
    必须提供key
    调用函数必须提供包含{key}的关键字参数
    假设key=a  那么调用时  func(a="a")可以触发缓存,func("a")则无法触发缓存
    example:
    @redis_cache(enabled=True,key="key_a")
    def some_func(key_a="a"):
        print(key_a)
        return "adasdf"
    some_func(key_a="hello") #可以触发缓存
    some_func("hello")       #不会触发缓存
    """

    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            if not enabled:
                return await auto_await(func, *args, **kwargs)
            from server import redis_instance as redis
            if key and kwargs and key in kwargs:
                resolved_key = f"redis_cache.{func.__module__}.{func.__name__}.{kwargs[key]}"
            else:
                return await auto_await(func, *args, **kwargs)
            cached = await redis.get(resolved_key)
            if cached is not None:
                return json.loads(cached)
            result = await auto_await(func, *args, **kwargs)
            await redis.setex(resolved_key, ttl, json.dumps(result))
            return result

        return wrapper

    return decorator

if __name__ == '__main__':
    asyncio.run(docx_to_markdown_pandoc("./1.docx"))



async def sse_ping(self, send: Send) -> None:
    """Periodically send ping messages to keep the connection alive on proxies.
    - frequenccy ca every 15 seconds.
    - Alternatively one can send periodically a comment line (one starting with a ':' character)
    """
    default_send_timeout=self.send_timeout if self.send_timeout else self.DEFAULT_PING_INTERVAL
    while self.active:
        await anyio.sleep(self._ping_interval)
        _sse_ping = (
            self.ping_message_factory()
            if self.ping_message_factory
            else ServerSentEvent(
                comment=f"ping - {datetime.now(timezone.utc)}", sep=self.sep
            )
        )
        ping_bytes = ensure_bytes(_sse_ping, self.sep)
        #logger.debug("ping: %s", ping_bytes)
        with anyio.move_on_after(default_send_timeout) as cancel_scope:
            async with self._send_lock:
                if self.active:
                    await send(
                        {
                            "type": "http.response.body",
                            "body": ping_bytes,
                            "more_body": True,
                        }
                    )
        if cancel_scope and cancel_scope.cancel_called:
            if hasattr(self.body_iterator, "aclose"):
                await self.body_iterator.aclose()
            #中断
            logger.error("sse ping超时中断")
            break