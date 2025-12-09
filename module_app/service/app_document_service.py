import asyncio
import json
import random
from datetime import datetime
from typing import List, Optional, Any

from langchain_core.messages import SystemMessage, HumanMessage
from sqlalchemy import select, text, and_, func, or_, exists, case, update, delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import attributes, aliased
from thefuzz import fuzz


from config.database import AsyncSessionLocal
from config.env import AppIdConfig
from config.env import FyopenConfig
from module_admin.service.common_service import CommonService
from module_agent.graph.nodes import get_prompt
from module_agent.llms.llm import get_llm_by_config
from module_agent.prose.graph.prose_contract_check_node import ContractReviewResult
from module_agent.server.chat_request import ReviewUpdateModel, ReviewStartModel, ReviewGenerateModel, \
    AppDocumentReviewModel, ReviewQueryModel, DocumentRiskListMacthModel
from module_agent.server.fyopen_utils import FyOpenApplyUtil
from module_agent.service.law_service import llm_compare
from module_agent.service.llm_service import llm_risk
from module_agent.utils.diff_utils import diff_context
from module_agent.utils.documeny_map_util import CONTRACT_TYPE_MAPPING, DEFAULT_CONTRACT_NAME
from module_agent.utils.file_utils import check_ext, parse_md
from module_app.dao.app_chat_dao import AppChatDao
from module_app.entity.do.app_document_do import AppDocument, AppDocumentVersion, PromptTemplate, \
    AppDocumentRisk, AppDocumentReview, AppUserDocumentReviewList, AppUserDocumentVerificationRules, \
    AppFyopenDocumentReviewRules, AppDocumentCompare
from module_app.entity.do.app_file_do import AppFile
from module_app.entity.vo.app_chat_vo import AppSessionModel
from module_app.entity.vo.app_company_vo import AppDocumentCompareModel, AppDocumentCompareQueryModel
from module_app.entity.vo.app_law_vo import AppDocumentModel, AppDocumentVersionModel, AppDocumentUpdateModel, \
    AppDocumentQueryModel, AppDocumentRiskQueryModel, AppDocumentRiskModel, \
    AddAppDocumentRiskModel, AddAppUserDocumentReviewListModel, AppUserDocumentReviewListModel, \
    UpdateUserAppDocumentReviewListModel, DeleteUserAppDocumentReviewListModel, \
    AddUserAppDocumentVerificationRulesModel, AppUserDocumentVerificationRulesModel, \
    UpdateUserAppDocumentVerificationRulesModel, DeleteUserAppDocumentVerificationRulesModel, \
    AppUserDocumentReviewQueryModel, \
    AppDocumentSysUserVerificationRulesQueryByTypeModel, AppUserDocumentVerificationRulesBaseModel
from module_app.entity.vo.app_law_vo import AppHistoryDocumentVersionQueryModel, PromptTemplateModel, \
    AddPromptTemplateModel, \
    DeletePromptTemplateModel, UpdatePromptTemplateModel, PromptTemplateQueryModel
from module_app.entity.vo.app_law_vo import LawChatModel
from module_app.service.app_chat_service import AppChatService
from module_app.service.app_file_service import AppFileService
from utils.common_util import get_uuid, redis_cache
from utils.common_util import parse_lines, AssertUtil
from utils.log_util import logger
from utils.page_util import PageUtil, PageRespModel


