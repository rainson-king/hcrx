from datetime import datetime

from sqlalchemy import Column, DateTime, String, Text, Enum, JSON, Boolean, SmallInteger

from config.database import Base


class AppDocument(Base):
    """
    用户信息表
    """

    __tablename__ = 'app_document'

    id = Column(String(32), primary_key=True, comment='文档UUID')
    name = Column(String(64), nullable=False, comment='文档名称')
    user_id = Column(String(64), nullable=False, comment='用户ID')
    session_id = Column(String(64), nullable=False, comment='会话ID')

    auto_review = Column(Boolean, nullable=False, comment='文档审查', default=False)

    create_time = Column(DateTime, comment='创建时间', default=datetime.now())

    update_time = Column(DateTime, comment='更新时间', default=datetime.now())


class AppDocumentVersion(Base):
    """
    用户信息表
    """

    __tablename__ = 'app_document_version'

    id = Column(String(32), primary_key=True, comment='文档版本UUID')
    document_id = Column(String(32), nullable=False, comment='文档ID')
    document_version_name = Column(String(32), nullable=True, comment='文档版本名称')
    version = Column(String(32), nullable=False, comment='版本号')
    content = Column(Text, nullable=False, comment='文档内容')
    user_id = Column(String(64), nullable=False, comment='用户ID')
    session_id = Column(String(64), nullable=False, comment='会话ID')
    create_time = Column(DateTime, comment='创建时间', default=datetime.now())


class PromptTemplate(Base):
    """
    提示词模版表
    """

    __tablename__ = 'prompt_templates'

    id = Column(String(32), primary_key=True, comment='提示词模版ID')
    agent_id = Column(String(32), nullable=False, comment='AgentID')
    prompt_name = Column(String(255), nullable=True, unique=True, comment='模版名称')
    prompt_content = Column(Text, nullable=True, comment='模版描述')
    create_time = Column(DateTime, comment='创建时间', default=datetime.now())
    update_time = Column(DateTime, comment='更新时间', default=datetime.now())


class AppDocumentRisk(Base):
    """
    文档审核列表
    """
    __tablename__ = 'app_document_risk'
    id = Column(String(32), primary_key=True, comment='文档审核清单ID')
    type = Column(String(64), nullable=False, unique=True,
                  comment='文档类型,目前 software_contract, endorsement_contract, labor_contract')
    ch_type = Column(String(64), nullable=False, unique=True,
                     comment='文档类型,目前 劳动合同,独立承包商协议, 员工保密协议, 协议解除劳动合同, 离婚调解协议 特许经营协议 私人借贷合同,  明星代言合同 , 广告投放合同,  '
                             '股权质押/转让协议, 融资租赁购买合同, 股东协议, 名义持股协议, 有限合伙协议, 实物交付工作合同,  软件开发合同, 知识产权创作合同, 培训服务与违约金协议, '
                             '广告代言合同, 软件技术开发合同 ')
    review_content = Column(JSON, nullable=False, comment='审核清单内容')
    create_time = Column(DateTime, comment='创建时间', default=datetime.now())
    update_time = Column(DateTime, comment='更新时间', default=datetime.now())


class AppDocumentReview(Base):
    """
    文档审核列表
    """
    __tablename__ = 'app_document_review'
    id = Column(String(32), primary_key=True, comment='文档审核ID')
    type = Column(String(64), nullable=True,
                  comment='文档类型,目前 software_contract, endorsement_contract, labor_contract')
    name = Column(String(255), nullable=True, comment='文档名称')
    risks = Column(JSON, nullable=True, comment='审核清单内容')
    user_risks = Column(JSON, nullable=True, comment='用户输入风险清单内容')
    file_id = Column(String(32), nullable=True, comment='文档ID,关联app_file')
    document_version_id = Column(String(32), nullable=True, comment='生成文档ID,关联app_document')
    stage = Column(String(32), nullable=False, comment='overview:合同概览,checklist:审查清单,result:审核结果')
    review_degree = Column(String(32), nullable=True, comment='审查程度,"强势", "弱势", "均势"')
    review_stance = Column(String(32), nullable=True, comment='审查立场,"甲方", "乙方", "中立"')
    review_id_list = Column(JSON, nullable=True, comment='审查清单内容列表')
    user_id = Column(String(32), nullable=False, comment='审查用户ID')
    session_id = Column(String(32), nullable=True, comment='会话ID')
    content = Column(Text, nullable=False, comment='文档内容')
    create_time = Column(DateTime, comment='创建时间', default=datetime.now())
    update_time = Column(DateTime, comment='更新时间', default=datetime.now())


