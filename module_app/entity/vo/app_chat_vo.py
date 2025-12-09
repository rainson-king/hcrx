from datetime import datetime
from typing import Optional, Union, Literal

from pydantic import BaseModel, Field, ConfigDict
from pydantic.alias_generators import to_camel

from module_admin.annotation.pydantic_annotation import as_query
from module_admin.entity.do.user_do import SysUser
from module_admin.entity.vo.common_vo import BasePageModel
from module_app.entity.do.app_agent_do import AppAgent
from module_app.entity.do.app_company_do import AppCompany
from module_app.entity.do.app_session_do import AppChatSession, AppChatMessage
from module_app.entity.do.app_user_do import AppUser


class AppSessionModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    id: Optional[Union[str, None]] = Field(default=None, description='会话ID')
    agent_id: Optional[Union[str, None]] = Field(default=None, description='agentID')
    user_id: Optional[str] = Field(default=None, description='用户ID')
    company_id: Optional[Union[str, None]] = Field(default=None, description='公司ID')
    create_time: Optional[datetime] = Field(default=None, description='创建时间')
    session_name: Optional[str] = Field(default=None, description='会话名称')
    info: Optional[Union[dict, None]] = Field(default=None, description='会话的扩展字段')
    type: Optional[Literal['NORMAL','BANK']] = Field(default='NORMAL', description='会话类型:NORMAL:人机/客服 [默认],BANK:银行')

class AppSessionWithExpertModel(AppSessionModel):
    to_user_id: Optional[str] = Field(default=None, description="客户的用户id")


class   AppMessageCreateModel(BaseModel):
    session_id: Optional[Union[str, None]] = Field(default=None, description='会话ID')
    message: Optional[dict] = Field(default=None, description='消息')
    message_type: Optional[str] = Field(default=None, description='消息类型:text,image,audio,video,file,report')
    sender: Optional[str] = Field(default=None, description='发送者:助手,人工,用户')


class AppMessageModel(AppMessageCreateModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    id: Optional[Union[str, None]] = Field(default=None, description='消息ID')
    create_time: Optional[datetime] = Field(default=None, description='创建时间')


class AppSessionUpdateModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)
    id: Optional[Union[str, None]] = Field(default=None, description='会话ID')
    company_id: Optional[Union[str, None]] = Field(default=None, description='公司ID')
    session_name: Optional[Union[str, None]] = Field(default=None, description='会话名称')
    info: Optional[Union[dict, None]] = Field(default=None, description='会话的扩展字段')


@as_query
class AppSessionQueryModel(BasePageModel):
    id: Optional[Union[str, None]] = Field(default=None, description='会话ID')
    key: Optional[str] = Field(default=None, description='关键字')
    agent_id: Optional[str] = Field(default=None, description='agentID')
    # 扩展字段admin端用的
    company_name: Optional[str] = Field(default=None, description='公司名称')
    phonenumber: Optional[str] = Field(default=None, description='用户手机号')
    user_id: Optional[str] = Field(default=None, description='用户ID')
    is_delete: Optional[int] = Field(default=0, description='是否删除')
    type: Optional[Literal['NORMAL','BANK']] = Field(default='NORMAL', description='会话类型:NORMAL:人机/客服 [默认],BANK:银行')
    cs_id: Optional[int] = Field(default=None, description='客服ID')

    create_time_ge: Optional[int] = Field(default=None, description='创建时间-开始')
    create_time_le: Optional[int] = Field(default=None, description='创建时间-结束')

@as_query
class AppSessionNewQueryModel(AppSessionQueryModel):
    type: Optional[Literal['NORMAL', 'BANK']] = Field(default=None,
                                                      description='会话类型:NORMAL:人机/客服 [默认],BANK:银行')




