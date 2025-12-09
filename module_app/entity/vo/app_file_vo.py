from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

from module_admin.annotation.pydantic_annotation import as_query
from module_admin.entity.vo.common_vo import BasePageModel


class AppFileModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)
    id: Optional[str] = Field(default=None, description='文件ID')
    user_id: Optional[str] = Field(default=None, description='用户ID')
    file_name: Optional[str] = Field(default=None, description='文件名称')
    file_path: Optional[str] = Field(default=None, description='文件路径')
    file_size: Optional[int] = Field(default=None, description='文件大小')
    is_app: Optional[bool] = Field(default=True,
                                   description='是否应用文件:False-后台文件user_id记录的是sys_user表的ID,True-前台文件,user_id记录的是app_user表的ID')
    url: Optional[str] = Field(default=None, description='文件url')
    create_time: Optional[datetime] = Field(default=None, description='创建时间')


@as_query
class AppFileQueryModel(BasePageModel, AppFileModel):
    is_app: Optional[bool] = Field(default=None,
                                   description='是否应用文件:False-后台文件user_id记录的是sys_user表的ID,True-前台文件,user_id记录的是app_user表的ID')
