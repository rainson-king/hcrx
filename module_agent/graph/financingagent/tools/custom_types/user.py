from typing import Optional
from pydantic import BaseModel, ConfigDict, Field
from datetime import datetime
from enum import Enum
from typing import Any, Dict

class UserStatusEnum(str, Enum):
    """用户状态枚举"""
    ACTIVE = "active"
    INACTIVE = "inactive"
    SUSPENDED = "suspended"


class VIPStatusEnum(int, Enum):
    """VIP状态枚举"""
    NON_VIP = 0  # 非VIP用户
    VIP = 1  # VIP用户


class UserInfo(BaseModel):
    """用户信息模型"""

    id: str = Field(..., description="用户ID")
    user_name: str = Field(..., alias="userName", description="用户名")
    phonenumber: str = Field(..., description="手机号码")
    open_id: str = Field(..., alias="openId", description="开放ID")
    avatar: str = Field(..., description="头像URL")
    vip_expire_time: str = Field(..., alias="vipExpireTime", description="VIP过期时间")
    status: str = Field(..., description="用户状态")
    vip_user: VIPStatusEnum = Field(..., alias="vipUser", description="是否付费用户,0:否,1:是")
    report_count: int = Field(..., alias="reportCount", description="可用生成报告的次数")

    # Pydantic V2 新配置语法
    model_config = ConfigDict(
        # 替换 allow_population_by_field_name
        populate_by_name=True,
        # 替换 use_enum_values
        use_enum_values=True,
        # 其他配置...
        extra="forbid",  # 禁止额外字段
        frozen=False,  # 如果需要不可变对象设为True
    )

    @property
    def is_vip(self) -> bool:
        """检查是否为VIP用户"""
        return self.vip_user == VIPStatusEnum.VIP

    @property
    def is_vip_active(self) -> bool:
        """检查VIP是否有效"""
        if not self.is_vip:
            return False

        try:
            # 处理时间格式（支持带Z的ISO格式）
            expire_time_str = self.vip_expire_time.replace('Z', '+00:00')
            expire_time = datetime.fromisoformat(expire_time_str)
            return datetime.now().astimezone() < expire_time
        except (ValueError, AttributeError):
            return False

    @property
    def can_generate_report(self) -> bool:
        """检查是否可以生成报告"""
        return self.report_count > 0 and (self.is_vip_active or self.report_count > 0)

    def consume_report(self) -> bool:
        """消耗一次报告生成次数"""
        if self.can_generate_report:
            self.report_count -= 1
            return True
        return False

    def add_report_count(self, count: int = 1) -> None:
        """增加报告生成次数"""
        if count > 0:
            self.report_count += count

    def to_dict(self) -> dict:
        """转换为字典（保持TypeScript字段名）"""
        return {
            'id': self.id,
            'userName': self.user_name,
            'phonenumber': self.phonenumber,
            'openId': self.open_id,
            'avatar': self.avatar,
            'vipExpireTime': self.vip_expire_time,
            'status': self.status,
            'vipUser': self.vip_user.value if isinstance(self.vip_user, Enum) else self.vip_user,
            'reportCount': self.report_count
        }

    def model_dump(self, *args, **kwargs) -> Dict[str, Any]:
        """使用Pydantic V2的序列化方法"""
        # 优先使用Pydantic V2的序列化方法
        data = super().model_dump(*args, **kwargs)

        # 确保枚举值被正确序列化
        if 'vipUser' in data and isinstance(data['vipUser'], Enum):
            data['vipUser'] = data['vipUser'].value

        return data

    @classmethod
    def from_api_response(cls, data: dict) -> 'UserInfo':
        """从API响应创建UserInfo对象"""
        return cls(
            id=data.get('id', ''),
            user_name=data.get('userName', ''),
            phonenumber=data.get('phonenumber', ''),
            open_id=data.get('openId', ''),
            avatar=data.get('avatar', ''),
            vip_expire_time=data.get('vipExpireTime', ''),
            status=data.get('status', 'active'),
            vip_user=data.get('vipUser', 0),
            report_count=data.get('reportCount', 0)
        )

    # Pydantic V2 兼容性方法
    def dict(self, *args, **kwargs) -> Dict[str, Any]:
        """兼容V1的dict方法"""
        import warnings
        warnings.warn("使用model_dump()代替dict()", DeprecationWarning, stacklevel=2)
        return self.model_dump(*args, **kwargs)

    @classmethod
    def parse_obj(cls, data: Any) -> 'UserInfo':
        """兼容V1的parse_obj方法"""
        import warnings
        warnings.warn("使用model_validate()代替parse_obj()", DeprecationWarning, stacklevel=2)
        return cls.model_validate(data)