class AppSessionAdminModel(AppSessionModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    phonenumber: Optional[str] = Field(default=None, description='用户手机号')
    company_name: Optional[str] = Field(default=None, description='公司名称')
    user_name: Optional[str] = Field(default=None, description='用户名称')

    @classmethod
    def from_models(cls, chat_session: AppChatSession, app_user: AppUser, company: AppCompany):
        return AppSessionAdminModel.model_construct(
            phonenumber=app_user.phonenumber,
            company_name=company.company_name if company else None,
            user_name=app_user.user_name,
            **chat_session.__dict__
        )


class AppSessionAdminModels(AppSessionModel):
    phonenumber: Optional[str] = Field(default=None, description='用户手机号')
    company_name: Optional[str] = Field(default=None, description='公司名称')
    user_name: Optional[str] = Field(default=None, description='用户名称')
    relation_phone: Optional[str] = Field(default=None, description='客服手机号')
    relation_name: Optional[str] = Field(default=None, description='客服名称')

    @classmethod
    def from_new_models(cls, chat_session: AppChatSession, app_user: AppUser, company: AppCompany,
                        sys_user: SysUser):
        # 先调用父类方法初始化基础字段
        return AppSessionAdminModels.model_construct(
            phonenumber=app_user.phonenumber,
            company_name=company.company_name if company else None,
            user_name=app_user.user_name,
            relation_phone=sys_user.phonenumber if sys_user else None,
            relation_name=sys_user.nick_name if sys_user else None,
            **chat_session.__dict__
        )


class AppMessageAdminModel(AppMessageModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    user_id: Optional[str] = Field(default=None, description='用户id')
    user_name: Optional[str] = Field(default=None, description='用户名称')
    avatar: Optional[str] = Field(default=None, description='用户头像')
    phonenumber: Optional[str] = Field(default=None, description='用户手机号')

    @classmethod
    def from_models(cls, chat_message: AppChatMessage, app_user: AppUser, session: AppChatSession, agent: AppAgent):
        return cls.model_construct(
            user_name=app_user.user_name if chat_message.sender == 'user' else agent.agent_name,
            avatar=app_user.avatar if chat_message.sender == 'user' else agent.icon,
            phonenumber=app_user.phonenumber,
            **chat_message.__dict__
        )

    @classmethod
    def from_models_admin(cls, result):
        return [cls.from_models(*x) for x in result]

#PC-专家端历史消息
@as_query
class AppMessageQueryModel(BasePageModel):
    session_id: Optional[str] = Field(default=None, description='会话ID')
    user_id: Optional[str] = Field(default=None, description='用户ID')#增加user_id
    expert_id: Optional[str] = Field(default=None, description='专家ID')#增加expert_id
    # agent_id: Optional[str] = Field(default=None, description='agentID')
    # is_delete: Optional[int] = Field(default=0, description='是否删除')

class TtsModel(BaseModel):
    text: str = Field(default=None, description='文字')
    voice_type: str = Field(default="zh_male_yangguangqingnian_emo_v2_mars_bigtts", description='语音类型')
    encoding: str = Field(default="mp3", description='编码')



class AppGroupedMessageModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)
    agent_id: Optional[str] = Field(default=None, description='AGENT_ID')
    agent_name: Optional[str] = Field(default=None, description='AGENT_NAME')
    type: Optional[str] = Field(default=None, description='会话类型')
    message:Optional[dict] = Field(default=None, description='最后消息')
    message_type: Optional[str] = Field(default=None, description='消息类型')
    session_id: Optional[str] = Field(default=None, description='会话ID')
    session_name: Optional[str] = Field(default=None, description='会话名称')
    nick_name: Optional[str] = Field(default=None, description='昵称当会话是')
    avatar: Optional[str] = Field(default=None, description='头像')
    phonenumber: Optional[str] = Field(default=None, description='手机号')
    message_id: Optional[str] = Field(default=None, description='消息ID')
    user_id: Optional[int] = Field(default=None, description='客服ID')
    partner_name: Optional[str] = Field(default=None, description='服务商名称')
    message_create_time:Optional[datetime]=Field(default=None, description='消息创建时间')


# 监听未读消息入参
class ListenUnreadRequest(BaseModel):
    interval: Optional[int] = Field(default=10, description="间隔时间，单位秒")
