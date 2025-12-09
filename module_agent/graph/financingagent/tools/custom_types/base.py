import aiohttp
import asyncio
import base64
import json
import os
import mimetypes
from typing import Dict, Any, Optional, TypeVar, Generic, List, Union
from dataclasses import dataclass, field, asdict
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse
import aiohttp
from aiohttp import FormData

T = TypeVar('T')
E = TypeVar('E', bound=Dict[str, Any])

@dataclass
class PyResponse(Generic[T, E]):
    """Python 响应类"""
    code: int
    data: T
    msg: str
    success: bool
    message: Optional[str] = None
    time: str = None
    extra: Optional[Dict[str, Any]] = None  # 添加这一行

    def __post_init__(self):
        if self.time is None:
            self.time = datetime.now().isoformat()
        if self.message is None:
            self.message = self.msg

    @classmethod
    def from_api_response(cls, api_response: Dict[str, Any]) -> 'PyResponse[T, E]':
        """从 API 响应创建 PyResponse 对象"""
        success = api_response.get('success', False)
        code = api_response.get('code', 200 if success else 500)
        msg = api_response.get('msg', '成功' if success else '失败')
        data = api_response.get('data')
        standard_fields = {}  # 添加 'extra'

        # 创建基础响应
        response = cls(
            code=code,
            data=data,
            msg=msg,
            success=success,
            message=api_response.get('message', None),
            extra=standard_fields
        )

        # 添加扩展字段
        for key, value in api_response.items():
            if key not in standard_fields:
                setattr(response, key, value)

        return response

    @classmethod
    def from_json(cls, json_str: str) -> 'PyResponse[T, E]':
        """从 JSON 字符串创建 PyResponse 实例"""
        data = json.loads(json_str)
        return cls(**data)

    @classmethod
    def from_dict(cls, data: dict) -> 'PyResponse[T, E]':
        """从字典创建 PyResponse 实例"""
        return cls(**data)

    def to_json(self) -> str:
        """将实例转换为 JSON 字符串"""
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)

    def to_dict(self) -> dict:
        """将实例转换为字典，支持嵌套对象转换"""
        def convert_to_dict(obj):
            """递归转换对象为字典"""
            if isinstance(obj, (str, int, float, bool, type(None))):
                return obj
            elif isinstance(obj, dict):
                return {k: convert_to_dict(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [convert_to_dict(item) for item in obj]
            elif hasattr(obj, 'to_dict'):
                return obj.to_dict()
            elif hasattr(obj, '__dict__'):
                return {k: convert_to_dict(v) for k, v in obj.__dict__.items() 
                        if not k.startswith('_')}
            else:
                return str(obj)
        
        result = {}
        for key, value in self.__dict__.items():
            if not key.startswith('_'):
                result[key] = convert_to_dict(value)
        
        return result

    def get_data_dict(self) -> Dict[str, Any]:
        """获取 data 字段的字典表示，支持嵌套对象转换"""
        def convert_to_dict(obj):
            """递归转换对象为字典"""
            if isinstance(obj, (str, int, float, bool, type(None))):
                return obj
            elif isinstance(obj, dict):
                return {k: convert_to_dict(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [convert_to_dict(item) for item in obj]
            elif hasattr(obj, 'to_dict'):
                return obj.to_dict()
            elif hasattr(obj, '__dict__'):
                return {k: convert_to_dict(v) for k, v in obj.__dict__.items() 
                        if not k.startswith('_')}
            else:
                return str(obj)
        
        return convert_to_dict(self.data)

    @classmethod
    def success(cls, data: T = None, msg: str = "成功", code: int = 200) -> 'PyResponse[T, E]':
        """创建成功响应"""
        return cls(
            code=code,
            data=data,
            msg=msg,
            success=True
        )

    @classmethod
    def error(cls, msg: str = "失败", code: int = 500, data: T = None) -> 'PyResponse[T, E]':
        """创建错误响应"""
        return cls(
            code=code,
            data=data,
            msg=msg,
            success=False
        )

    def is_success(self) -> bool:
        """检查响应是否成功"""
        return self.success

    def get_data(self) -> T:
        """获取数据字段"""
        return self.data

    def get_message(self) -> str:
        """获取消息"""
        return self.msg or self.message