# class UserInfo(BaseModel):
#     """用户信息模型"""
#
#     id: str = Field(..., description="用户ID")
#     user_name: str = Field(..., alias="userName", description="用户名")
#     phonenumber: str = Field(..., description="手机号码")
#     open_id: str = Field(..., alias="openId", description="开放ID")
#     avatar: str = Field(..., description="头像URL")
#     vip_expire_time: str = Field(..., alias="vipExpireTime", description="VIP过期时间")
#     status: str = Field(..., description="用户状态")
#     vip_user: VIPStatusEnum = Field(..., alias="vipUser", description="是否付费用户,0:否,1:是")
#     report_count: int = Field(..., alias="reportCount", description="可用生成报告的次数")
#
#     class Config:
#         # 允许使用字段名别名
#         allow_population_by_field_name = True
#         # 使用枚举值
#         use_enum_values = True
#
#     @property
#     def is_vip(self) -> bool:
#         """检查是否为VIP用户"""
#         return self.vip_user == VIPStatusEnum.VIP
#
#     @property
#     def is_vip_active(self) -> bool:
#         """检查VIP是否有效"""
#         if not self.is_vip:
#             return False
#
#         try:
#             expire_time = datetime.fromisoformat(self.vip_expire_time.replace('Z', '+00:00'))
#             return datetime.now().astimezone() < expire_time
#         except (ValueError, AttributeError):
#             return False
#
#     @property
#     def can_generate_report(self) -> bool:
#         """检查是否可以生成报告"""
#         return self.report_count > 0 and (self.is_vip_active or self.report_count > 0)
#
#     def consume_report(self) -> bool:
#         """消耗一次报告生成次数"""
#         if self.can_generate_report:
#             self.report_count -= 1
#             return True
#         return False
#
#     def add_report_count(self, count: int = 1) -> None:
#         """增加报告生成次数"""
#         if count > 0:
#             self.report_count += count
#
#     def to_dict(self) -> dict:
#         """转换为字典（保持TypeScript字段名）"""
#         return {
#             'id': self.id,
#             'userName': self.user_name,
#             'phonenumber': self.phonenumber,
#             'openId': self.open_id,
#             'avatar': self.avatar,
#             'vipExpireTime': self.vip_expire_time,
#             'status': self.status,
#             'vipUser': self.vip_user.value if isinstance(self.vip_user, Enum) else self.vip_user,
#             'reportCount': self.report_count
#         }
#
#     @classmethod
#     def from_api_response(cls, data: dict) -> 'UserInfo':
#         """从API响应创建UserInfo对象"""
#         return cls(
#             id=data.get('id', ''),
#             user_name=data.get('userName', ''),
#             phonenumber=data.get('phonenumber', ''),
#             open_id=data.get('openId', ''),
#             avatar=data.get('avatar', ''),
#             vip_expire_time=data.get('vipExpireTime', ''),
#             status=data.get('status', 'active'),
#             vip_user=data.get('vipUser', 0),
#             report_count=data.get('reportCount', 0)
#         )


# 创建响应包装类
class UserInfoResponse(BaseModel):
    """用户信息响应包装"""
    success: bool = Field(..., description="是否成功")
    data: UserInfo = Field(..., description="用户数据")
    message: Optional[str] = Field(None, description="消息")
    code: int = Field(200, description="状态码")

    @classmethod
    def success(cls, user_info: UserInfo, message: str = "成功") -> 'UserInfoResponse':
        """创建成功响应"""
        return cls(success=True, data=user_info, message=message, code=200)

    @classmethod
    def error(cls, message: str, code: int = 500) -> 'UserInfoResponse':
        """创建错误响应"""
        return cls(success=False, data=UserInfo(), message=message, code=code)