class AppDocumentDao:

    @classmethod
    async def get_user_contract_name(cls, db: AsyncSession, user_id: str) -> List[str]:
        result = []

        # 先查询用户自定义规则（保证排在前面）
        user_rules = await db.execute(
            select(AppUserDocumentVerificationRules.rule_name)
            .where(
                AppUserDocumentVerificationRules.user_id == user_id,
                AppUserDocumentVerificationRules.rule_name.isnot(None)
            )
            .order_by(AppUserDocumentVerificationRules.update_time.desc())
        )
        for rule in user_rules:
            result.append(rule.rule_name)

        # 再查询系统风险规则（排在后面）
        system_risks = await db.execute(
            select(AppDocumentRisk.type)
            .order_by(AppDocumentRisk.update_time.desc())
        )
        for risk in system_risks:
            result.append(risk.type)

        return result

    @classmethod
    async def create(cls, query_db: AsyncSession, user_id: str, session_id: str, name: str, auto_review: bool = False) \
            -> AppDocument:
        """创建文档"""
        document = AppDocument(
            id=get_uuid(),
            name=name,
            user_id=user_id,
            session_id=session_id,
            auto_review=auto_review,
            create_time=datetime.now(),
            update_time=datetime.now()
        )
        query_db.add(document)
        await query_db.flush()
        return document

    @classmethod
    async def get_by_id(cls, query_db: AsyncSession, document_id: str) -> AppDocument:
        assert document_id, 'document_id is required'
        """根据ID获取文档"""
        result = await query_db.execute(
            select(AppDocument).where(AppDocument.id == document_id)
        )
        return result.scalars().first()

    @classmethod
    async def get_version_by_id(
            cls,
            query_db: AsyncSession,
            document_version_id: str
    ) -> AppDocumentVersion:
        """根据版本ID获取版本"""
        result = await query_db.execute(
            select(AppDocumentVersion).where(AppDocumentVersion.id == document_version_id)
        )
        return result.scalars().first()

    @classmethod
    async def create_version(
            cls,
            query_db: AsyncSession,
            content: Any,
            user_id: str,
            session_id: str,
            document_id: str
    ) -> AppDocumentVersion:
        """创建文档版本"""
        MAX_VERSIONS = 10  # 最大版本数限制
        # 获取现有版本(按创建时间排序)
        existing_versions = await query_db.execute(
            select(AppDocumentVersion)
            .where(AppDocumentVersion.document_id == document_id)
            .order_by(AppDocumentVersion.create_time.asc())  # 按创建时间升序排列
        )
        existing_versions = existing_versions.scalars().all()
        version_number = datetime.now().strftime("%Y%m%d%H%M%S")
        if len(existing_versions) < MAX_VERSIONS:
            version = AppDocumentVersion(
                id=get_uuid(),
                document_id=document_id,
                document_version_name=version_number,
                version=version_number,
                content=content,
                user_id=user_id,
                session_id=session_id,
                create_time=datetime.now()
            )
            query_db.add(version)
        else:
            oldest = existing_versions[0]
            oldest.document_version_name = version_number
            oldest.version = version_number
            oldest.content = content
            oldest.user_id = user_id
            oldest.create_time = datetime.now()

            # 标记修改字段
            for field in ["document_version_name", "version", "content", "user_id", "create_time"]:
                attributes.flag_modified(oldest, field)

            version = oldest

        await query_db.flush()
        return version

    @classmethod
    async def update_document_time(
            cls,
            query_db: AsyncSession,
            document_id: str,
            document_review: bool = False
    ) -> None:
        """更新文档时间"""
        document = await cls.get_by_id(query_db, document_id)
        if document:
            document.update_time = datetime.now()
            if document_review is not None:
                document.auto_review = document_review

    @classmethod
    async def get_latest_version(cls, query_db: AsyncSession, document_id: str):
        """获取文档最新版本"""
        result = await query_db.execute(
            select(AppDocumentVersion).where(AppDocumentVersion.document_id == document_id).order_by(
                AppDocumentVersion.create_time.desc()
            ).limit(1)
        )
        return result.scalars().first()

    @classmethod
    async def update_document_name(cls, query_db: AsyncSession, user_id: str, model: AppDocumentUpdateModel):
        """更新文档版本名称"""

        if model.document_version_id:
            # 获取版本信息
            version = await AppDocumentDao.get_version_by_id(query_db, model.document_version_id)
            if not version:
                raise ValueError(f"未找到版本ID: {model.document_version_id}")

            version.document_version_name = model.name
            version.create_time = datetime.now()

        elif model.document_id:
            document = await AppDocumentDao.get_by_document_id_user_id(
                query_db,
                user_id,
                model.document_id
            )

            if document:
                document.name = model.name
                document.update_time = datetime.now()
        else:
            raise ValueError("请提供文档ID或版本ID")

    @classmethod
    async def query(cls, db: AsyncSession, model: AppDocumentQueryModel, user_id: str, is_page: bool = True) \
            -> List[AppDocumentModel]:
        # 子查询：获取每个文档的最新版本ID（基于create_time或version）
        latest_version_subq = (
            select(
                AppDocumentVersion.document_id,
                func.max(AppDocumentVersion.create_time).label("latest_time")
            )
            .group_by(AppDocumentVersion.document_id)
            .subquery()
        )

        # 主查询：关联文档和其最新版本
        query = (
            select(
                AppDocument.id,
                AppDocument.name,
                AppDocument.user_id,
                AppDocumentVersion.id.label('document_version_id'),
                AppDocumentVersion.document_version_name,
                AppDocument.session_id,
                AppDocumentVersion.content,
                AppDocumentVersion.version,
                AppDocument.auto_review,
                AppDocument.create_time,
                AppDocument.update_time
            )
            # 先关联子查询确定最新版本
            .join(
                latest_version_subq,
                AppDocument.id == latest_version_subq.c.document_id
            )
            # 再关联版本表，确保只关联到最新版本
            .join(
                AppDocumentVersion,
                and_(
                    AppDocumentVersion.document_id == AppDocument.id,
                    AppDocumentVersion.create_time == latest_version_subq.c.latest_time
                )
            )
            .where(
                AppDocument.name.like(f"%{model.name}%") if model.name else True,
                AppDocument.user_id == user_id,
                AppDocument.id == model.id if model.id else True,
                AppDocument.session_id == model.session_id if model.session_id else True
            )
            .order_by(AppDocument.create_time.desc())
        )

        return await PageUtil.paginate(db, query, model.page_num, model.page_size, is_page)

    @classmethod
    async def get_by_document_id_user_id(cls, query_db: AsyncSession, user_id: str, document_id: str) -> AppDocument:
        """根据文档ID和用户ID获取文档"""
        assert document_id, 'document_id is required'
        result = await query_db.execute(
            select(AppDocument)
            .where(AppDocument.id == document_id,
                   AppDocument.user_id == user_id)
        )
        return result.scalars().first()

    @classmethod
    async def history_document_version_list(cls, db: AsyncSession, model: AppHistoryDocumentVersionQueryModel,
                                            user_id: str, is_page: bool = True):
        """获取文档历史版本列表"""
        assert model.document_id, 'document_id is required'

        query = (select(AppDocumentVersion.id,
                        AppDocument.name.label("document_name"),
                        AppDocumentVersion.document_version_name,
                        AppDocumentVersion.document_id,
                        AppDocumentVersion.content,
                        AppDocumentVersion.version,
                        AppDocumentVersion.user_id,
                        AppDocumentVersion.session_id,
                        AppDocumentVersion.create_time
                        )
                 .join(AppDocument, AppDocumentVersion.document_id == AppDocument.id)
                 .where(AppDocumentVersion.document_id == model.document_id,
                        AppDocumentVersion.user_id == user_id)
                 .order_by(AppDocumentVersion.create_time.desc())
                 )
        return await PageUtil.paginate(db, query, model.page_num, model.page_size, is_page)

    @classmethod
    async def get_document_model_by_version_id(cls, query_db: AsyncSession, document_version_id: str, user_id: str) \
            -> AppDocumentModel | None:
        result = await query_db.execute(
            select(AppDocument, AppDocumentVersion)
            .join(AppDocumentVersion, AppDocument.id == AppDocumentVersion.document_id)
            .where(AppDocumentVersion.id == document_version_id,
                   AppDocument.user_id == user_id)
            .order_by(AppDocumentVersion.create_time.desc())
        )
        row = result.first()
        if not row:
            return None

        document, version = row
        return AppDocumentModel.model_construct(
            id=document.id,
            name=document.name,
            user_id=document.user_id,
            document_version_id=version.id,
            document_version_name=version.document_version_name,
            session_id=document.session_id,
            content=version.content,
            version=version.version,
            auto_review=document.auto_review,
            create_time=document.create_time,
            update_time=document.update_time
        )

    @classmethod
    async def create_version_by_model(
            cls,
            db: AsyncSession,
            content: str,
            user_id: str,
            model: AppDocumentUpdateModel
    ):
        MAX_VERSIONS = 10  # 最大版本数限制

        if model.document_version_id:
            version = await AppDocumentDao.get_version_by_id(db, model.document_version_id)
            if not version:
                raise ValueError(f"未找到版本ID: {model.document_version_id}")
            document = await AppDocumentDao.get_by_document_id_user_id(
                db,
                user_id,
                version.document_id
            )
        elif model.document_id:
            document = await AppDocumentDao.get_by_document_id_user_id(
                db,
                user_id,
                model.document_id
            )
        else:
            raise ValueError("请提供文档ID或版本ID")

        if not document:
            raise ValueError("文档不存在")

        # 查询该文档现有的所有版本
        existing_versions = await db.execute(
            select(AppDocumentVersion)
            .where(AppDocumentVersion.document_id == document.id)
            .order_by(AppDocumentVersion.create_time.asc())  # 按创建时间升序排列
        )
        existing_versions = existing_versions.scalars().all()

        version_number = datetime.now().strftime("%Y%m%d%H%M%S")

        if len(existing_versions) < MAX_VERSIONS:
            # 版本数未达上限，创建新版本
            version = AppDocumentVersion(
                id=get_uuid(),
                document_id=document.id,
                document_version_name=version_number,
                version=version_number,
                content=content,
                user_id=user_id,
                session_id=document.session_id,
                create_time=datetime.now()
            )
            db.add(version)
        else:
            # 版本数已达上限，替换最早版本
            oldest_version = existing_versions[0]  # 最早创建的版本

            # 保留原ID，更新其他字段
            oldest_version.document_version_name = version_number
            oldest_version.version = version_number
            oldest_version.content = content
            oldest_version.user_id = user_id
            oldest_version.session_id = document.session_id
            oldest_version.create_time = datetime.now()  # 更新创建时间为当前时间

            # 标记字段已修改
            for attr in ["document_version_name", "version", "content", "user_id", "session_id", "create_time"]:
                attributes.flag_modified(oldest_version, attr)

        await db.flush()

    @classmethod
    async def get_latest_version_by_document_id(cls, db: AsyncSession, document_id: str) -> AppDocumentVersion | None:
        result = await db.execute(
            select(AppDocumentVersion)
            .where(AppDocumentVersion.document_id == document_id)
            .order_by(AppDocumentVersion.create_time.desc())
            .limit(1)
        )
        return result.scalars().first()

    @classmethod
    async def get_prompt_list(cls, db: AsyncSession, page_num: int, page_size: int, is_page: bool = True) \
            -> List[PromptTemplateModel]:
        query = (
            select(PromptTemplate)
            .order_by(PromptTemplate.create_time.desc())
        )
        return await PageUtil.paginate(db, query, page_num, page_size, is_page)

    @classmethod
    async def add_prompt_model_info(
            cls,
            db: AsyncSession,
            model: AddPromptTemplateModel
    ) -> PromptTemplateModel:
        """
        添加新的提示词模板

        Args:
            db: 数据库会话
            model: 添加的模板数据

        Returns:
            新创建的提示词模板
        """
        # 创建数据库模型实例
        template = PromptTemplate(
            id=get_uuid(),
            agent_id=AppIdConfig.AGENT_FAWU_ID,
            prompt_name=model.prompt_name,
            prompt_content=model.prompt_content,
            create_time=datetime.now(),
            update_time=datetime.now()
        )

        # 添加到数据库
        db.add(template)
        # 转换为DTO模型返回
        return PromptTemplateModel.model_construct(
            id=template.id,
            agent_id=template.agent_id,
            prompt_name=template.prompt_name,
            prompt_content=template.prompt_content,
            create_time=template.create_time,
            update_time=template.update_time
        )

    @classmethod
    async def delete_prompt_model_by_id(
            cls,
            db: AsyncSession,
            model: DeletePromptTemplateModel
    ) -> bool:
        """
        删除提示词模板

        Args:
            db: 数据库会话
            model: 包含模板ID的删除模型

        Returns:
            是否删除成功
        """
        # 查找模板
        result = await db.execute(
            select(PromptTemplate).where(PromptTemplate.id == model.prompt_id)
        )
        template = result.scalars().first()

        if not template:
            return False

        # 删除模板
        await db.delete(template)
        return True

    @classmethod
    async def update_prompt_model_by_id(
            cls,
            db: AsyncSession,
            model: UpdatePromptTemplateModel
    ) -> Optional[PromptTemplateModel]:
        """
        更新提示词模板

        Args:
            db: 数据库会话
            model: 更新模型，包含模板ID和更新内容

        Returns:
            更新后的模板信息，如果模板不存在则返回None
        """
        # 查找模板
        result = await db.execute(
            select(PromptTemplate).where(PromptTemplate.id == model.prompt_id)
        )
        template = result.scalars().first()

        AssertUtil.true_service(template, "模板不存在")

        # 更新模板字段
        if model.prompt_name is not None:
            template.prompt_name = model.prompt_name
        if model.prompt_content is not None:
            template.prompt_content = model.prompt_content

        template.update_time = datetime.now()

        # 转换为DTO模型返回
        return PromptTemplateModel.model_construct(
            id=template.id,
            agent_id=template.agent_id,
            prompt_name=template.prompt_name,
            prompt_content=template.prompt_content,
            create_time=template.create_time,
            update_time=template.update_time
        )

    @classmethod
    async def get_prompt_by_name(cls, db: AsyncSession, prompt_name: str) -> PromptTemplateModel | None:
        """
         根据模版名称查询模版
        """
        result = await db.execute(
            select(PromptTemplate)
            .where(PromptTemplate.prompt_name == prompt_name)
        )

        template = result.scalars().first()
        if not template:
            return None

        return PromptTemplateModel.model_construct(
            id=template.id,
            agent_id=template.agent_id,
            prompt_name=template.prompt_name,
            prompt_content=template.prompt_content,
            create_time=template.create_time,
            update_time=template.update_time
        )

    @classmethod
    async def query_prompt(cls, db: AsyncSession, model: PromptTemplateQueryModel, is_page: bool = True):
        query = (
            select(PromptTemplate)
            .where(PromptTemplate.prompt_name.like(f"%{model.prompt_name}%") if model.prompt_name else True,
                   PromptTemplate.id == model.id if model.id else True,
                   PromptTemplate.agent_id == model.agent_id if model.agent_id else True)
            .order_by(PromptTemplate.create_time.desc())
        )
        return await PageUtil.paginate(db, query, model.page_num, model.page_size, is_page)

    @classmethod
    async def query_risk_list(cls, db: AsyncSession, model: AppDocumentRiskQueryModel) \
            -> List[AppDocumentRiskModel] | None:
        query = (
            select(AppDocumentRisk)
            .where(AppDocumentRisk.type == model.document_type if model.document_type else True,
                   AppDocumentRisk.ch_type == model.document_ch_type if model.document_ch_type else True,
                   AppDocumentRisk.id == model.review_id if model.review_id else True)
            .order_by(AppDocumentRisk.create_time.desc())
        )

        return await PageUtil.paginate(db, query, model.page_num, model.page_size, True)

    @classmethod
    async def add_document_risk(cls, db: AsyncSession, model: AddAppDocumentRiskModel) \
            -> AppDocumentRiskModel:
        documentReview = AppDocumentRisk(
            id=get_uuid(),
            type=model.document_type,
            ch_type=model.document_ch_type,
            review_content=model.review_content,
            create_time=datetime.now(),
            update_time=datetime.now()
        )

        db.add(documentReview)
        return AppDocumentRiskModel.model_construct(
            id=documentReview.id,
            type=documentReview.type,
            ch_type=documentReview.ch_type,
            review_content=documentReview.review_content,
            create_time=documentReview.create_time,
            update_time=documentReview.update_time
        )

    @classmethod
    async def get_by_risk_id(cls, db: AsyncSession, risk_id: str) -> AppDocumentRiskModel | None:
        """
        通过ID获取审查清单
        """
        result = await db.execute(
            select(AppDocumentRisk)
            .where(AppDocumentRisk.id == risk_id)
        )
        return result.scalars().first()

    @classmethod
    async def get_risk_model_by_type(
            cls, db: AsyncSession, type: str
    ) -> AppDocumentRiskModel | None:
        """
        通过文档类型查询审查清单
        """

        result = await db.execute(
            select(AppDocumentRisk)
            .where(AppDocumentRisk.type == type)
        )
        review_info = result.scalars().first()
        if review_info is None:
            return None
        return AppDocumentRiskModel.model_construct(
            id=review_info.id,
            type=review_info.type,
            ch_type=review_info.ch_type,
            review_content=review_info.review_content,
            create_time=review_info.create_time,
            update_time=review_info.update_time
        )

    @classmethod
    async def get_sys_user_risk_model_by_type(
            cls,
            db: AsyncSession,
            type: str
    ) -> dict:
        """
        通过文档类型查询系统和用户审查清单
        返回结构:
        {
            'review_content': 系统风险内容(可能为{}),
            'user_review_content': 用户自定义内容(可能为{})
        }
        """
        # 1. 查询系统风险
        sys_risk = (await db.execute(
            select(
                AppDocumentRisk.review_content,
                AppDocumentRisk.ch_type
            ).where(
                AppDocumentRisk.type == type
            ).limit(1)
        )).first()

        def validate_content(content):
            """验证内容是否为有效JSON或字典"""
            if isinstance(content, dict):
                return content
            try:
                return json.loads(content) if isinstance(content, str) else {}
            except json.JSONDecodeError:
                return {}

        rule_key = sys_risk.ch_type if sys_risk else type

        # 3. 查询用户自定义规则 (两种关联方式)
        user_rule = (await db.execute(
            select(
                AppUserDocumentVerificationRules.review_content
            ).where(
                or_(
                    # 方式1：规则名称匹配
                    AppUserDocumentVerificationRules.rule_name == rule_key,
                    # 方式2：选择类型匹配
                    AppUserDocumentVerificationRules.select_type == rule_key
                )
            ).order_by(
                AppUserDocumentVerificationRules.update_time.desc()
            ).limit(1)
        )).scalar()

        return {
            'review_content': validate_content(sys_risk.review_content) if sys_risk else {},
            'user_review_content': validate_content(user_rule) if user_rule else {}
        }

    @classmethod
    async def get_risk_by_id(cls, db, risk_id: str) -> AppDocumentRisk | None:
        """
        通过ID获取审查结果记录
        """
        result = await db.execute(
            select(AppDocumentRisk)
            .where(AppDocumentRisk.id == risk_id)
            .order_by(AppDocumentRisk.create_time.desc())
        )
        return result.scalars().first()

    @classmethod
    async def create_review(cls, db: AsyncSession, **kwargs):
        if 'id' not in kwargs or not kwargs['id']:
            kwargs['id'] = get_uuid()
        if 'create_time' not in kwargs:
            kwargs['create_time'] = datetime.now()
        if 'update_time' not in kwargs:
            kwargs['update_time'] = datetime.now()

        review = AppDocumentReview(**kwargs)
        db.add(review)
        await db.flush()
        return review

    @classmethod
    async def get_review_by_id(cls, db: AsyncSession, review_id) -> AppDocumentReview | None:
        result = await db.execute(
            select(AppDocumentReview)
            .where(AppDocumentReview.id == review_id)
            .order_by(AppDocumentReview.create_time.desc())
        )
        return result.scalars().first()

    @classmethod
    async def get_document_view_by_sid_uid(cls, query_db: AsyncSession, user_id: str, session_id: str) -> Optional[
        bool]:

        from module_app.entity.do.app_session_do import AppChatMessage
        """
        获取指定用户会话中的document_reviews字段值
        :param query_db: 数据库会话
        :param user_id: 用户ID
        :param session_id: 会话ID
        :return: 返回document_reviews的JSON值，如果不存在则返回None
        """

        result = await query_db.execute(
            select(AppChatMessage)
            .where(
                AppChatMessage.user_id == user_id,
                AppChatMessage.session_id == session_id,
                AppChatMessage.sender == 'user',
                text("message->>'type' = 'COMMAND'"),
                text("(message::jsonb->'payload'->'interrupt_feedback') ? 'document_reviews'")
            )
            .order_by(AppChatMessage.create_time.desc())
        )

        message = result.scalars().first()

        if not message:
            return None

        try:
            # 安全获取各层嵌套值
            payload = message.message.get('payload', {}) or {}
            interrupt_feedback = payload.get('interrupt_feedback')
            if not isinstance(interrupt_feedback, dict):  # 类型检查
                return None

            document_reviews = interrupt_feedback.get('document_reviews')

            if document_reviews is not None and document_reviews:
                return document_reviews

            else:
                return None
        except Exception as e:
            logger.error(f"解析message中的document_reviews失败: {e}")
            return None

    @classmethod
    async def query_review(cls, db, model: ReviewQueryModel, user_id: str = None, is_page: bool = True):
        query = select(
            AppDocumentReview
        ).where(
            AppDocumentReview.user_id == user_id if user_id else True,
            AppDocumentReview.session_id == model.session_id if model.session_id else True
        ).order_by(
            AppDocumentReview.update_time.desc()
        )
        return await PageUtil.paginate(db, query, model.page_num, model.page_size, is_page,
                                       lambda x: [AppDocumentReviewModel.model_construct(**t.__dict__) for t in x])

    @classmethod
    async def add_user_document_review_list(cls, db: AsyncSession, model: AddAppUserDocumentReviewListModel,
                                            user_id: str) \
            -> AppUserDocumentReviewListModel | None:
        """
         添加用户审核清单
        """
        existing = await db.execute(
            select(AppUserDocumentReviewList)
            .where(
                AppUserDocumentReviewList.user_id == user_id,
                AppUserDocumentReviewList.name == model.name
            )
        )
        if existing.scalars().first():
            AssertUtil.true_service(False, f"清单名称 '{model.name}' 已存在")

        documentReviewList = AppUserDocumentReviewList(
            id=get_uuid(),
            kind=model.kind,
            name=model.name,
            user_id=user_id,
            type_list=model.type_list,
            create_time=datetime.now(),
            update_time=datetime.now()
        )

        db.add(documentReviewList)
        return AppUserDocumentReviewListModel.model_construct(
            id=documentReviewList.id,
            kind=documentReviewList.kind,
            name=documentReviewList.name,
            user_id=documentReviewList.user_id,
            type_list=documentReviewList.type_list,
            create_time=documentReviewList.create_time,
            update_time=documentReviewList.update_time
        )

    @classmethod
    async def get_user_review_by_id(cls, db: AsyncSession, review_id: str, user_id: str) \
            -> AppUserDocumentReviewListModel | None:
        """
        通过ID获取用户文档审查清单
        """
        result = await db.execute(
            select(AppUserDocumentReviewList)
            .where(AppUserDocumentReviewList.id == review_id,
                   AppUserDocumentReviewList.user_id == user_id
                   )
            .order_by(AppUserDocumentReviewList.create_time.desc())
        )
        return result.scalars().first()

    @classmethod
    async def update_user_document_review_list(cls, db: AsyncSession, model: UpdateUserAppDocumentReviewListModel,
                                               user_id: str):
        """
        更新用户文档审查清单
        """
        documentReviewList = await cls.get_user_review_by_id(db, model.review_id, user_id)
        if documentReviewList:
            if model.kind is not None:
                documentReviewList.kind = model.kind
            if model.name is not None:
                documentReviewList.name = model.name
            if model.type_list is not None:
                documentReviewList.type_list = model.type_list

            documentReviewList.update_time = datetime.now()

        return AppUserDocumentReviewListModel.model_construct(
            id=documentReviewList.id,
            kind=documentReviewList.kind,
            name=documentReviewList.name,
            user_id=documentReviewList.user_id,
            type_list=documentReviewList.type_list,
            create_time=documentReviewList.create_time,
            update_time=documentReviewList.update_time
        )

    @classmethod
    async def delete_user_document_review_list(cls, db: AsyncSession, model: DeleteUserAppDocumentReviewListModel,
                                               user_id: str) \
            -> bool:
        """
        删除用户文档审查清单
        """
        to_delete = await db.execute(
            select(AppUserDocumentReviewList)
            .where(
                AppUserDocumentReviewList.id.in_(model.review_ids),
                AppUserDocumentReviewList.user_id == user_id
            )
        )
        records = to_delete.scalars().all()

        if not records:
            return False

        # 批量删除
        for record in records:
            await db.delete(record)

        return True

    @classmethod
    async def query_user_review_list(
            cls,
            db: AsyncSession,
            model: AppUserDocumentReviewQueryModel,
            user_id: str,
            is_page: bool = True
    ):
        """
        查询用户审查清单列表，并计算每个清单的风险总数

        参数:
            db: 数据库会话
            model: 查询条件模型
            user_id: 用户ID
            is_page: 是否分页

        返回:
            包含风险总数的审查清单列表
        """
        # 1. 构建基础查询
        query = select(AppUserDocumentReviewList).where(
            AppUserDocumentReviewList.user_id == user_id,
            AppUserDocumentReviewList.kind == model.kind if model.kind else True,
            AppUserDocumentReviewList.name.like(f"%{model.name}%") if model.name else True
        ).order_by(AppUserDocumentReviewList.create_time.desc())

        # 2. 获取分页结果
        page_result = await PageUtil.paginate(db, query, model.page_num, model.page_size, is_page)
        data_list = page_result.rows if hasattr(page_result, 'rows') else page_result

        # 3. 收集所有风险类型
        risk_types = set()
        for review_list in data_list:
            if 'typeList' in review_list and isinstance(review_list['typeList'], list):
                risk_types.update(review_list['typeList'])

        # 4. 批量预加载风险数据
        risk_content_map = {}
        if risk_types:
            # 系统风险
            sys_risks = await db.execute(
                select(AppDocumentRisk.ch_type, AppDocumentRisk.review_content)
                .where(AppDocumentRisk.ch_type.in_(risk_types))
            )
            for risk in sys_risks:
                try:
                    content = json.loads(risk.review_content) if isinstance(risk.review_content,
                                                                            str) else risk.review_content
                    if isinstance(content, dict):  # 确保content是字典
                        risk_content_map[risk.ch_type] = content.get('risks', [])
                except (json.JSONDecodeError, AttributeError) as e:
                    logger.warning(f"系统风险内容解析失败（类型={risk.ch_type}）：{e}")
                    risk_content_map[risk.ch_type] = []

            # 用户风险规则
            user_rules = await db.execute(
                select(AppUserDocumentVerificationRules)
                .where(
                    AppUserDocumentVerificationRules.user_id == user_id,
                    or_(AppUserDocumentVerificationRules.rule_name.in_(risk_types),
                        AppUserDocumentVerificationRules.select_type.in_(risk_types))
                )
            )
            for rule in user_rules.scalars():
                try:
                    # 处理可能为None的content
                    raw_content = rule.review_content
                    if not raw_content:
                        continue

                    content = json.loads(raw_content) if isinstance(raw_content, str) else raw_content
                    if not isinstance(content, dict):  # 确保是字典
                        continue

                    rule_key = rule.rule_name or rule.select_type
                    if rule_key in risk_types:
                        current_risks = content.get('risks', [])
                        if isinstance(current_risks, list):  # 确保risks是列表
                            risk_content_map[rule_key] = risk_content_map.get(rule_key, []) + current_risks
                except Exception as e:
                    logger.warning(f"用户规则内容解析失败（规则ID={rule.id}）：{e}")
                    continue

        # 5. 计算总数并构建结果
        result = []
        for review_list in data_list:
            try:
                total_risks = 0
                if review_list.get('typeList'):
                    for risk_type in review_list.get('typeList'):
                        total_risks += len(risk_content_map.get(risk_type, []))

                result.append(
                    AppUserDocumentReviewListModel.model_construct(
                        **{
                            'id': review_list.get('id'),
                            'kind': review_list.get('kind'),
                            'name': review_list.get('name'),
                            'user_id': review_list.get('userId'),
                            'type_list': review_list.get('typeList'),
                            'create_time': review_list.get('createTime'),
                            'update_time': review_list.get('updateTime'),
                            'total_risks': total_risks  # 纯总数
                        }
                    )
                )
            except Exception as e:
                logger.error(f"处理审查清单失败: {e}")
                result.append(
                    AppUserDocumentReviewListModel.model_construct(
                        **{
                            'id': review_list.get('id'),
                            'kind': review_list.get('kind'),
                            'name': review_list.get('name'),
                            'user_id': review_list.get('userId'),
                            'type_list': review_list.get('typeList'),
                            'create_time': review_list.get('createTime'),
                            'update_time': review_list.get('updateTime'),
                            'total_risks': 0
                        }
                    )
                )

        page_result.rows = result
        return page_result

    @classmethod
    async def add_user_verification_rules(
            cls,
            db: AsyncSession,
            model: AddUserAppDocumentVerificationRulesModel,
            user_id: str
    ) -> AppUserDocumentVerificationRulesBaseModel:
        """添加用户验证规则 (DAO层)

        修改后的逻辑:
        1. 如果提供了rule_name:
           - 检查是否已存在
           - 自动设置为user类型
           - 创建新规则
        2. 如果rule_name为空但rule_type存在:
           - 查找是否已有该rule_type的用户规则
           - 如果存在: 追加内容到现有规则 (不新增)
           - 如果不存在:
             - 检查rule_type是否匹配自建库的rule_name
             - 如果匹配: 更新自建库的select_type和内容
             - 如果不匹配: 创建新规则 (system类型)
        """
        # 获取用户现有规则名称列表
        name_list = await cls.get_user_document_rules_name_list(db, user_id)

        # 处理规则名称和类型
        if model.rule_name:
            # 用户自定义规则 - 必须唯一
            AssertUtil.true_service(
                model.rule_name not in name_list,
                f"规则名称 {model.rule_name} 已存在"
            )

            # 创建新规则
            rule_data = {
                "id": get_uuid(),
                "user_id": user_id,
                "rule_name": model.rule_name,
                "rule_type": "user",
                "create_time": datetime.now(),
                "update_time": datetime.now()
            }
        elif model.rule_type:
            # 检查是否已有该rule_type的规则
            existing_rule = await cls.get_user_document_new_rules_by_rule_type(db, user_id, model.rule_type)

            if existing_rule:
                # 已有该类型规则 - 更新现有规则
                if model.review_content is not None:
                    current_content = existing_rule.review_content or {}

                    if 'risks' in model.review_content:
                        # 处理新的风险项
                        processed_risks = []
                        for risk in model.review_content['risks']:
                            risk_with_id = risk.copy()
                            risk_with_id['id'] = get_uuid()
                            if 'risk_description' in risk_with_id and not isinstance(risk_with_id['risk_description'],
                                                                                     list):
                                risk_with_id['risk_description'] = [risk_with_id['risk_description']]
                            processed_risks.append(risk_with_id)

                        # 合并风险列表
                        current_risks = current_content.get('risks', [])
                        current_content['risks'] = current_risks + processed_risks
                    else:
                        # 如果没有risks字段，直接合并内容
                        current_content.update(model.review_content)

                    # 更新现有规则
                    existing_rule.review_content = current_content
                    existing_rule.update_time = datetime.now()
                    attributes.flag_modified(existing_rule, "review_content")
                    db.add(existing_rule)
                    await db.flush()
                    await db.refresh(existing_rule)

                    return AppUserDocumentVerificationRulesBaseModel.model_construct(
                        id=existing_rule.id,
                        user_id=existing_rule.user_id,
                        rule_name=existing_rule.rule_name,
                        select_type=existing_rule.select_type,
                        rule_type=existing_rule.rule_type,
                        review_content=existing_rule.review_content,
                        create_time=existing_rule.create_time,
                        update_time=existing_rule.update_time
                    )
                else:
                    # 如果没有review_content，直接返回现有规则
                    return AppUserDocumentVerificationRulesBaseModel.model_construct(
                        id=existing_rule.id,
                        user_id=existing_rule.user_id,
                        rule_name=existing_rule.rule_name,
                        select_type=existing_rule.select_type,
                        rule_type=existing_rule.rule_type,
                        review_content=existing_rule.review_content,
                        create_time=existing_rule.create_time,
                        update_time=existing_rule.update_time
                    )
            else:
                # 检查rule_type是否匹配自建库的rule_name
                custom_rule = await cls.get_rule_name_by_rule_type(db, user_id, model.rule_type)

                if custom_rule:
                    # 找到匹配的自建库规则 - 更新select_type和内容
                    custom_rule.select_type = model.rule_type

                    if model.review_content is not None:
                        current_content = custom_rule.review_content or {}

                        if 'risks' in model.review_content:
                            processed_risks = []
                            for risk in model.review_content['risks']:
                                risk_with_id = risk.copy()
                                risk_with_id['id'] = get_uuid()
                                if 'risk_description' in risk_with_id and not isinstance(
                                        risk_with_id['risk_description'], list):
                                    risk_with_id['risk_description'] = [risk_with_id['risk_description']]
                                processed_risks.append(risk_with_id)
                            current_risks = current_content.get('risks', [])
                            current_content['risks'] = current_risks + processed_risks
                        else:
                            current_content.update(model.review_content)

                        custom_rule.review_content = current_content

                    custom_rule.update_time = datetime.now()
                    attributes.flag_modified(custom_rule, "review_content")
                    db.add(custom_rule)
                    await db.flush()
                    await db.refresh(custom_rule)

                    return AppUserDocumentVerificationRulesBaseModel.model_construct(
                        id=custom_rule.id,
                        user_id=custom_rule.user_id,
                        rule_name=custom_rule.rule_name,
                        select_type=custom_rule.select_type,
                        rule_type=custom_rule.rule_type,
                        review_content=custom_rule.review_content,
                        create_time=custom_rule.create_time,
                        update_time=custom_rule.update_time
                    )
                else:
                    # 新类型规则 - 创建新规则 (system类型)
                    rule_data = {
                        "id": get_uuid(),
                        "user_id": user_id,
                        "select_type": model.rule_type,
                        "rule_type": "system",
                        "create_time": datetime.now(),
                        "update_time": datetime.now()
                    }
        else:
            raise ValueError("必须提供规则名称或规则类型")

        # 处理新规则的review_content
        if model.review_content is not None and 'risks' in model.review_content:
            processed_content = model.review_content.copy()
            processed_risks = []

            for risk in model.review_content['risks']:
                risk_with_id = risk.copy()
                risk_with_id['id'] = get_uuid()

                if 'risk_description' in risk_with_id and not isinstance(risk_with_id['risk_description'], list):
                    risk_with_id['risk_description'] = [risk_with_id['risk_description']]
                processed_risks.append(risk_with_id)

            processed_content['risks'] = processed_risks
            rule_data["review_content"] = processed_content
        elif model.review_content is not None:
            rule_data["review_content"] = model.review_content

        verification_rules = AppUserDocumentVerificationRules(**rule_data)
        db.add(verification_rules)
        await db.flush()
        await db.refresh(verification_rules)

        return AppUserDocumentVerificationRulesBaseModel.model_construct(
            id=verification_rules.id,
            user_id=verification_rules.user_id,
            rule_name=verification_rules.rule_name,
            select_type=verification_rules.select_type,
            rule_type=verification_rules.rule_type,
            review_content=verification_rules.review_content,
            create_time=verification_rules.create_time,
            update_time=verification_rules.update_time
        )

    @classmethod
    async def get_user_verification_rules_by_id(cls, db: AsyncSession, rules_id: str, user_id: str) \
            -> AppUserDocumentVerificationRulesModel | None:
        """
        通过ID获取用户审核规则
        """
        result = await db.execute(
            select(AppUserDocumentVerificationRules)
            .where(AppUserDocumentVerificationRules.id == rules_id,
                   AppUserDocumentVerificationRules.user_id == user_id
                   )
            .order_by(AppUserDocumentVerificationRules.create_time.desc())
        )
        return result.scalars().first()

    @classmethod
    async def get_user_verification_rules_by_name(cls, db: AsyncSession, name: str, user_id: str) \
            -> AppUserDocumentVerificationRulesModel | None:
        """
        通过ID获取用户审核规则
        """
        result = await db.execute(
            select(AppUserDocumentVerificationRules)
            .where(AppUserDocumentVerificationRules.rule_name == name,
                   AppUserDocumentVerificationRules.user_id == user_id
                   )
            .order_by(AppUserDocumentVerificationRules.create_time.desc())
        )
        return result.scalars().first()

    @classmethod
    async def update_user_verification_rules(
            cls,
            db: AsyncSession,
            model: UpdateUserAppDocumentVerificationRulesModel,
            user_id: str
    ) -> AppUserDocumentVerificationRulesBaseModel:
        # 1. 获取并验证规则
        verification_rules = None

        if model.id:
            verification_rules = await cls.get_user_verification_rules_by_id(db, model.id, user_id)
            AssertUtil.true_service(verification_rules, "规则不存在")

        if model.current_risk_name:
            verification_rules = await cls.get_user_verification_rules_by_name(db, model.current_risk_name, user_id)
            AssertUtil.true_service(verification_rules, "规则不存在")
        # 2. 处理不同更新场景
        # 场景1: 仅更新select_type
        if model.migrated_risk_name and not model.current_risk_name and not model.risks_id and not model.review_content:
            verification_rules.select_type = model.rule_type

        # 场景2: 仅更新规则名称
        elif model.current_risk_name and not model.migrated_risk_name and not model.risks_id:
            name_list = await cls.get_user_document_rules_name_list(db, user_id)
            AssertUtil.true_service(
                model.current_risk_name not in name_list or model.current_risk_name == verification_rules.rule_name,
                f"规则名称 {model.current_risk_name} 已存在"
            )
            verification_rules.rule_name = model.current_risk_name

        # 场景3: 迁移风险项
        elif model.migrated_risk_name and model.risks_id:
            # 检查是否尝试迁移到自身
            if verification_rules.select_type == model.migrated_risk_name:
                # 同类型转为更新操作
                if verification_rules.review_content and 'risks' in verification_rules.review_content:
                    for risk in verification_rules.review_content['risks']:
                        if risk.get('id') in model.risks_id and model.review_content:
                            update_data = model.review_content.get('risks', [{}])[0]
                            risk.update({
                                k: v for k, v in update_data.items()
                                if k != 'id'  # 保留原ID
                            })
                            if 'risk_description' in risk and not isinstance(risk['risk_description'], list):
                                risk['risk_description'] = [risk['risk_description']]
                attributes.flag_modified(verification_rules, "review_content")
            else:
                # 不同类型执行迁移
                is_system_type = await db.scalar(
                    select(exists().where(AppDocumentRisk.ch_type == model.migrated_risk_name))
                )

                # 获取或创建目标规则
                target_rule = await cls.get_user_document_rules_by_rule_type(db, user_id, model.migrated_risk_name)
                if not target_rule:
                    target_rule = AppUserDocumentVerificationRules(
                        id=get_uuid(),
                        user_id=user_id,
                        select_type=model.migrated_risk_name,
                        rule_type="system" if is_system_type else "user",
                        create_time=datetime.now(),
                        update_time=datetime.now(),
                        review_content={"risks": []}
                    )
                    db.add(target_rule)

                # 迁移风险项
                if verification_rules.review_content and 'risks' in verification_rules.review_content:
                    source_risks = verification_rules.review_content['risks']
                    remaining_risks = []

                    for risk in source_risks:
                        if risk.get('id') in model.risks_id:
                            migrated_risk = risk.copy()
                            if not migrated_risk.get('id'):
                                migrated_risk['id'] = get_uuid()

                            if model.review_content:
                                update_data = model.review_content.get('risks', [{}])[0]
                                migrated_risk.update({
                                    k: v for k, v in update_data.items()
                                    if k != 'id'  # 保留迁移项的原始ID
                                })

                            if 'risk_description' in migrated_risk and not isinstance(migrated_risk['risk_description'],
                                                                                      list):
                                migrated_risk['risk_description'] = [migrated_risk['risk_description']]

                            target_rule.review_content['risks'].append(migrated_risk)
                        else:
                            remaining_risks.append(risk)

                    verification_rules.review_content['risks'] = remaining_risks
                    attributes.flag_modified(verification_rules, "review_content")
                    attributes.flag_modified(target_rule, "review_content")

        # 场景4: 更新风险项内容
        elif model.risks_id and model.review_content:
            if verification_rules.review_content and 'risks' in verification_rules.review_content:
                for risk in verification_rules.review_content['risks']:
                    if risk.get('id') in model.risks_id:
                        update_data = model.review_content.get('risks', [{}])[0]
                        risk.update({
                            k: v for k, v in update_data.items()
                            if k != 'id'  # 保留原ID
                        })
                        risk['id'] = risk.get('id', get_uuid())  # 确保ID存在
                        if 'risk_description' in risk and not isinstance(risk['risk_description'], list):
                            risk['risk_description'] = [risk['risk_description']]
                attributes.flag_modified(verification_rules, "review_content")

        # 3. 更新公共字段并返回
        verification_rules.update_time = datetime.now()
        await db.commit()
        await db.refresh(verification_rules)

        return AppUserDocumentVerificationRulesBaseModel.model_construct(
            id=verification_rules.id,
            user_id=verification_rules.user_id,
            rule_name=verification_rules.rule_name,
            select_type=verification_rules.select_type,
            rule_type=verification_rules.rule_type,
            review_content=verification_rules.review_content,
            create_time=verification_rules.create_time,
            update_time=verification_rules.update_time
        )

    @classmethod
    async def delete_user_verification_rules(
            cls,
            db: AsyncSession,
            model: DeleteUserAppDocumentVerificationRulesModel,
            user_id: str
    ) -> bool:
        """ 若传递了user_review_ids 说明删除规则组 未传递其他用例。
            若传递了 model.rule_id and model.risk_ids 删除风险

        参数:
            db: 数据库会话
            model: 删除模型
            user_id: 用户ID (用于权限验证)

        返回:
            是否找到并执行了删除操作
        """
        if model.rule_group_ids:
            # 批量删除整个规则组
            return await cls._delete_rule_groups(db, model.rule_group_ids, user_id)
        elif model.rule_id and model.risks_id:
            # 删除特定规则组中的风险项
            return await cls._delete_risks_in_rule(db, model.rule_id, model.risks_id, user_id)
        return False

    @classmethod
    async def _delete_rule_groups(
            cls,
            db: AsyncSession,
            rule_group_ids: List[str],
            user_id: str
    ) -> bool:
        """批量删除规则组（仅执行删除操作，不处理事务）"""
        # 只删除属于该用户的规则组
        to_delete = await db.execute(
            select(AppUserDocumentVerificationRules)
            .where(
                AppUserDocumentVerificationRules.id.in_(rule_group_ids),
                AppUserDocumentVerificationRules.user_id == user_id
            )
        )
        records = to_delete.scalars().all()

        if not records:
            logger.debug(f"用户 {user_id} 未找到要删除的规则组: {rule_group_ids}")
            return False

        for record in records:
            await db.delete(record)
        return True

    @classmethod
    async def _delete_risks_in_rule(
            cls,
            db: AsyncSession,
            rule_id: str,
            risk_ids: List[str],
            user_id: str
    ) -> bool:
        """删除规则中的风险项（仅执行数据修改，不处理事务）"""
        # 验证规则组属于该用户
        rule = await cls.get_user_verification_rules_by_id(db, rule_id, user_id)
        if not rule:
            logger.debug(f"用户 {user_id} 未找到规则组: {rule_id}")
            return False

        if not rule.review_content or 'risks' not in rule.review_content:
            logger.debug(f"规则组 {rule_id} 没有风险项可删除")
            return False

        # 过滤风险项
        original_risks = rule.review_content['risks']
        remaining_risks = [
            risk for risk in original_risks
            if risk.get('id') not in risk_ids
        ]

        if len(remaining_risks) == len(original_risks):
            logger.debug(f"未找到要删除的风险项: {risk_ids}")
            return False

        # 更新规则内容
        rule.review_content['risks'] = remaining_risks
        rule.update_time = datetime.now()
        attributes.flag_modified(rule, "review_content")
        return True

    @classmethod
    async def query_sys_user_risk_list_by_type(
            cls,
            db: AsyncSession,
            model: AppDocumentSysUserVerificationRulesQueryByTypeModel,
            user_id: str
    ) -> Optional[AppUserDocumentVerificationRulesModel]:
        """
        查询单个系统/用户风险规则

        参数:
            db: 数据库会话
            model: 查询模型
            user_id: 用户ID

        返回:
            单个风险规则对象，如果未找到则返回None
        """
        # 1. 获取规则名称
        name_list = await cls.get_user_document_rules_name_list(db, user_id)
        rule_name = model.rule_name or (name_list[0] if name_list else None)

        if not rule_name:
            return None

        # 2. 查询系统风险
        sys_risk = (await db.execute(
            select(AppDocumentRisk).where(
                AppDocumentRisk.ch_type == rule_name if rule_name else True
            ).limit(1)
        )).scalars().first()

        # 3. 查询用户规则
        user_rule = (await db.execute(
            select(AppUserDocumentVerificationRules).where(
                AppUserDocumentVerificationRules.user_id == user_id,
                or_(
                    AppUserDocumentVerificationRules.rule_name == rule_name,
                    and_(
                        AppUserDocumentVerificationRules.select_type == rule_name,
                        AppUserDocumentVerificationRules.rule_type == "system",
                        AppUserDocumentVerificationRules.rule_name == None
                    )
                )
            ).limit(1)
        )).scalars().first()

        # 4. 获取所有用户规则用于映射
        all_user_rules = (await db.execute(
            select(AppUserDocumentVerificationRules).where(
                AppUserDocumentVerificationRules.user_id == user_id
            )
        )).scalars().all()

        # 5. 构建规则映射
        name_to_rule = {r.rule_name: r for r in all_user_rules if r.rule_name}
        type_to_rule = {}
        for rule in all_user_rules:
            if rule.select_type:
                if rule.select_type not in type_to_rule or rule.rule_type == "user":
                    type_to_rule[rule.select_type] = rule

        # 6. 安全解析内容
        def safe_parse_content(content):
            if not content:
                return None
            try:
                if isinstance(content, str):
                    return json.loads(content)
                return content if isinstance(content, dict) else None
            except:
                return None

        # 7. 获取合并后的内容
        def get_merged_content(rule):
            if not rule:
                return None

            current_risks = []
            rule_content = safe_parse_content(rule.review_content)
            if rule_content and isinstance(rule_content, dict):
                current_risks = rule_content.get('risks', [])
                for risk in current_risks:
                    risk['type'] = 'user'

            bound_risks = []
            if rule.select_type and rule.rule_type == "user":
                bound_rule = name_to_rule.get(rule.select_type) or type_to_rule.get(rule.select_type)
                if bound_rule and bound_rule.id != rule.id:
                    bound_content = safe_parse_content(bound_rule.review_content)
                    if bound_content and isinstance(bound_content, dict):
                        bound_risks = bound_content.get('risks', [])
                        for risk in bound_risks:
                            risk['type'] = 'user'

            return {'risks': current_risks + bound_risks} if (current_risks or bound_risks) else None

        # 8. 构建结果
        if sys_risk:
            matched_rule = name_to_rule.get(sys_risk.ch_type) or type_to_rule.get(sys_risk.ch_type)
            merged_content = get_merged_content(matched_rule)

            sys_content = safe_parse_content(sys_risk.review_content)
            if sys_content and isinstance(sys_content, dict):
                sys_risks = sys_content.get('risks', [])
                for risk in sys_risks:
                    risk['type'] = 'system'

                combined_risks = sys_risks + (merged_content.get('risks', []) if merged_content else [])

                if model.risk_name:
                    search_term = model.risk_name.lower()
                    filtered_risks = [
                        risk for risk in combined_risks
                        if fuzz.partial_ratio(search_term, risk.get('risk_name', '').lower()) > 70
                    ]
                    if not filtered_risks:
                        return None  # 过滤后没内容，返回空
                    final_content = {'risks': filtered_risks}
                else:
                    final_content = {'risks': combined_risks} if combined_risks else None
                return AppUserDocumentVerificationRulesModel.model_construct(
                    id=matched_rule.id if matched_rule else sys_risk.id,
                    sys_risk_id=sys_risk.id,
                    custom_risk_id=matched_rule.id if matched_rule else None,
                    rule_name=matched_rule.rule_name if matched_rule else None,
                    select_type=sys_risk.ch_type,
                    rule_type="user" if matched_rule else "system",
                    review_content=final_content,
                    create_time=matched_rule.create_time if matched_rule else sys_risk.create_time,
                    update_time=matched_rule.update_time if matched_rule else sys_risk.update_time
                )

        if user_rule:
            merged_content = get_merged_content(user_rule)

            all_risks = merged_content.get('risks', []) if merged_content else []

            if model.risk_name:
                search_term = model.risk_name.lower()
                filtered_risks = [
                    risk for risk in all_risks
                    if fuzz.partial_ratio(search_term, risk.get('risk_name', '').lower()) > 70

                ]
                if not filtered_risks:
                    return None  # 过滤后没内容了，返回空
                final_content = {'risks': filtered_risks}
            else:
                final_content = merged_content
            return AppUserDocumentVerificationRulesModel.model_construct(
                id=user_rule.id,
                sys_risk_id=None,
                custom_risk_id=user_rule.id,
                rule_name=user_rule.rule_name,
                select_type=user_rule.select_type,
                rule_type="user",
                review_content=final_content,
                create_time=user_rule.create_time,
                update_time=user_rule.update_time
            )

        return None

    @classmethod
    async def get_latest_version_by_document_id_user_id(cls, db: AsyncSession, document_id: str,
                                                        user_id: str) -> AppDocumentModel:
        # 获取文档信息（确保文档属于该用户）
        document = await AppDocumentDao.get_by_document_id_user_id(db, user_id, document_id)
        AssertUtil.true_service(document is not None, "文档不存在或不属于该用户")

        # 获取文档的最新版本
        latest_version = await AppDocumentDao.get_latest_version_by_document_id(db, document_id)
        AssertUtil.true_service(latest_version is not None, "文档版本不存在")

        # 转换为AppDocumentModel
        return AppDocumentModel.model_construct(
            id=document.id,
            name=document.name,
            user_id=document.user_id,
            document_version_id=latest_version.id,
            document_version_name=latest_version.document_version_name,
            session_id=document.session_id,
            content=latest_version.content,
            version=latest_version.version,
            auto_review=document.auto_review,
            create_time=document.create_time,
            update_time=document.update_time
        )

    @classmethod
    async def get_user_document_rules_name_list(cls, db: AsyncSession, user_id: str) -> List[str]:
        """
        获取用户文档规则名称列表，用户自建的规则名称排在前面

        返回格式示例:
        ["用户自建规则1", "用户自建规则2", "系统规则1", "系统规则2"]
        """
        result = []

        # 先查询用户自定义规则（保证排在前面）
        user_rules = await db.execute(
            select(AppUserDocumentVerificationRules.rule_name)
            .where(
                AppUserDocumentVerificationRules.user_id == user_id,
                AppUserDocumentVerificationRules.rule_name.isnot(None)
            )
            .order_by(AppUserDocumentVerificationRules.update_time.desc())
        )
        for rule in user_rules:
            result.append(rule.rule_name)

        # 再查询系统风险规则（排在后面）
        system_risks = await db.execute(
            select(AppDocumentRisk.ch_type)
            .order_by(AppDocumentRisk.update_time.desc())
        )
        for risk in system_risks:
            result.append(risk.ch_type)

        return result

    @classmethod
    async def get_user_document_rules_by_rule_type(
            cls,
            db: AsyncSession,
            user_id: str,
            rule_type: str
    ) -> AppUserDocumentVerificationRules | None:  # 改为返回SQLAlchemy模型类型
        """
        根据rule_type获取用户文档审核规则（直接返回数据库实体，用于后续操作）
        """
        result = await db.execute(
            select(AppUserDocumentVerificationRules)
            .where(
                AppUserDocumentVerificationRules.user_id == user_id,
                AppUserDocumentVerificationRules.select_type == rule_type
            )
            .order_by(AppUserDocumentVerificationRules.update_time.desc())
            .limit(1)
        )
        return result.scalars().first()

    @classmethod
    async def get_user_document_new_rules_by_rule_type(
            cls,
            db: AsyncSession,
            user_id: str,
            rule_type: str
    ) -> AppUserDocumentVerificationRules | None:  # 改为返回SQLAlchemy模型类型
        """
        根据rule_type获取用户文档审核规则（直接返回数据库实体，用于后续操作）
        """
        result = await db.execute(
            select(AppUserDocumentVerificationRules)
            .where(
                AppUserDocumentVerificationRules.user_id == user_id,
                or_(
                    # 优先匹配rule_name和select_type都等于rule_type的规则
                    and_(
                        AppUserDocumentVerificationRules.rule_name == rule_type,
                        AppUserDocumentVerificationRules.select_type == rule_type
                    ),
                    # 其次匹配仅select_type等于rule_type的规则
                    AppUserDocumentVerificationRules.select_type == rule_type
                )
            )
            .order_by(
                # 确保完全匹配的规则排在前面
                case(
                    (and_(
                        AppUserDocumentVerificationRules.rule_name == rule_type,
                        AppUserDocumentVerificationRules.select_type == rule_type
                    ), 0),
                    else_=1
                ),
                AppUserDocumentVerificationRules.update_time.desc()
            )
            .limit(1)
        )
        return result.scalars().first()

    @classmethod
    async def get_rule_name_by_rule_type(cls, db: AsyncSession, user_id: str, rule_type: str) \
            -> AppUserDocumentVerificationRules | None:
        """
        根据rule_type获取用户文档审核规则（改进版）

        参数:
            db: 数据库会话
            user_id: 用户ID
            rule_type: 规则类型（匹配rule_name或rule_type字段）

        返回:
            最新的匹配规则（按更新时间降序），如果没有则返回None
        """
        result = await db.execute(
            select(AppUserDocumentVerificationRules)
            .where(
                AppUserDocumentVerificationRules.user_id == user_id,
                AppUserDocumentVerificationRules.rule_type == 'user',
                AppUserDocumentVerificationRules.rule_name == rule_type
            )
            .order_by(AppUserDocumentVerificationRules.update_time.desc())
            .limit(1)
        )

        return result.scalars().first()

    @classmethod
    async def get_user_sys_risks_by_review_list(cls, db: AsyncSession, user_id: str, review_id_list: List[str]):
        if not review_id_list:
            return {"review_content": {"risks": []}, "user_review_content": {"risks": []}}

        # 1. 先查询所有审查清单，收集所有风险类型列表
        review_lists = await db.execute(
            select(AppUserDocumentReviewList)
            .where(
                AppUserDocumentReviewList.id.in_(review_id_list),
                AppUserDocumentReviewList.user_id == user_id
            )
        )
        review_lists = review_lists.scalars().all()

        # 收集所有风险类型
        risk_types = set()
        for review_list in review_lists:
            if review_list.type_list and isinstance(review_list.type_list, list):
                risk_types.update(review_list.type_list)

        if not risk_types:
            return {"system_risks": {}, "user_risks": {}}

        # 合并系统风险的risks
        sys_results = await db.execute(
            select(AppDocumentRisk.review_content)
            .where(AppDocumentRisk.ch_type.in_(risk_types))
        )
        sys_risks = []
        for content in sys_results.scalars().all():
            try:
                content_dict = json.loads(content) if isinstance(content, str) else content
                sys_risks.extend(content_dict.get('risks', []))
            except (json.JSONDecodeError, AttributeError):
                logger.error("用户自定义风险规则解析失败：{}".format(content))
                continue

        # 合并用户风险的risks
        user_results = await db.execute(
            select(AppUserDocumentVerificationRules.review_content)
            .where(
                AppUserDocumentVerificationRules.user_id == user_id,
                or_(
                    AppUserDocumentVerificationRules.rule_name.in_(risk_types),
                    AppUserDocumentVerificationRules.select_type.in_(risk_types)
                )
            )
        )
        user_risks = []
        for content in user_results.scalars().all():
            try:
                content_dict = json.loads(content) if isinstance(content, str) else content
                user_risks.extend(content_dict.get('risks', []))
            except (json.JSONDecodeError, AttributeError):
                logger.error("用户自定义风险规则解析失败：{}".format(content))
                continue

        return {
            "review_content": {"risks": sys_risks},
            "user_review_content": {"risks": user_risks}
        }

    @classmethod
    async def create_fy_review(cls, db: AsyncSession, **kwargs):
        if 'id' not in kwargs or not kwargs['id']:
            kwargs['id'] = get_uuid()
        if 'create_time' not in kwargs:
            kwargs['create_time'] = datetime.now()
        if 'update_time' not in kwargs:
            kwargs['update_time'] = datetime.now()

        fy_review = AppFyopenDocumentReviewRules(**kwargs)
        db.add(fy_review)
        await db.flush()
        return fy_review

    @classmethod
    async def get_fy_review_by_task_id(cls, db: AsyncSession, task_id) -> AppFyopenDocumentReviewRules | None:
        result = await db.execute(
            select(AppFyopenDocumentReviewRules)
            .where(AppFyopenDocumentReviewRules.fy_task_id == task_id)
        )
        return result.scalars().first()


