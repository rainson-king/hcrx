from typing import Any, Literal, Optional
from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

from module_admin.entity.vo.common_vo import BasePageModel

class AppNoticeResModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    id: Optional[int] = Field(default=0, description="通知公告ID")
    notice_type: Optional[int] = Field(default=0, description="通知公告类型（1通知（版本更新） 2公告）")
    notice_url: Optional[str] = Field(default=None, description="背景图URL")
    notice_version: Optional[str] = Field(default=None, description="小程序更新的版本号")
    notice_content: Optional[str] = Field(default=None, description="通知公告内容")

class AppNoticeCheckResModel(BaseModel):
    isPopUp: Optional[bool] = Field(default=None, description="用户是否已经弹出通知公告：true：已弹出；false：未弹出")

class AppNoticeReqModel(BaseModel):
    userDeviceId: str = Field(..., description="用户临时设备标识")
    noticeMini: Literal[1, 2, 3] = Field(..., description="通知的小程序（1企小叮小程序 2地推小程序 3营销小程序）")

# 以下为管理后台相关DAO处理

class AppNoticeEditReqModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    id: Optional[int] = Field(default=None, description="通知公告ID")
    notice_title: str = Field(..., description="通知公告标题")
    notice_type: Literal[1, 2] = Field(..., description="通知公告类型（1通知（版本更新） 2公告）")
    notice_mini: Literal[1, 2, 3] = Field(..., description="通知的小程序（1企小叮小程序 2地推小程序 3营销小程序）")
    notice_version: Optional[str] = Field(default=None, description="小程序更新的版本号")
    notice_content: Optional[Any] = Field(default=None, description="通知公告内容")
    notice_remark: Optional[Any] = Field(default=None, description="通知公告备注")
    status: Literal["0", "1"] = Field(..., description="通知公告状态（0正常 1停用）")

class AppNoticeListReqModel(BasePageModel):
    noticeTitle: Optional[str] = Field(default=None, description="通知公告标题")
    noticeMini: Optional[Literal[1, 2, 3]] = Field(default=None, description="通知的小程序（1企小叮小程序 2地推小程序 3营销小程序）")
    status: Optional[Literal["0", "1"]] = Field(default=None, description="通知公告状态（0正常 1停用）")

class AppNoticeListResModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    id: Optional[int] = Field(default=None, description="通知公告ID")
    notice_title: Optional[str] = Field(default=None, description="通知公告标题")
    notice_type: Optional[int] = Field(default=None, description="通知公告类型（1通知（版本更新） 2公告）")
    notice_type_value: Optional[str] = Field(default=None, description="通知公告类型（1通知（版本更新） 2公告）")
    notice_mini: Optional[int] = Field(default=None, description="通知的小程序（1企小叮小程序 2地推小程序 3营销小程序）")
    notice_mini_value: Optional[str] = Field(default=None, description="通知的小程序（1企小叮小程序 2地推小程序 3营销小程序）")
    notice_version: Optional[str] = Field(default=None, description="小程序更新的版本号")
    notice_content: Optional[Any] = Field(default=None, description="通知公告内容")
    notice_remark: Optional[Any] = Field(default=None, description="通知公告备注")
    status: Optional[Any] = Field(default=None, description="通知公告状态（0正常 1停用）")
    status_value: Optional[str] = Field(default=None, description="通知公告状态（0正常 1停用）")
    create_time: Optional[Any] = Field(default=None, description="创建时间")

class AppNoticeInfoResModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    id: Optional[int] = Field(default=None, description="通知公告ID")
    notice_title: Optional[str] = Field(default=None, description="通知公告标题")
    notice_type: Optional[int] = Field(default=None, description="通知公告类型（1通知（版本更新） 2公告）")
    notice_type_value: Optional[str] = Field(default=None, description="通知公告类型（1通知（版本更新） 2公告）")
    notice_mini: Optional[int] = Field(default=None, description="通知的小程序（1企小叮小程序 2地推小程序 3营销小程序）")
    notice_mini_value: Optional[str] = Field(default=None, description="通知的小程序（1企小叮小程序 2地推小程序 3营销小程序）")
    notice_version: Optional[str] = Field(default=None, description="小程序更新的版本号")
    notice_content: Optional[Any] = Field(default=None, description="通知公告内容")
    notice_remark: Optional[Any] = Field(default=None, description="通知公告备注")
    status: Optional[Any] = Field(default=None, description="通知公告状态（0正常 1停用）")
    status_value: Optional[str] = Field(default=None, description="通知公告状态（0正常 1停用）")
    create_time: Optional[Any] = Field(default=None, description="创建时间")

class AppNoticeInfoReqModel(BaseModel):
    id: int = Field(..., ge=1, description="通知公告ID")

class AppNoticeHistroyLogModel(BaseModel):
    user_id: Optional[str] = Field(default=None, description="用户id")
    notice_id: Optional[int] = Field(default=None, description="通知公告ID")
