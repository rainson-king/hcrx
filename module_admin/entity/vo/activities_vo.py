from datetime import datetime
from typing import Optional, List, Dict, ClassVar

from pydantic import BaseModel, ConfigDict, Field, model_validator, field_validator
from pydantic.alias_generators import to_camel
import re


class ActivitiesModel(BaseModel):
    """
        活动类型
    """

    model_config = ConfigDict(alias_generator=to_camel)

    id: Optional[int] = Field(default=None, description='活动ID')
    activities_name: Optional[str] = Field(default=None, description='活动名称')
    activities_description: Optional[str] = Field(default=None, description='活动内容')
    benefit_type: Optional[List[int]] = Field(default=None,
                                              description='权益类型: 1-会员, 2-工商诊断次数, 3-融资报告次数, 4-八大报告')
    report_counts: Optional[Dict[str, int]] = Field(default_factory=dict, description='报告数量配置')
    membership_expire_date: Optional[datetime] = Field(default=None, description='会员权益截止时间')
    member_phone_numbers: Optional[List[str]] = Field(default_factory=list, description='参与手机号列表')

    activity_people_num: Optional[int] = Field(default=0, description='活动参与人数')
    effective_people_num: Optional[int] = Field(default=0, description='权益已生效人数')
    activity_cost: Optional[float] = Field(default=0.0, description='活动总成本')
    create_time: Optional[str] = Field(default=None, description='活动创建时间')
    expire_time: Optional[datetime] = Field(default=None, description='活动结束时间')

    @classmethod
    @field_validator('activities_name')
    def validate_activities_name(cls, v):
        if not v:
            raise ValueError('活动名称不能为空')
        if len(v) > 50:
            raise ValueError('活动名称不能超过50个字符')
        return v

    @classmethod
    @field_validator('benefit_type')
    def validate_benefit_type(cls, v):
        valid_types = [1, 2, 3, 4]
        if not isinstance(v, list) or not all(item in valid_types for item in v):
            raise ValueError(f'权益类型必须是 {valid_types} 的子集，并且允许多选')
        return v

    @classmethod
    @field_validator('member_phone_numbers')
    def validate_member_phones(cls, v):
        pattern = r'^1[3-9]\d{9}$'
        for phone in v:
            if not re.match(pattern, phone.strip()):
                raise ValueError(f'无效的手机号: {phone}')
        return v

    @classmethod
    @field_validator('membership_expire_date', mode='before')
    def parse_expire_date(cls, v):
        if isinstance(v, str):
            try:
                # 尝试多种常见日期格式解析
                for fmt in ('%Y%m%d', '%Y-%m-%d', '%Y/%m/%d'):
                    try:
                        return datetime.strptime(v, fmt)
                    except ValueError:
                        continue
                raise ValueError(f'无法解析日期字符串: {v}')
            except Exception as e:
                raise ValueError(f'日期格式错误，请使用 YYYYMMDD 或 YYYY-MM-DD') from e
        return v

    @classmethod
    @field_validator('expire_time', mode='before')
    def parse_expire_date(cls, v):
        if isinstance(v, str):
            try:
                # 尝试多种常见日期格式解析
                for fmt in ('%Y%m%d', '%Y-%m-%d', '%Y/%m/%d'):
                    try:
                        return datetime.strptime(v, fmt)
                    except ValueError:
                        continue
                raise ValueError(f'无法解析日期字符串: {v}')
            except Exception as e:
                raise ValueError(f'日期格式错误，请使用 YYYYMMDD 或 YYYY-MM-DD') from e
        return v

    # ----------------------
    # 联合校验（条件校验）
    # ----------------------
    # 认为是类级别变量
    REQUIRED_REPORT_KEYS: ClassVar[dict[int, str]] = {
        2: 'business',
        3: 'finance',
        4: 'other'
    }

    @model_validator(mode='after')
    def check_conditions(self):
        benefit_types = self.benefit_type or []
        expire_date = self.membership_expire_date
        report_counts = self.report_counts or {}

        # 检查会员权益
        if 1 in benefit_types and not expire_date:
            raise ValueError('当权益类型包含会员时，必须填写会员截止时间')

        # 检查报告类权益
        for bt in [2, 3, 4]:
            if bt in benefit_types:
                key = self.REQUIRED_REPORT_KEYS[bt]
                if report_counts.get(key, 0) <= 0:
                    raise ValueError(f'当权益类型包含 {bt} 时，{key} 必须大于0')

        return self


class DeleteActivitiesModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel)

    activity_ids: str = Field(description='需要删除的活动id')