class AppDocumentService:

    @classmethod
    async def create(
            cls,
            query_db: AsyncSession,
            user_id: str,
            session_id: str,
            content: Any,
            name: str,
            document_id: str = None
    ) -> AppDocumentModel:
        """
               创建文档或版本
               1. 有document_id: 只创建版本
               2. 无document_id: 创建文档和版本
        """
        # 解析传递过来的 内容 有可能是{finalReport: } ， 或这个是 字符串
        try:
            if isinstance(content, (dict, list)):
                content = json.dumps(content, ensure_ascii=False)
            elif not isinstance(content, str):
                content = str(content)
            version_id = None
            if document_id:
                # 创建版本并更新文档,更新报告时间是否审查文档
                document = await AppDocumentDao.get_by_id(query_db, document_id)
                if document:
                    version = await AppDocumentDao.create_version(query_db, content, user_id, session_id, document_id)
                    version_id = version.id
                    auto_reviews = await AppDocumentDao.get_document_view_by_sid_uid(query_db, user_id, session_id)
                    if auto_reviews:
                        await AppDocumentDao.update_document_time(query_db, document_id, auto_reviews)
                else:
                    await AppDocumentDao.update_document_time(query_db, document_id)

            else:
                # 创建新文档和版本
                auto_reviews = await AppDocumentDao.get_document_view_by_sid_uid(query_db, user_id, session_id)
                if auto_reviews:
                    document = await AppDocumentDao.create(query_db, user_id, session_id, name, auto_reviews)
                else:
                    document = await AppDocumentDao.create(query_db, user_id, session_id, name)

                document_id = document.id
                version = await AppDocumentDao.create_version(query_db, content, user_id, session_id, document.id)
                version_id = version.id

            # 获取文档及最新版本信息
            await query_db.commit()
            document = await AppDocumentDao.get_by_id(query_db, document_id)
            latest_version = await AppDocumentDao.get_version_by_id(query_db, version_id)

            # 转换为AppDocumentModel
            return AppDocumentModel.model_construct(
                id=document.id,
                name=document.name,
                user_id=document.user_id,
                document_version_id=latest_version.id if latest_version else None,
                document_version_name=latest_version.document_version_name if latest_version else None,
                session_id=document.session_id,
                content=latest_version.content if latest_version else None,
                version=latest_version.version if latest_version else None,
                auto_review=document.auto_review,
                create_time=document.create_time,
                update_time=document.update_time
            )
        except Exception as e:
            await query_db.rollback()  # 显式回滚
            logger.error(f"文档创建失败: {e}")
            raise  # 重新抛出异常让上层处理

    @classmethod
    async def simple_get_prompt_by_name(cls, prompt_name: str) -> PromptTemplateModel | None:
        async with AsyncSessionLocal() as db:
            a = await AppDocumentDao.get_prompt_by_name(db, prompt_name)
        return a

    @classmethod
    @redis_cache(enabled=True, key="prompt_name")
    async def simple_get_prompt_content_by_name(cls, prompt_name: str) -> str | None:
        model: PromptTemplateModel = await cls.simple_get_prompt_by_name(prompt_name)
        return model.content if model else None

    @classmethod
    async def get_by_id(
            cls,
            query_db: AsyncSession,
            document_id: str
    ) -> AppDocumentModel | None:
        """获取文档(VO)"""
        document = await AppDocumentDao.get_by_id(query_db, document_id)
        if not document:
            return None

        latest_version = await AppDocumentDao.get_latest_version(query_db, document_id)

        return AppDocumentModel.model_construct(
            id=document.id,
            name=document.name,
            user_id=document.user_id,
            document_version_id=latest_version.id if latest_version else None,
            document_version_name=latest_version.document_version_name if latest_version else None,
            session_id=document.session_id,
            content=latest_version.content if latest_version else None,
            version=latest_version.version if latest_version else None,
            auto_review=document.auto_review,
            create_time=document.create_time,
            update_time=document.update_time
        )

    @classmethod
    async def get_version_by_id(
            cls,
            query_db: AsyncSession,
            document_version_id: str
    ) -> AppDocumentVersionModel | None:
        """获取文档版本列表"""
        version = await AppDocumentDao.get_version_by_id(query_db, document_version_id)
        if version:
            return AppDocumentVersionModel.model_construct(
                id=version.id,
                document_id=version.document_id,
                document_version_name=version.document_version_name,
                version=version.version,
                content=version.content,
                user_id=version.user_id,
                session_id=version.session_id,
                create_time=version.create_time
            )
        return None

    @classmethod
    async def get_version_model_by_id(
            cls,
            query_db: AsyncSession,
            document_version_id: str,
            user_id: str
    ) -> AppDocumentModel | None:
        """通过版本ID获取文档及对应文档信息"""
        return await AppDocumentDao.get_document_model_by_version_id(query_db, document_version_id, user_id)

    @classmethod
    async def update(cls, db, user_id: str, model: AppDocumentUpdateModel) -> AppDocumentModel:
        try:
            document_id = model.document_id
            document_version_id = model.document_version_id
            if model.name and model.content is None:
                await AppDocumentDao.update_document_name(db, user_id, model)
            else:
                await AppDocumentDao.create_version_by_model(db, model.content, user_id, model)
            await db.commit()
            return await cls.get_document_model_by_model(db, document_id, document_version_id)
        except Exception as e:
            await db.rollback()
            logger.exception("更新文档失败", exc_info=e)
            raise e

    @classmethod
    async def query(cls, db: AsyncSession, model: AppDocumentQueryModel, user_id: str, is_page=True):
        return await AppDocumentDao.query(db, model, user_id, is_page)

    @classmethod
    async def history_document_version_list(cls, db: AsyncSession, model: AppHistoryDocumentVersionQueryModel,
                                            user_id: str,
                                            is_page=True):
        return await AppDocumentDao.history_document_version_list(db, model, user_id, is_page)

    @classmethod
    async def history_document_new_version_list(cls, db: AsyncSession, document_id: str,
                                                user_id: str):
        return await AppDocumentDao.get_latest_version_by_document_id_user_id(db, document_id, user_id)

    @classmethod
    async def save_receive_message(cls, user_id: str, message_id: str, model: LawChatModel,
                                   results: list | None = None):
        try:
            if results is None:
                results = []
            result_dict = parse_lines(results)
            logger.info(f"收到回复:parse:{result_dict},result:{results}")
            if not result_dict:
                return
            async with AsyncSessionLocal() as db:
                doc_model = None
                if 'reporter' in result_dict and "content" in result_dict['reporter']:
                    document_type = await AppDocumentService.classify_contract(result_dict['reporter']['content'],
                                                                               user_id)
                    chinese_name = CONTRACT_TYPE_MAPPING.get(document_type, DEFAULT_CONTRACT_NAME)
                    version_number = datetime.now().strftime("%Y%m%d%H%M%S") + f"{random.randint(0, 99):02d}"
                    # 获取中文名称
                    name = chinese_name + version_number
                    doc_model = await cls.create(db, user_id, model.session_id, result_dict['reporter']['content'],
                                                 name)
                content = result_dict['planner']['content'] \
                    if "planner" in result_dict and "content" in result_dict['planner'] else None
                if not content:
                    content = result_dict['coordinator']['content'] \
                        if "coordinator" in result_dict and "content" in result_dict['coordinator'] else None
                if not content:
                    content = {}
                await AppChatService.add_message(
                    db,
                    session_id=model.session_id,
                    user_id=user_id,
                    id=message_id,
                    sender="ai",
                    message={
                        "content": content,
                        "type": "INTERRUPT" if "interrupt" in result_dict else "MESSAGE",
                        "interrupt": result_dict['interrupt'] if "interrupt" in result_dict else None,
                        "origin_result": result_dict,
                        "app_document": {
                            "document_version_id": doc_model.document_version_id,
                            "name": doc_model.name,
                            "document_id": doc_model.id,
                        } if doc_model else None
                    },
                    message_type='text',
                    create_time=datetime.now()
                )
                if doc_model:
                    return doc_model
        except Exception as e:
            logger.exception(f"记录返回消息失败:model,{model}", e)

    @classmethod
    async def save_send_message(cls, model: LawChatModel, user_id: str):
        logger.info(f"收到请求:{model}")
        async with AsyncSessionLocal() as db:
            if not model.session_id:
                app_session_model = await AppChatService.create_session(
                    db, AppSessionModel.model_construct(
                        agent_id=model.agent_id,
                        user_id=user_id,
                        company_id=None,
                        create_time=datetime.now(),
                        session_name=model.message.content if len(
                            model.message.content) < 64 else model.message.content[:64],
                        info={},
                        type='NORMAL'
                    )
                )
                model.session_id = app_session_model.id
            else:
                app_session = await AppChatDao.get_session_by_id(db, model.session_id)
                AssertUtil.true_service(app_session, "会话不存在")
                AssertUtil.true_service(app_session.user_id == user_id, "用户不匹配")
            message = {"content": model.message.content, "type": "MESSAGE"}
            if model.message.relation:
                message.update({"relation": model.message.relation})
            if model.message.payload:
                message.update({"payload": model.message.payload})
            await AppChatService.add_message(
                db,
                session_id=model.session_id,
                user_id=user_id,
                sender="user",
                message=message,
                message_type='text',
                create_time=datetime.now()
            )

    @classmethod
    async def get_document_model_by_model(cls, db: AsyncSession, document_id: str, document_version_id: str) \
            -> AppDocumentModel:
        if document_version_id:
            documentVersion = await AppDocumentDao.get_version_by_id(db, document_version_id)
            document = await AppDocumentDao.get_by_id(db, documentVersion.document_id)
            last_version = await AppDocumentDao.get_latest_version_by_document_id(db, document.id)
            return AppDocumentModel.model_construct(
                id=document.id,
                name=document.name,
                user_id=document.user_id,
                document_version_id=last_version.id if last_version else None,
                document_version_name=last_version.document_version_name if last_version else None,
                session_id=document.session_id,
                content=last_version.content if last_version else None,
                version=last_version.version if last_version else None,
                auto_review=document.auto_review,
                create_time=last_version.create_time if last_version else document.create_time,
                update_time=last_version.create_time if last_version else document.update_time,
            )
        elif document_id:
            document = await AppDocumentDao.get_by_id(db, document_id)
            if not document:
                raise ValueError(f"未找到文档ID: {document_id}")
            latest_version = await AppDocumentDao.get_latest_version_by_document_id(db, document_id)
            return AppDocumentModel.model_construct(
                id=document.id,
                name=document.name,
                user_id=document.user_id,
                document_version_id=latest_version.id if latest_version else None,
                document_version_name=latest_version.document_version_name if latest_version else None,
                session_id=document.session_id,
                content=latest_version.content if latest_version else None,
                version=latest_version.version if latest_version else None,
                auto_review=document.auto_review,
                create_time=latest_version.create_time if latest_version else document.create_time,
                update_time=latest_version.create_time if latest_version else document.update_time,
            )
        else:
            raise ValueError("请提供文档ID或版本ID")

    @classmethod
    async def get_prompt_list(cls, db: AsyncSession, page_num: int, page_size: int, is_page: bool = True):
        return await AppDocumentDao.get_prompt_list(db, page_num, page_size, is_page)

    @classmethod
    async def add_prompt_model_info(cls, db: AsyncSession, model: AddPromptTemplateModel):
        try:
            result = await AppDocumentDao.add_prompt_model_info(db, model)
            await db.commit()
            return result
        except Exception as e:
            logger.exception(f"添加提示词失败:model,{model}", e)
            raise e

    @classmethod
    async def delete_prompt_model_by_id(cls, db: AsyncSession, model: DeletePromptTemplateModel):
        try:
            result = await AppDocumentDao.delete_prompt_model_by_id(db, model)
            await db.commit()
            return result
        except Exception as e:
            logger.exception(f"删除提示词失败:model,{model}", e)
            raise e

    @classmethod
    async def update_prompt_model_by_id(cls, db: AsyncSession, model: UpdatePromptTemplateModel):
        try:
            result = await AppDocumentDao.update_prompt_model_by_id(db, model)
            await db.commit()
            return result
        except Exception as e:
            logger.exception(f"更新提示词失败:model,{model}", e)
            raise e

    @classmethod
    async def query_prompt(cls, db: AsyncSession, model: PromptTemplateQueryModel, is_page: bool = True):
        return await AppDocumentDao.query_prompt(db, model, is_page)

    @classmethod
    async def query_risk_list(cls, db: AsyncSession, model: AppDocumentRiskQueryModel):
        return await AppDocumentDao.query_risk_list(db, model)

    @classmethod
    async def get_risk_by_id(cls, db: AsyncSession, review_id: str):
        return await AppDocumentDao.get_risk_by_id(db, review_id)

    @classmethod
    async def simple_get_risk_list_by_type(cls, contract_type: str) -> str:
        try:
            async with AsyncSessionLocal() as db:
                result = await AppDocumentDao.get_sys_user_risk_model_by_type(db, contract_type)

            def extract_risks(content):
                if not content:
                    return []
                try:
                    content = content if isinstance(content, dict) else (
                        json.loads(content)
                        if isinstance(content, str) and content.strip().startswith('{')
                        else {}
                    )
                    return content.get('risks', []) if isinstance(content, dict) else []
                except Exception:
                    return []

            combined_risks = [
                risk for risk in
                extract_risks(result.get("review_content", {})) +
                extract_risks(result.get("user_review_content", {}))
                if isinstance(risk, dict)
            ] if result else []

            return json.dumps(combined_risks, ensure_ascii=False, indent=2)
        except Exception:
            return "[]"

    @classmethod
    async def create_review(cls, db: AsyncSession, user_id, content, **kwargs) -> AppDocumentReview | None:
        review = await AppDocumentDao.create_review(db, user_id=user_id, content=content, **kwargs)
        i = review.id
        await db.commit()
        return await cls.get_review_by_id(db, i)

    @classmethod
    async def create_review_by_document_version_id(
            cls, db: AsyncSession, document_version_id, user_id) -> AppDocumentReview | None:
        document = await AppDocumentService.get_version_model_by_id(db, document_version_id, user_id)
        AssertUtil.true_service(document, "文档不存在")
        review = await cls.create_review(
            db,
            user_id=user_id,
            content=document.content,
            session_id=document.session_id,
            document_version_id=document_version_id,
            name=document.name,
            stage='overview'
        )
        return review

    @classmethod
    async def update_review(cls, db: AsyncSession, user_id: str, model: ReviewUpdateModel):
        review = await cls.get_review_by_id(db, model.id)
        AssertUtil.true_service(review is not None, "不存在的审查任务")
        AssertUtil.true_service(review.user_id == user_id, "不存在的审查任务")
        if review.type:
            AssertUtil.true_service(review.risks is not None, "审查清单不能为空")
        if model.content:
            review.content = model.content
        if model.risk_result:
            result_map = {}
            for x in model.risk_result:
                if x.id not in result_map:
                    result_map[x.id] = {}
                result_map[x.id][x.contract_risk] = x.status

            for x in review.risks:
                if "ai_risk_list" not in x:
                    continue
                if not x['selected']:
                    continue
                if x["id"] not in result_map:
                    continue
                for y in x["ai_risk_list"]:
                    if y['contract_risk'] not in result_map[x['id']]:
                        continue
                    y["status"] = result_map[x["id"]][y['contract_risk']]
        review.update_time = datetime.now()
        attributes.flag_modified(review, "risks")
        if review.document_version_id:
            await AppDocumentService.update(
                db, user_id,
                AppDocumentUpdateModel.model_construct(
                    document_version_id=review.document_version_id, content=review.content)
            )
        await db.commit()
        return await cls.get_review_by_id(db, model.id)

    @classmethod
    async def update_review_risk_result(cls, db: AsyncSession, review_id: str, risks: list[ContractReviewResult]):
        review = await cls.get_review_by_id(db, review_id)
        AssertUtil.true_service(review is not None, "不存在的审查任务")
        risk_map = {s['id']: s for s in review.risks}

        for risk in risks:
            old_risk = risk_map.get(risk.id)
            if not old_risk:
                logger.warning(f"大模型出现幻觉了,虚拟出来了个不存在的ID,{review_id},大模型的risk:{json.dumps(risk)}")
                continue

            # 处理系统风险
            if old_risk:
                old_risk['ai_risk_list'] = [f.model_dump() | {"status": "pending"} for f in risk.risks]
                old_risk['ai_risk_name'] = risk.risk_name

        # 标记修改字段
        attributes.flag_modified(review, "risks")
        review.stage = 'result'
        await db.commit()

    @classmethod
    async def start_review(cls, db: AsyncSession, user_id: str, model: ReviewStartModel):
        from module_agent.prose.graph.builder import build_graph as build_prose_graph

        review = await cls.get_review_by_id(db, model.id)
        AssertUtil.true_service(review is not None, "不存在的审查任务")
        AssertUtil.true_service(review.user_id == user_id, "不存在的审查任务")
        AssertUtil.true_service(review.risks is not None, "审查清单不能为空")
        risks = review.risks.copy()
        for risk in risks:
            risk['selected'] = risk['id'] in model.selected_risk_ids
        review.risks = risks

        review_degree = review.review_degree
        review_stance = review.review_stance
        attributes.flag_modified(review, "risks")
        attributes.flag_modified(review, "review_degree")
        attributes.flag_modified(review, "review_stance")
        await db.commit()
        await db.refresh(review)
        async with build_prose_graph() as workflow:
            thread_id = get_uuid()
            logger.info(f"审查开始,review_id:{model.id},thread_id:{thread_id}")
            config = {"configurable": {"thread_id": thread_id}}
            enable_risks = [
                x for x in risks if x['selected']
            ]
            events = workflow.astream({"content": review.content, "risks": enable_risks, "review_degree": review_degree,
                                       "review_stance": review_stance,
                                       "option": "contract_check"},
                                      stream_mode="values", subgraphs=True, config=config)
            async for _, event in events:
                pass
            state = await workflow.aget_state(config)
            await AppDocumentService.update_review_risk_result(db, model.id, state.values['output'])
            await db.refresh(review)
        # try:
        #     fy_risks=await cls.query_fy_result(review,user_id,db)
        #     if not fy_risks:
        #         return await cls.get_review_by_id(db, model.id)
        #     await db.refresh(review)
        #     max_id=0
        #     for x in review.risks:
        #         if x['id']>max_id:
        #             max_id=x['id']
        #     new_risks=await llm_risk(fy_risks,review.content)
        #     n=[]
        #     for x in new_risks:
        #         x.id=max_id+1
        #         max_id+=1
        #         d=x.model_dump()
        #         d.pop("risks")
        #         d.pop("status")
        #         n.append(d)
        #     review.risks=review.risks+n
        #     attributes.flag_modified(review, "risks")
        #     await db.commit()
        # except Exception as e:
        #     logger.exception(f"法研审查报错,{model.id}")
        return await cls.get_review_by_id(db, model.id)

    @classmethod
    async def query_fy_result(cls,review:AppDocumentReview,user_id:str,db:AsyncSession):
        logger.info("----------The review of fyopen has begun----------")
        fy_open_apply_util = FyOpenApplyUtil()
        fy_id = get_uuid()
        logger.info(f"法研开始创建任务,{fy_id},{review.id}")
        fy_res = fy_open_apply_util.create_task(user_id, review.content)
        fy_task_id = fy_res.get("data").get('task_id')
        await cls.create_fy_review(
            db,
            id=fy_id,
            user_id=user_id,
            document_id=review.id,
            fy_task_id=fy_task_id,
            fy_risks=None,
            status=0,
            progress=None
        )
        max_loop = 5
        try:
            for i in range(max_loop):
                await asyncio.sleep(120)
                # 获取法研结果,如果抛异常则中断执行
                fy_review_res = fy_open_apply_util.get_task_result(user_id, fy_task_id)
                if not fy_review_res:
                    logger.info(f"法研获取任务结果为空,继续执行:{user_id},{fy_task_id}")
                    continue
                logger.info(f"法研获取任务结果,{user_id},{fy_task_id},{fy_review_res}")
                progress = fy_review_res.get("data", {}).get("progress", "")
                if str(progress) != "100":
                    continue
                fy_risks = fy_review_res.get("data").get("results")
                review_obj = dict(
                    fy_risks=fy_risks,
                    status=1,
                    progress=str(progress)
                )
                await cls.update_fy_review_rules(db, task_id=fy_task_id, **review_obj)
                return fy_risks
            return []
        except Exception as e:
            logger.exception(f"法研报错:{user_id},{fy_task_id}")
            return []
    @classmethod
    async def classify_contract(cls, db: AsyncSession, content: str, user_id: str):
        nameList = await AppDocumentDao.get_user_contract_name(db, user_id)
        type_prompt = await get_prompt("review.contract_typed",
                                       f"""请把用户输入的合同进行分类,合同类型列表： {nameList}
                                          要求：1. 只返回列表中的合同类型字符串，不要包含任何其他内容。
                                          2. 如果输入内容明显不是合同或无法分类，必须返回"not_contract" 。
                                          3. 确保分类结果严格匹配列表中的类型名称
                                          """
                                       )
        response = await (await get_llm_by_config(False, False)).ainvoke(
            input=[SystemMessage(content=type_prompt), HumanMessage(content=content)])
        return response.content

    @classmethod
    async def generate_session_name(cls, content: str):

        try:
            prompt = """
                       请根据用户输入内容进行分析是什么类型合同，只需返回最匹配的类型名称，要求：
                        - 用简洁的汉字概括（例如： 房租租赁合同 ，离婚协议等 ）
                        - 不允许包含任何符号
                        - 如果无法确定类型，返回"其他合同"
                     """
            response = await (await get_llm_by_config(False, False)).ainvoke(
                input=[SystemMessage(content=prompt), HumanMessage(content=content)])

            version_number = datetime.now().strftime("%Y%m%d%H%M%S")
            return response.content + version_number
        except Exception as e:
            logger.error(f"合同类型识别失败: {e}")
            version_number = datetime.now().strftime("%Y%m%d%H%M%S")
            return "其他合同" + version_number

    @classmethod
    async def generate_review(cls, db: AsyncSession, user_id: str, model: ReviewGenerateModel):
        review = await cls.get_review_by_id(db, model.id)
        AssertUtil.true_service(review is not None, "不存在的审查任务")
        AssertUtil.true_service(review.user_id == user_id, "不存在的审查任务")
        if (not review.type or review.type == "") and (not model.type or model.type == ""):
            llm_classify = await AppDocumentService.classify_contract(db, review.content, user_id)
            AssertUtil.true_service(llm_classify != "not_contract", "只支持合同文档的审查")
            review.type = llm_classify
        else:
            llm_classify = review.type or model.type
            if not review.type or review.type == "":
                review.type = llm_classify

        risk_model = await AppDocumentDao.get_sys_user_risk_model_by_type(db, llm_classify)
        AssertUtil.true_service(risk_model is not None, "不支持的合同类型:" + llm_classify)

        default_risks = []
        if model.review_id_list:
            review.review_id_list = model.review_id_list
            most_risks = await AppDocumentDao.get_user_sys_risks_by_review_list(db, user_id, model.review_id_list)
            risks = most_risks.get('review_content', {}).get('risks', default_risks)
            user_risks = most_risks.get('user_review_content', {}).get('risks', default_risks)
        else:
            risks = (risk_model or {}).get("review_content", {}).get("risks", default_risks)
            user_risks = (risk_model or {}).get("user_review_content", {}).get("risks", default_risks)

        # 为风险项添加ID和选择状态
        idi = 0
        for risk in risks:
            risk["id"] = idi
            risk['selected'] = True
            idi += 1

        for user_risk in user_risks:
            user_risk["id"] = idi
            user_risk['selected'] = True
            idi += 1

        combined_risks = risks + user_risks

        # 修改点3：直接存储数组
        review.risks = combined_risks
        review.review_stance = model.review_stance if model.review_stance else '均势'
        review.review_degree = model.review_degree if model.review_degree else '中立'
        review.stage = 'checklist'
        await db.commit()
        return await cls.get_review_by_id(db, model.id)

    @classmethod
    async def get_review_by_id(cls, db: AsyncSession, id: str):
        return await AppDocumentDao.get_review_by_id(db, id)

    @classmethod
    async def add_sys_risk_list(cls, db: AsyncSession, model: AddAppDocumentRiskModel):
        try:
            result = await AppDocumentDao.add_document_risk(db, model)
            await db.commit()
            return result
        except Exception as e:
            logger.exception(f"添加系统文档风险审查清单失败:model,{model}", e)
            raise e

    @classmethod
    async def to_review_mode(cls, review: AppDocumentReview):
        return AppDocumentReviewModel.model_construct(**review.__dict__)

    @classmethod
    async def query_review(cls, db, model, user_id, is_page):
        return await AppDocumentDao.query_review(db, model, user_id, is_page)

    @classmethod
    async def generate_document_summary(cls, content: str):
        try:
            prompt = """
               根据合同内容大模型进行总结，生成100字的总结摘要信息
               """

            response = await (await get_llm_by_config(False, False)).ainvoke(
                input=[SystemMessage(content=prompt), HumanMessage(content=content)]
            )

            return response.content

        except Exception as e:
            logger.error(f"生成文档摘要失败: {e}")
            return "生成文档摘要失败"

    @classmethod
    async def add_user_document_review_list(cls, db: AsyncSession, model: AddAppUserDocumentReviewListModel,
                                            user_id: str):
        try:
            result = await AppDocumentDao.add_user_document_review_list(db, model, user_id)
            await db.commit()
            return result
        except Exception as e:
            logger.exception(f"添加用户文档审查清单失败:model,{model}", e)
            await db.rollback()
            raise e

    @classmethod
    async def update_user_document_review_list(cls, db: AsyncSession, model: UpdateUserAppDocumentReviewListModel,
                                               user_id: str):
        try:
            result = await AppDocumentDao.update_user_document_review_list(db, model, user_id)
            await db.commit()
            return result
        except Exception as e:
            logger.exception(f"更新用户文档审查清单失败:model,{model}", e)
            await db.rollback()
            raise e

    @classmethod
    async def delete_user_document_review_list(cls, db: AsyncSession, model: DeleteUserAppDocumentReviewListModel,
                                               user_id: str):
        try:
            result = await AppDocumentDao.delete_user_document_review_list(db, model, user_id)
            await db.commit()
            return result
        except Exception as e:
            logger.exception(f"删除用户文档审查清单失败:model,{model}", e)
            await db.rollback()
            raise e

    @classmethod
    async def query_user_review_list(cls, db: AsyncSession, model: AppUserDocumentReviewQueryModel, user_id: str,
                                     is_page: bool = True):
        return await AppDocumentDao.query_user_review_list(db, model, user_id, is_page)

    @classmethod
    async def add_user_verification_rules(cls, db: AsyncSession, model: AddUserAppDocumentVerificationRulesModel,
                                          user_id: str):
        try:
            result = await AppDocumentDao.add_user_verification_rules(db, model, user_id)
            await db.commit()
            return result
        except Exception as e:
            logger.exception(f"添加用户文档审核规则失败:model,{model}", e)
            await db.rollback()
            raise e

    @classmethod
    async def update_user_verification_rules(cls, db: AsyncSession, model: UpdateUserAppDocumentVerificationRulesModel,
                                             user_id: str):
        try:
            result = await AppDocumentDao.update_user_verification_rules(db, model, user_id)
            await db.commit()
            return result
        except Exception as e:
            logger.exception(f"更新用户文档审核规则失败:model,{model}", e)
            await db.rollback()
            raise e

    @classmethod
    async def delete_user_verification_rules(cls, db: AsyncSession, model: DeleteUserAppDocumentVerificationRulesModel,
                                             user_id: str):
        try:
            result = await AppDocumentDao.delete_user_verification_rules(db, model, user_id)
            await db.commit()
            return result
        except Exception as e:
            logger.exception(f"删除用户文档审核规则失败:model,{model}", e)
            await db.rollback()
            raise e

    @classmethod
    async def query_sys_user_risk_list_by_type(cls, db: AsyncSession,
                                               model: AppDocumentSysUserVerificationRulesQueryByTypeModel,
                                               user_id: str):
        return await AppDocumentDao.query_sys_user_risk_list_by_type(db, model, user_id)

    @classmethod
    async def get_user_document_rules_name_list(cls, db: AsyncSession, user_id: str):

        return await AppDocumentDao.get_user_document_rules_name_list(db, user_id)

    @classmethod
    async def get_document_risk_list_macth(cls, db: AsyncSession, user_id: str, model: DocumentRiskListMacthModel):
        try:
            if model.risk_list_id:
                risk_data = await AppDocumentDao.get_user_sys_risks_by_review_list(db, user_id, model.risk_list_id)
                all_risks = (
                        risk_data.get("review_content", {}).get("risks", []) +
                        risk_data.get("user_review_content", {}).get("risks", [])
                )
                if not all_risks:
                    return "当前选择的审查清单与合同类型不匹配"

                type_prompt = await get_prompt("review.panduan",
                                               all_risks=all_risks)
                response = await (await get_llm_by_config(False, False)).ainvoke(
                    input=[SystemMessage(content=type_prompt), HumanMessage(content=model.content)])

                return response.content
            else:
                return "用户选择默认审查清单,可继续执行"
        except Exception as e:
            return "当前选择的审查清单与合同类型不匹配"

    @classmethod
    async def create_fy_review(cls, db: AsyncSession, user_id, **kwargs) -> AppFyopenDocumentReviewRules | None:
        fy_review = await AppDocumentDao.create_fy_review(db, user_id=user_id, **kwargs)
        i = fy_review.id
        await db.commit()
        return await cls.get_review_by_id(db, i)

    @classmethod
    async def update_fy_review_rules(
            cls,
            query_db: AsyncSession,
            task_id: str,
            **kwargs
    ) -> None:
        """更新法研审查文档"""
        fy_document = await AppDocumentDao.get_fy_review_by_task_id(query_db, task_id)
        AssertUtil.true_service(fy_document, "未找到对应的法研文档")
        if fy_document:
            fy_document.update_time = datetime.now()
            if kwargs.get("fy_risks"):
                fy_document.fy_risks = kwargs.get("fy_risks")
            if kwargs.get("status"):
                fy_document.status = kwargs.get("status")
            if kwargs.get("progress"):
                fy_document.progress = kwargs.get("progress")
        await query_db.commit()
        return await AppDocumentDao.get_fy_review_by_task_id(query_db, task_id)

    @classmethod
    async def post_fy_review_res(cls, db: AsyncSession, fy_review_obj):
        logger.info(f"-----------开始获取法研文档审核结果--------------")
        fy_open_apply_util = FyOpenApplyUtil()
        fy_review_res = fy_open_apply_util._execute_apply(obj=fy_review_obj,
                                                         url="/354347/contract/check/hgrag_getData")
        if fy_review_res:
            progress = fy_review_res.get("data").get("progress")
            if str(progress) == "100":
                status = 1
            else:
                status = 0
            review_obj = dict(
                fy_risks=fy_review_res.get("data").get("results"),
                status=status,
                progress=str(progress)
            )
            fy_result = await cls.update_fy_review_rules(db, task_id=fy_review_obj.get("task_id"), **review_obj)

            return fy_result

