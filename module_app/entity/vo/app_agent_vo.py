from datetime import datetime
from typing import Optional, Union

from pydantic import BaseModel, Field, ConfigDict
from pydantic.alias_generators import to_camel

from module_admin.annotation.pydantic_annotation import as_query
from module_admin.entity.vo.common_vo import BasePageModel


class AppAgentAddModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    agent_name: Optional[str] = Field(default=None, description='agent名称')
    status: Optional[int] = Field(default=None, description='agent状态,0-不可用,1-可用')
    icon: Optional[str] = Field(default=None, description='agent图标')
    description: Optional[str] = Field(default=None, description='agent描述')
    extend: Optional[Union[dict, None]] = Field(default=None, description='agent扩展字段')
    sort: Optional[int] = Field(default=None, description='agent排序')


class AppAgentUpdateModel(AppAgentAddModel):
    id: Optional[str] = Field(default=None, description='agent主键ID')


class AppAgentModel(AppAgentUpdateModel):
    create_by: Optional[str] = Field(default=None, description='agent创建人')
    create_time: Optional[datetime] = Field(default=None, description='agent创建时间')
    update_by: Optional[str] = Field(default=None, description='agent更新人')
    update_time: Optional[datetime] = Field(default=None, description='agent更新时间')


@as_query
class AppAgentQueryModel(BasePageModel):
    agent_name: Optional[str] = Field(default=None, description='agent名称')
    status: Optional[int] = Field(default=None, description='agent状态,0-不可用,1-可用')



class KnowledgeQueryModel(BaseModel):
    collection_name: Optional[str] = Field(default=None, description='知识库名称',alias="name")
    query: Optional[str] = Field(default=None, description='查询内容')
    query_param: Optional[dict] = Field(default={}, description='查询参数')
    limit : Optional[int] = Field(default=10, description='查询条数')
    dense_weight: Optional[int] = Field(default=0.5, description='权重')
    project: Optional[str] = Field(default='default', description='知识库名称')
    pre_processing: Optional[dict] = Field(default={}, description='预处理')
    post_processing: Optional[dict] = Field(default={}, description='后处理')