class AppUserDocumentVerificationRules(Base):
    """
    用户审核规则表
    """
    __tablename__ = 'user_document_verification_rules'
    id = Column(String(32), primary_key=True, comment='用户风险规则 ID')
    user_id = Column(String(32), nullable=False, comment='用户ID')
    rule_name = Column(String(64), nullable=True, unique=True,
                       comment='规则类型名称')
    select_type = Column(String(64), nullable=True,
                       comment='选择的规则库类型名称')
    rule_type = Column(String(64), nullable=True,
                         comment='规则来源: system-系统规则/user-用户自建')
    review_content = Column(JSON, nullable=True, comment='自建审核清单内容/系统的审核清单内容')
    create_time = Column(DateTime, comment='创建时间', default=datetime.now())
    update_time = Column(DateTime, comment='更新时间', default=datetime.now())


class AppUserDocumentReviewList(Base):
    """
    用户审核清单
    """
    __tablename__ = 'app_user_document_review_list'
    id = Column(String(32), primary_key=True, comment='用户风险规则 ID')
    kind = Column(String(64), nullable=True, comment='用户风险清单类型')
    name = Column(String(64), nullable=False, unique=True, comment='审查清单名称')
    user_id = Column(String(32), nullable=False, comment='用户ID')
    type_list = Column(JSON, nullable=True, comment='选择的规则库类型名称列表')
    create_time = Column(DateTime, comment='创建时间', default=datetime.now())
    update_time = Column(DateTime, comment='更新时间', default=datetime.now())


class AppFyopenDocumentReviewRules(Base):
    """
    研法审核
    """
    __tablename__ = 'app_fyopen_document_review_rules'

    id = Column(String(32), primary_key=True, comment='审核ID')
    user_id = Column(String(32), nullable=False, comment='用户ID')
    document_id = Column(String(32), nullable=False, comment='文档ID')
    fy_task_id = Column(String(128), nullable=True, comment='法研任务ID')
    fy_risks = Column(JSON, nullable=True, comment='法研审核清单内容')
    status = Column(SmallInteger, nullable=False, comment='状态: 0-审核中, 1-审核通过')
    progress = Column(String(32), nullable=True, comment='审核进度')
    create_time = Column(DateTime, comment='创建时间', default=datetime.now())
    update_time = Column(DateTime, comment='更新时间', default=datetime.now())


class AppDocumentCompare(Base):
    __tablename__ = 'app_document_compare'
    id = Column(String(32), primary_key=True, comment='对比ID')
    user_id = Column(String(32), nullable=False, comment='用户ID')
    left_file_id =Column(String(32), nullable=False, comment='左文件ID')
    right_file_id = Column(String(32), nullable=False, comment='右文件ID')
    status = Column(SmallInteger, nullable=False, comment='状态: 0:未开始, 1:比对中,2:对比完成,-1:失败')
    left_content = Column(Text, nullable=True, comment='左文件内容')
    right_content = Column(Text, nullable=True, comment='右文件内容')
    compare_result = Column(JSON, nullable=True, comment='对比结果')
    ai_compare_result=Column(JSON, nullable=True, comment='AI对比结果')
    create_time = Column(DateTime, comment='创建时间', default=datetime.now())
    update_time = Column(DateTime, comment='更新时间', default=datetime.now())