# 封装定时任务
async def delayed_task(fy_review_obj, delay_seconds):
    await asyncio.sleep(delay_seconds)
    try:
        async with AsyncSessionLocal() as db:
            await AppDocumentService.post_fy_review_res(db, fy_review_obj)
    except Exception as e:
        logger.error(f"-----------法研定时任务失败--------------")
        logger.exception(e)


class AppDocumentCompareDao:

    @classmethod
    async def create(cls, db: AsyncSession, **kwargs) -> AppDocumentCompare:
        """
        创建文档对比记录

        Args:
            db: 数据库会话
            kwargs: 包含创建信息的字典
        Returns:
            AppDocumentCompare: 创建的文档对比对象
        """
        if "id" not in kwargs:
            kwargs["id"] = get_uuid()
        if "create_time" not in kwargs:
            kwargs["create_time"] = datetime.now()
        if "update_time" not in kwargs:
            kwargs["update_time"] = datetime.now()
        db_obj = AppDocumentCompare(**kwargs)
        db.add(db_obj)
        await db.flush()
        return db_obj

    @classmethod
    async def update(cls, db: AsyncSession, id: str, **obj_in) -> int:
        """
        更新文档对比记录

        Args:
            db: 数据库会话
            id: 文档对比记录ID
            obj_in: 包含更新信息的字典

        Returns:
            int: 更新的记录数
        """
        if "update_time" not in obj_in:
            obj_in["update_time"] = datetime.now()
        result = await db.execute(
            update(AppDocumentCompare).where(AppDocumentCompare.id == id).values(**obj_in)
        )
        return result.rowcount

    @classmethod
    async def get_by_id(cls, db: AsyncSession, id: str) -> Optional[AppDocumentCompare]:
        """
        根据ID获取文档对比记录

        Args:
            db: 数据库会话
            id: 文档对比记录ID

        Returns:
            Optional[AppDocumentCompare]: 文档对比对象或None
        """
        query = select(AppDocumentCompare).where(AppDocumentCompare.id == id)
        result = await db.execute(query)
        return result.scalars().first()

    @classmethod
    async def get_model_by_id(cls, db: AsyncSession, id: str) -> Optional[dict]:
        """
        根据ID获取文档对比记录及左右文件名

        Args:
            db: 数据库会话
            id: 文档对比记录ID

        Returns:
            Optional[dict]: 包含文档对比信息及左右文件名的字典
        """
        # 为两个AppFile表连接分别创建别名
        left_file_alias = aliased(AppFile)
        right_file_alias = aliased(AppFile)
        
        query = select(
            AppDocumentCompare,
            left_file_alias.file_name.label('left_file_name'),
            right_file_alias.file_name.label('right_file_name')
        ).join(
            left_file_alias, left_file_alias.id == AppDocumentCompare.left_file_id, isouter=True
        ).join(
            right_file_alias, right_file_alias.id == AppDocumentCompare.right_file_id, isouter=True
        ).where(AppDocumentCompare.id == id)
        
        result = await db.execute(query)
        row = result.fetchone()
        
        if row:
            compare_record = row[0]
            left_file_name = row[1] 
            right_file_name = row[2]
            
            # 构造返回的字典
            result_dict = {
                **compare_record.__dict__,
                'left_file_name': left_file_name,
                'right_file_name': right_file_name
            }
            
            # 移除SQLAlchemy实例状态
            if '_sa_instance_state' in result_dict:
                del result_dict['_sa_instance_state']
                
            return result_dict
            
        return None

    @classmethod
    async def delete(cls, db: AsyncSession, id: str) -> int:
        """
        删除文档对比记录

        Args:
            db: 数据库会话
            id: 文档对比记录ID

        Returns:
            int: 删除的记录数
        """
        result = await db.execute(
            delete(AppDocumentCompare).where(AppDocumentCompare.id == id)
        )
        return result.rowcount

    @classmethod
    async def query(
            cls,
            db: AsyncSession,
            model: AppDocumentCompareQueryModel,
            is_page:bool=True
    ) -> List[AppDocumentCompareModel] | PageRespModel[AppDocumentCompareModel]:
        """
        获取文档对比记录列表

        Args:
            db: 数据库会话
            model: 查询参数字典
            is_page: 是否分页
        Returns:
            List[AppDocumentCompare]: 文档对比对象列表
        """
        left_file_alias = aliased(AppFile)
        right_file_alias = aliased(AppFile)
        query = select(
            AppDocumentCompare,
            left_file_alias.file_name.label('left_file_name'),
            right_file_alias.file_name.label('right_file_name')
        ).join(
            left_file_alias, left_file_alias.id == AppDocumentCompare.left_file_id, isouter=True
        ).join(
            right_file_alias, right_file_alias.id == AppDocumentCompare.right_file_id, isouter=True
        ).where(
            AppDocumentCompare.user_id == model.user_id if model.user_id else True,
            AppDocumentCompare.status == model.status if model.status is not None else True,
            AppDocumentCompare.id == model.id if model.id else True,
        ).order_by(
            AppDocumentCompare.create_time.desc()
        )
        def row_callback(row):
            return [AppDocumentCompareModel.model_construct(**x[0].__dict__,left_file_name=x[1],right_file_name=x[2]) for x in row]
        return await PageUtil.paginate(db,query,model.page_num,model.page_size,is_page,row_callback=row_callback)


class AppDocumentCompareService:
    @classmethod
    async def create(cls, db: AsyncSession, file1: str, file2: str, user_id: str,**kwargs) -> AppDocumentCompare:
        entity= await AppDocumentCompareDao.create(db, left_file_id=file1, right_file_id=file2, user_id=user_id,status=0,**kwargs)
        await db.commit()
        await db.refresh(entity)
        return entity

    @classmethod
    async def update(cls, db: AsyncSession, id: str, **kwargs) -> None:
        await AppDocumentCompareDao.update(db, id, **kwargs)
        await db.commit()

    @classmethod
    async def get_by_id(cls, db: AsyncSession, id: str) -> AppDocumentCompare:
        return await AppDocumentCompareDao.get_by_id(db, id)

    @classmethod
    async def get_model_by_id(cls,db:AsyncSession,id:str)-> AppDocumentCompareModel|None:
        entity=await AppDocumentCompareDao.get_model_by_id(db,id)
        if entity:
            return AppDocumentCompareModel.model_construct(**entity)
        return None

    @classmethod
    async def query(
            cls,db:AsyncSession,model:AppDocumentCompareQueryModel,is_page:bool=True
                    )-> List[AppDocumentCompareModel] | PageRespModel[AppDocumentCompareModel]:
        return await AppDocumentCompareDao.query(db,model,is_page)
    @classmethod
    async def delete(cls, db: AsyncSession, id: str) -> None:
        await AppDocumentCompareDao.delete(db, id)
        await db.commit()

    @classmethod
    async def compare_task(cls,emit_progress,file_id1:str,file_id2:str,user_id:str):
        async with AsyncSessionLocal() as db:
            await cls.compare(db,emit_progress,file_id1,file_id2,user_id)
    @classmethod
    async def compare(cls,db: AsyncSession,emit_progress,file_id1:str,file_id2:str,user_id:str):
        task_id = get_uuid()
        try:
            asyncio.create_task(emit_progress(message="创建任务中",  start=0, stop=10, data={"task_id": task_id}))
            await AppDocumentCompareService.create(db, file_id1, file_id2, user_id, id=task_id)
            file1 = await AppFileService.get_by_userId_fileId(db, file_id1, user_id)
            AssertUtil.true_service(file1, "文件不存在")
            file_name = file1.file_name
            await check_ext(file_name)
            content = await CommonService.download_oss(file1.file_path)
            parse_text1 = await parse_md(file_name, content)
            await AppDocumentCompareService.update(db, task_id, left_content=parse_text1, status=1)
            asyncio.create_task(emit_progress(message="开始解析文件内容",  start=10, stop=30, data={"task_id": task_id}))
            file2 = await AppFileService.get_by_userId_fileId(db, file_id2, user_id)
            AssertUtil.true_service(file2, "文件不存在")
            file_name = file2.file_name
            await check_ext(file_name)
            content = await CommonService.download_oss(file2.file_path)
            parse_text2 = await parse_md(file_name, content)
            await AppDocumentCompareService.update(db, task_id, right_content=parse_text2)
            asyncio.create_task(emit_progress(message="对比中", start=30, stop=100, data={"task_id": task_id}))
            result_str, result_info = await diff_context(parse_text1, parse_text2)
            result = [r for r in result_info if r["type"] != 0]
            await AppDocumentCompareService.update(db, task_id, compare_result=result)
            if  result:
                ai_results = await llm_compare(result_str)
                ai_results = ai_results.model_dump()
            else:
                ai_results ={"summary":"无","differences":[]}
            await AppDocumentCompareService.update(db, task_id, ai_compare_result=ai_results, status=2)
            await emit_progress(message="完成", start=100, data={'ai_result': ai_results, "result": result, "task_id": task_id})
        except Exception as e:
            logger.exception(f"文件对比失败: {str(e)}")
            await emit_progress(message="对比失败",  start=100, data={"error": str(e)})
            await AppDocumentCompareService.update(db, task_id, status=-1)