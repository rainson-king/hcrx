import json
import os


from config.env import RagflowConfig
from ragflow_sdk import RAGFlow, DataSet

from exceptions.exception import ServiceException
from module_app.entity.do.app_session_do import AppChatSession
from module_app.service.app_file_service import AppFileService
from utils.common_util import get_uuid, get_redis_config
from fastapi import APIRouter, Depends, Query, Body, File, UploadFile, Form, Path, Request
from module_app.entity.do.app_ragflow_do import AppRagflowKnowledgeBase
from sqlalchemy.ext.asyncio import AsyncSession
from utils.common_util import parse_lines, AssertUtil
from utils.log_util import logger
from sqlalchemy import select, text, literal, union_all, and_, func, or_, String, exists, case, false, cast, String
from datetime import datetime
from typing import Any, AsyncGenerator, Union, Sequence
import asyncio
import requests
from ragflow_sdk import Chat

from utils.page_util import PageResponseModel, PageUtil

rag_object = RAGFlow(api_key=RagflowConfig.API_KEY, base_url=RagflowConfig.BASE_URL)


class RagflowDatasetUtils:
    """
    Ragflow知识库工具列
    """

    @classmethod
    async def get_dataset_config(cls):
        """
        获取知识库配置
        """
        dataset_config = await get_redis_config('ragflow:dataset:config')
        if dataset_config:
            return json.loads(dataset_config)
        else:
            return None

    @classmethod
    async def create_dataset(cls, db: AsyncSession, user_id: str):
        """
        创建知识库
        """
        dataset_res_obj = {}
        kb_type = "naive"
        kb_name = f"{user_id}_default"
        # parser_config = DataSet.ParserConfig(
        #     rag_object,  # 需要传入 rag 实例
        #     {
        #         "layout_recognize": "DeepDOC",
        #         "chunk_token_num": 128,
        #         "delimiter": "\n",
        #         "auto_keywords": 0,
        #         "auto_questions": 0,
        #         "html4excel": False,
        #         "raptor": {"use_raptor": False},
        #         "graphrag": {"use_graphrag": False}
        #     }
        # )
        parser_config = {"layout_recognize": "DeepDOC", "chunk_token_num": 300, "delimiter": "\n", "auto_keywords": 0,
                         "auto_questions": 0, "html4excel": False, "raptor": {"use_raptor": False},
                         "graphrag": {"use_graphrag": False}}
        url = f"{RagflowConfig.BASE_URL}/api/v1/datasets"
        headers = {
            "Authorization": f"Bearer {RagflowConfig.API_KEY}",
            "Content-Type": "application/json"
        }
        data = dict(
            name=kb_name,
            chunk_method=kb_type,
            embedding_model=RagflowConfig.EMBEDDING_MODEL,
            # parser_config=parser_config
        )

        try:
            dataset_res = requests.post(url, headers=headers, json=data, timeout=30)
            dataset_res.raise_for_status()
            result = json.loads(dataset_res.text).get("data")
            rag_session_id = result.get("id")
            if not rag_session_id:
                raise ValueError("RAGFlow创建知识库失败")
        except Exception as e:
            logger.error(f"RAGFlow知识库创建失败: {str(e)}")
            raise RuntimeError(f"RAGFlow知识库创建失败: {str(e)}") from e
        # dataset_res = rag_object.create_dataset(
        #     name=kb_name,
        #     chunk_method=kb_type,
        #     embedding_model=RagflowConfig.EMBEDDING_MODEL,
        #     parser_config=parser_config
        # )

        update_url = f"{RagflowConfig.BASE_URL}/api/v1/datasets/{result.get('id')}"
        update_data = {
            "parser_config": parser_config
        }
        dataset_res = requests.put(update_url, headers=headers, json=update_data, timeout=30)

        # 解析API响应
        if dataset_res:
            dataset_res_obj = {
                "name": result.get('name'),
                "id": result.get('id'),
                "chunk_method": result.get('chunk_method')
            }

        return dataset_res_obj

    @classmethod
    async def delete_dataset(self, dataset_ids: list):
        """
        删除知识库
        """
        dataset = rag_object.delete_datasets(dataset_ids)
        return dataset

    @classmethod
    async def update_dataset(self, dataset_id, **kwargs):
        """
        更新知识库
        """
        dataset = rag_object.list_datasets(id=dataset_id)
        dataset = dataset[0]
        res = dataset.update(**kwargs)
        return res

    @classmethod
    async def get_datasets_by_id(self, dataset_id):
        """
        获取知识库列表
        """
        datasets = rag_object.list_datasets(id=dataset_id)
        return datasets

    @classmethod
    async def get_datasets_by_name(self, dataset_name):
        """
        获取知识库列表
        """
        datasets = rag_object.list_datasets(name=dataset_name)
        return datasets


class RagflowDocumentUtils:
    """
    Ragflow文档工具列
    """

    @classmethod
    async def upload_document(cls, dataset_id: str, document_name: str, blob: bytes):
        """
        上传文档
        """
        dataset = rag_object.list_datasets(id=dataset_id)[0]
        res = dataset.upload_documents([{"display_name": document_name, "blob": blob}])
        return res

    @classmethod
    async def delete_document(cls, dataset_id: str, document_ids: list):
        """
        删除文档
        """
        dataset = rag_object.list_datasets(id=dataset_id)[0]
        res = dataset.delete_documents(ids=document_ids)
        return res

    @classmethod
    async def update_document(cls, dataset_id: str, document_id: str, update_obj: dict):
        """
        更新文档
        """
        dataset = rag_object.list_datasets(id=dataset_id)[0]
        doc = dataset.list_documents(id=document_id)[0]
        res = doc.update(update_obj)
        return res

    @classmethod
    async def get_document_list(cls, dataset_id: str, page: int, page_size: int, document_id: str | None = None,
                                keywords: str | None = None):
        """
        获取文档
        """
        dataset = rag_object.list_datasets(id=dataset_id)[0]
        documents = dataset.list_documents(page=page, page_size=page_size, id=document_id, keywords=keywords)
        return documents

    @classmethod
    async def get_document_list_by_request(cls, dataset_id: str, page: int, page_size: int,
                                           document_id: str | None = None,
                                           keywords: str | None = None):
        """
        requests获取文档
        """
        url = "%s/api/v1/datasets/%s/documents" % (RagflowConfig.BASE_URL, dataset_id)
        headers = {
            "Authorization": "Bearer %s" % RagflowConfig.API_KEY,
            "Content-Type": "application/json"
        }
        params = {
            "dataset_id": dataset_id,
            "keywords": keywords,
            "page_size": page_size,
            "page": page,
            "id": document_id
        }
        documents = requests.get(url=url, headers=headers, params=params)
        documents.raise_for_status()
        return json.loads(documents.text).get("data")

    @classmethod
    async def parse_document(cls, db: AsyncSession, dataset_id: str, document_id: str):
        """
        解析文档
        """
        dataset = rag_object.list_datasets(id=dataset_id)[0]
        res = dataset.async_parse_documents([document_id])

        return res

    @classmethod
    async def upload_and_parse_document(
            cls,
            db: AsyncSession,
            dataset_id: str,
            document_name: str,
            blob: bytes,
            file_type: str,
            user_id: str
    ) -> dict:
        """
        上传文档并启动异步解析
        """
        # 1. 上传文档
        upload_res = await cls.upload_document(
            dataset_id=dataset_id,
            document_name=document_name,
            blob=blob
        )
        # 2. 获取文档ID
        document_id = upload_res[0].id
        if not document_id:
            logger.error(f"上传文档失败，未返回文档ID: {upload_res}")
            return upload_res

        # 3.非naive类型需要修改文件chunk_mothed
        if file_type != "naive":
            await cls.update_document(
                dataset_id=dataset_id,
                document_id=document_id,
                update_obj={"chunk_method": file_type}
            )

        # 4. 启动异步解析
        logger.info(f"启动文档异步解析并创建聊天助手: {document_id}")
        asyncio.create_task(cls.parse_document(db, dataset_id, document_id))

        return upload_res

    @classmethod
    async def get_document_parse_status(cls, dataset_id: str, document_id: str) -> dict:
        """
        获取文档解析状态
        """
        try:
            dataset = rag_object.list_datasets(id=dataset_id)[0]
            document = dataset.list_documents(id=document_id)[0]
            # document_json = json.loads(document)
            document_doc = document.data.doc

            return {
                "document_id": document_id,
                "progress": document_doc.get('progress'),
                "progress_msg": document.get('progress_msg')
            }
        except Exception as e:
            logger.error(f"获取文档状态失败: {document_id}, 错误: {str(e)}")
            return {
                "status": "error",
                "message": str(e)
            }

    @classmethod
    async def update_document_chunk_method(
            cls,
            db: AsyncSession,
            knowledge_base_id: str,
            document_id: str,
            new_chunk_method: str,
            user_id: str
    ) -> dict:
        """
        更新文档切片方法并重新解析
        :return: 更新后的文档信息
        """
        try:
            # 1. 验证用户权限
            kb = await db.execute(
                select(AppRagflowKnowledgeBase)
                .where(
                    AppRagflowKnowledgeBase.knowledge_base_id == knowledge_base_id,
                    AppRagflowKnowledgeBase.user_id == user_id
                )
            )
            kb = kb.scalars().first()
            if not kb:
                raise PermissionError(f"用户无权访问该知识库: {knowledge_base_id}")

            # 2. 获取文档配置
            dataset_config = await RagflowDatasetUtils.get_dataset_config()
            if new_chunk_method not in dataset_config.get("chunk_method", []):
                raise ValueError(f"无效的切片方法: {new_chunk_method}")

            # 3. 更新文档切片方法
            await cls.update_document(
                dataset_id=knowledge_base_id,
                document_id=document_id,
                update_obj={"chunk_method": new_chunk_method}
            )

            # 4. 启动异步解析
            asyncio.create_task(cls.parse_document(db, knowledge_base_id, document_id))

            # 5. 获取更新后的文档信息
            document_info = await cls.get_document_list(
                dataset_id=knowledge_base_id,
                page=1,
                page_size=1,
                document_id=document_id
            )

            if not document_info:
                raise RuntimeError(f"获取文档信息失败: {document_id}")

            return {
                "document_id": document_id,
                "chunk_method": new_chunk_method,
                "status": "重新解析已启动"
            }

        except Exception as e:
            logger.error(f"更新文档切片方法失败: {str(e)}")
            raise RuntimeError(f"更新文档切片方法失败: {str(e)}") from e


class BackendDatasetUtils:
    """
     Backend知识库工具列
    """

    def __init__(self):
        self.rag_flow_dataset_utils = RagflowDatasetUtils()

    @classmethod
    async def bd_create_dataset(
            cls,
            db: AsyncSession,
            user_id: str,
            dataset_info: dict,
    ) -> AppRagflowKnowledgeBase:
        """
        将单个知识库保存到数据库
        dataset_info格式: {"name": "user123_naive", "id": "kb-123"}
        """
        knowledge_base = AppRagflowKnowledgeBase(
            id=get_uuid(),
            name=dataset_info["name"],
            knowledge_base_id=dataset_info["id"],
            user_id=user_id,
            chunk_method=dataset_info["chunk_method"],
            create_time=datetime.now(),
            update_time=datetime.now()
        )
        db.add(knowledge_base)
        await db.commit()
        await db.refresh(knowledge_base)
        return knowledge_base

    @classmethod
    async def bd_update_bd_dataset_chat_id(
            cls,
            db: AsyncSession,
            knowledge_base_id: str,
            user_id: str,
            chat_id: str
    ) -> AppRagflowKnowledgeBase:
        """
        更新知识库记录
        """
        try:
            # 1. 获取知识库记录
            result = await db.execute(
                select(AppRagflowKnowledgeBase)
                .where(
                    AppRagflowKnowledgeBase.knowledge_base_id == knowledge_base_id,
                    AppRagflowKnowledgeBase.user_id == user_id
                )
            )
            knowledge_base = result.scalars().first()

            if not knowledge_base:
                raise ValueError(f"知识库不存在或无权访问: {knowledge_base_id}")

            # 2. 更新聊天助手ID
            knowledge_base.chat_id = chat_id
            knowledge_base.update_time = datetime.now()

            # 5. 提交更改
            await db.commit()
            await db.refresh(knowledge_base)

            return knowledge_base

        except Exception as e:
            logger.error(f"更新知识库失败: {str(e)}")
            await db.rollback()
            raise RuntimeError(f"更新知识库失败: {str(e)}") from e

    @classmethod
    async def get_dataset_by_knowledge_id(cls, db: AsyncSession, knowledge_base_id) -> AppRagflowKnowledgeBase | None:
        result = await db.execute(
            select(AppRagflowKnowledgeBase)
            .where(AppRagflowKnowledgeBase.knowledge_base_id == knowledge_base_id)
        )
        return result.scalars().first()

    @classmethod
    async def bd_delete_dataset(cls, db: AsyncSession, knowledge_base_id: str) -> AppRagflowKnowledgeBase | None:
        result = await db.execute(
            select(AppRagflowKnowledgeBase).where(AppRagflowKnowledgeBase.knowledge_base_id == knowledge_base_id)
        )
        knowledge_base = result.scalars().first()
        AssertUtil.true_service(knowledge_base, "知识库不存在")
        await RagflowDatasetUtils.delete_dataset([knowledge_base.knowledge_base_id])
        await db.delete(knowledge_base)
        await db.commit()
        return True

    @classmethod
    async def bd_update_dataset(cls, db: AsyncSession, knowledge_base_id: str,
                                name: str) -> AppRagflowKnowledgeBase | None:
        result = await db.execute(
            select(AppRagflowKnowledgeBase).where(AppRagflowKnowledgeBase.knowledge_base_id == knowledge_base_id)
        )
        knowledge_base = result.scalars().first()
        AssertUtil.true_service(knowledge_base, "知识库不存在")
        try:
            await RagflowDatasetUtils.update_dataset(dataset_id=knowledge_base.knowledge_base_id)
            knowledge_base.update_time = datetime.now()
            knowledge_base.name = name
        except Exception as e:
            logger.exception(f"ragflow update dataset failed: {str(e)}")
            raise RuntimeError(f"ragflow update dataset failed: {str(e)}") from e
        await db.commit()

        return await cls.get_dataset_by_knowledge_id(db, knowledge_base_id)

    @classmethod
    async def bd_get_dataset_list(cls, db: AsyncSession, page: int, page_size: int) -> list[AppRagflowKnowledgeBase]:
        """
        获取知识库列表
        """
        result = await db.execute(
            select(AppRagflowKnowledgeBase)
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        return result.scalars().all()


class BackendDocumentUtils:
    """
     Backend文档工具列
    """

    def __init__(self):
        self.rag_flow_document_utils = RagflowDocumentUtils()
        self.rag_flow_dataset_utils = RagflowDatasetUtils()
        self.backend_dataset_utils = BackendDatasetUtils()

    @classmethod
    async def bd_upload_document(
            cls,
            db: AsyncSession,
            user_id: str,
            document_name: str,
            blob: bytes,
            file_type: str,
            knowledge_base_id: str = None
    ) -> dict:
        # 定义所有需要的知识库类型和默认类型
        # DEFAULT_KB_TYPE = "naive"
        dataset_config = await RagflowDatasetUtils.get_dataset_config()
        if file_type not in dataset_config["chunk_method"]:
            raise ValueError(f"无效的文件类型: {file_type}")

        # 1. 未指定知识库ID时，使用默认naive知识库
        if not knowledge_base_id:
            # 查询用户默认知识库（naive类型）
            default_kb_name = f"{user_id}_default"
            result = await db.execute(
                select(AppRagflowKnowledgeBase)
                .where(
                    AppRagflowKnowledgeBase.user_id == user_id,
                    AppRagflowKnowledgeBase.name == default_kb_name
                )
            )
            user_kb = result.scalars().first()

            # 2. 无默认知识库时创建知识库
            if not user_kb:
                # 创建默认知识库
                dataset_obj = await RagflowDatasetUtils.create_dataset(db, user_id=user_id)
                # # 创建聊天助手
                # chat_name = f"{user_id}_chat"
                # chat_obj = await RagflowChatUtils.create_ragflow_chat(dataset_id=knowledge_base_id, chat_name=chat_name)

                # 保存知识库到数据库
                await BackendDatasetUtils.bd_create_dataset(db, user_id, dataset_obj)

                knowledge_base_id = dataset_obj["id"]
            else:
                knowledge_base_id = user_kb.knowledge_base_id

        # 3. 验证知识库有效性
        datasets = await RagflowDatasetUtils.get_datasets_by_id(knowledge_base_id)
        AssertUtil.true_service(datasets and len(datasets) > 0,
                                f"知识库不存在: {knowledge_base_id}")

        # 4. 确保上传到默认知识库
        target_dataset = datasets[0]
        if not target_dataset.name.endswith(f"_default"):
            # 获取正确的默认知识库ID
            default_kb_name = f"{user_id}_default"
            result = await db.execute(
                select(AppRagflowKnowledgeBase)
                .where(AppRagflowKnowledgeBase.name == default_kb_name)
            )
            default_kb = result.scalars().first()
            AssertUtil.true_service(default_kb, "默认知识库不存在")

            logger.warning(f"文件将被重定向到默认naive知识库，当前知识库类型: {target_dataset['name']}")
            knowledge_base_id = default_kb.knowledge_base_id

        # 5. 获取当前知识库下所有文件
        status_list = await cls.bd_get_documents_status(
            db=db,
            knowledge_base_id=knowledge_base_id,
            page=1,
            page_size=10000000,
        )
        if status_list:
            progress_list = []
            for doc in status_list.get("status_obj"):
                progress_list.append(doc.get("progress"))
            count = sum(0 < x < 1 for x in progress_list)
            if count >= 5:
                raise ServiceException(message='解析数量已超上限，请稍后再试。')

        # 6. 上传文档并启动异步解析
        return await RagflowDocumentUtils.upload_and_parse_document(
            db,
            dataset_id=knowledge_base_id,
            document_name=document_name,
            blob=blob,
            file_type=file_type,
            user_id=user_id
        )

    @classmethod
    async def bd_delete_document(
            self,
            db: AsyncSession,
            knowledge_base_id: str,
            document_ids: list[str]
    ) -> bool:
        """
        删除知识库中的文档
        1. 验证知识库是否存在
        2. 删除指定文档
        """
        # 1. 验证知识库有效性
        ragflow_dataset = await RagflowDatasetUtils.get_datasets_by_id(knowledge_base_id)
        AssertUtil.true_service(ragflow_dataset, f"知识库不存在: {knowledge_base_id}")

        # 2. 执行文档删除
        try:
            delete_res = await RagflowDocumentUtils.delete_document(
                dataset_id=knowledge_base_id,
                document_ids=document_ids
            )
            return delete_res
        except Exception as e:
            logger.exception(f"删除文档失败: {str(e)}")
            raise RuntimeError(f"删除文档失败: {str(e)}") from e

    @classmethod
    async def bd_get_document_list(
            self,
            knowledge_base_id: str,
            page: int = 1,
            page_size: int = 10,
            document_id: str | None = None,
            keywords: str | None = None
    ) -> dict:
        """
        获取知识库下的文档列表
        1. 验证知识库是否存在
        2. 查询文档列表
        """
        # 1. 验证知识库有效性
        ragflow_dataset = await self.rag_flow_dataset_utils.get_datasets_by_id(knowledge_base_id)
        AssertUtil.true_service(ragflow_dataset, f"知识库不存在: {knowledge_base_id}")

        # 2. 获取文档列表
        try:
            document_list = await self.rag_flow_document_utils.get_document_list(
                dataset_id=knowledge_base_id,
                page=page,
                page_size=page_size,
                document_id=document_id,
                keywords=keywords
            )
            return document_list
        except Exception as e:
            logger.exception(f"获取文档列表失败: {str(e)}")
            raise RuntimeError(f"获取文档列表失败: {str(e)}") from e

    @classmethod
    async def bd_update_document(
            cls,
            knowledge_base_id: str,
            document_id: str,
            update_obj: dict
    ) -> bool:
        """
        更新文档信息
        :param knowledge_base_id: 知识库ID
        :param document_id: 文档ID
        :param update_obj: 更新内容字典，如 {"document_name": "新名称"}
        """
        # 1. 验证知识库有效性
        datasets = await RagflowDatasetUtils.get_datasets_by_id(knowledge_base_id)
        AssertUtil.true_service(datasets and len(datasets) > 0,
                                f"知识库不存在: {knowledge_base_id}")

        # 2. 验证文档存在
        document_list = await RagflowDocumentUtils.get_document_list(
            dataset_id=knowledge_base_id,
            page=1,
            page_size=1,
            document_id=document_id
        )
        AssertUtil.true_service(document_list and len(document_list) > 0,
                                f"文档不存在: {document_id}")

        # 3. 执行更新
        return await RagflowDocumentUtils.update_document(
            dataset_id=knowledge_base_id,
            document_id=document_id,
            update_obj=update_obj
        )

    @classmethod
    async def bd_get_document_status(
            cls,
            db: AsyncSession,
            knowledge_base_id: str,
            document_id: str = None,
    ) -> dict:
        """
        获取单个文档解析状态
        """
        # 1. 验证知识库有效性
        dataset_info = await RagflowDatasetUtils.get_datasets_by_id(knowledge_base_id)
        if not dataset_info:
            return {"error": "知识库不存在"}

        # 2. 获取文档状态
        # status_obj = await RagflowDocumentUtils.get_document_list(
        #     dataset_id=knowledge_base_id,
        #     page=1,
        #     page_size=1,
        #     document_id=document_id
        # )
        status_obj = await RagflowDocumentUtils.get_document_list_by_request(
            dataset_id=knowledge_base_id,
            page=1,
            page_size=1,
            document_id=document_id
        )
        # 3. 构建状态信息
        status_info = {
            "document_id": status_obj.get("docs")[0].get("id"),
            "document_name": status_obj.get("docs")[0].get("name"),
            "progress": status_obj.get("docs")[0].get("progress") if status_obj.get("docs")[0].get(
                "progress") != -1 else 0,
            "size": status_obj.get("docs")[0].get("size"),
            "run": status_obj.get("docs")[0].get("run"),
            "progress_msg": status_obj.get("docs")[0].get("progress_msg"),
            "parse_type": status_obj.get("docs")[0].get("chunk_method"),
            "create_time": status_obj.get("docs")[0].get("create_time"),
            "url": "%s/api/v1/datasets/%s/documents/%s" % (RagflowConfig.RAGFLOW_FILE_URL,
                                                           knowledge_base_id,
                                                           status_obj.get("docs")[0].get("id")),
        }

        # return status_info
        return {
            "page": 1,
            "page_size": 1,
            "status_obj": status_info
        }

    @classmethod
    async def bd_get_documents_status(
            cls,
            db: AsyncSession,
            knowledge_base_id: str,
            page: int = 1,
            page_size: int = 10,
    ) -> dict:
        """
        获取知识库下所有文档状态（分页）
        """
        # 1. 验证知识库有效性
        dataset_info = await RagflowDatasetUtils.get_datasets_by_id(knowledge_base_id)
        if not dataset_info:
            return {"error": "知识库不存在"}

        documents = await RagflowDocumentUtils.get_document_list_by_request(
            dataset_id=knowledge_base_id,
            page=page,
            page_size=page_size
        )

        # 4. 构建状态信息
        status_list = []
        for doc in documents.get("docs"):
            status_info = {
                "document_id": doc.get("id"),
                "document_name": doc.get("name"),
                "progress": doc.get("progress") if doc.get("progress") != -1 else 0,
                "size": doc.get("size"),
                "run": doc.get("run"),
                "progress_msg": doc.get("progress_msg"),
                "parse_type": doc.get("chunk_method"),
                "create_time": doc.get("create_time"),
                "url": "%s/api/v1/datasets/%s/documents/%s" % (RagflowConfig.RAGFLOW_FILE_URL,
                                                               knowledge_base_id,
                                                               doc.get("id")),
            }
            status_list.append(status_info)

        return {
            "total": documents.get("total"),
            "page": page,
            "page_size": page_size,
            "status_obj": status_list
        }

    @classmethod
    async def handle_file_upload_post_processing(
            cls,
            db: AsyncSession,
            file_id: str,
            file_name: str,
            content: bytes,
            user_id: str,
            knowledge_base_id: str
    ):
        """
        处理文件上传后的后处理任务,上传到后台的文件来存储这个文件id,方便对话之间上传文档进行文档阅读和审查操作时直接获取当前的文档进行一系列操作。

        :param db: 数据库会话
        :param file_id: 文件ID
        :param file_name: 文件名
        :param content: 文件内容（二进制）
        :param user_id: 用户ID
        :param knowledge_base_id: 知识库ID
        """
        status_obj = await RagflowDocumentUtils.get_document_list_by_request(
            dataset_id=knowledge_base_id,
            page=1,
            page_size=1,
            document_id=file_id
        )
        if status_obj:
            asyncio.create_task(
                AppFileService.file_upload(
                    query_db=db,
                    file_id=file_id,
                    file_name=file_name,
                    content=content,
                    user_id=user_id,
                    is_app=True
                )
            )


class RagflowChatUtils:
    """
    聊天工具类
    """

    # @classmethod
    # async def create_ragflow_chat(
    #         cls,
    #         dataset_id: str,
    #         chat_name: str
    # ):
    #     prompt = Chat.Prompt(
    #         rag_object,  # 需要传入 rag 实例
    #         {
    #                     "similarity_threshold" : 0.2,
    #                     "keywords_similarity_weight" : 0.3,
    #                     "top_n" : 8,
    #                     "variables" : [{"key": "knowledge", "optional": True}],
    #                     "rerank_model" : "",
    #                     "empty_response" : None,
    #                     "opener" : "你好, 今天我能为你提供什么帮助？",
    #                     "show_quote" : True,
    #                     "prompt" : (
    #                         "你是一个智能助手，请总结知识库的内容来回答问题，请列举知识库中的数据详细回答。当所有知识库内容都与问题无关时，"
    #                         "你的回答必须包括“知识库中未找到您要的答案！”这句话。回答需要考虑聊天历史。用户用什么语言问， "
    #                         "助理就需要用什么语言回答问题，例如：用户用简体中文问，那么助理就需要用简体中文回答问题。"
    #                         "你还可以帮用户生成思维导图和流程图，生成的数据符合mermaid的格式。"
    #                         "\n以下是知识库：\n{knowledge}\n以上是知识库。"
    #                     )
    #                 }
    #     )
    #     llm = Chat.LLM(
    #         rag_object,
    #         {
    #             "model_name": None,
    #             "temperature": None,
    #             "top_p": None,
    #             "presence_penalty": None,
    #             "frequency_penalty": None,
    #             "max_tokens": None,
    #         },
    #     )
    #     assistant = rag_object.create_chat(name=chat_name, dataset_ids=[dataset_id], llm=llm, prompt=prompt)
    #     return assistant

    @classmethod
    async def create_ragflow_chat(
            cls,
            dataset_id: str,
            chat_name: str
    ):
        url = f"{RagflowConfig.BASE_URL}/api/v1/dialog/set"
        headers = {
            "Authorization": f"Bearer {RagflowConfig.API_KEY}",
            "Content-Type": "application/json"
        }
        data = {
            "name": chat_name,
            "icon": "",
            "language": "English",
            "prompt_config": {
                "empty_response": "",
                "prologue": "你好！ 我是你的助理，有什么可以帮到你的吗？",
                "quote": True,
                "keyword": False,
                "tts": False,
                "system": "你是一个智能助手，请总结知识库的内容来回答问题，请列举知识库中的数据详细回答。当所有知识库内容都与问题无关时，"
                          "你的回答必须包括“知识库中未找到您要的答案！”这句话。回答需要考虑聊天历史。用户用什么语言问， "
                          "助理就需要用什么语言回答问题，例如：用户用简体中文问，那么助理就需要用简体中文回答问题。"
                          "你还可以帮用户生成思维导图和流程图，生成的数据必须严格按照mermaid的格式。"
                          "\n以下是知识库：\n{knowledge}\n以上是知识库。",
                "refine_multiturn": False,
                "use_kg": False,
                "reasoning": False,
                "parameters": [
                    {
                        "key": "knowledge",
                        "optional": True
                    }
                ]
            },
            "kb_ids": [dataset_id],
            "llm_id": RagflowConfig.LLM_ID,
            "llm_setting": {},
            "similarity_threshold": 0.2,
            "vector_similarity_weight": 0.3,
            "top_n": 8
        }

        try:
            chat_res = requests.post(url, headers=headers, json=data, timeout=30)
            chat_res.raise_for_status()
            result = json.loads(chat_res.text).get("data")
        except Exception as e:
            raise RuntimeError(f"RAGFlow获取聊天助手失败: {str(e)}") from e
        return result

    @classmethod
    async def update_ragflow_chat(
            cls,
            chat_id: str,
            update_message: dict
    ):
        ragflow_chat = rag_object.list_chats(id=chat_id)[0]
        res = ragflow_chat.update(update_message)
        return res

    @classmethod
    async def delete_ragflow_chat(
            cls,
            db: AsyncSession,
            chat_ids: list
    ):
        rag_object.delete_chats(ids=chat_ids)

    @classmethod
    async def query_ragflow_chats(
            cls,
            user_id: str = None

    ):
        """
        查询 ragflow 聊天助手列表
        """
        if user_id:
            name = f"{user_id}_chat"
            ragflow_chats = rag_object.list_chats(name=name)
        else:
            ragflow_chats = rag_object.list_chats()
        return ragflow_chats


class SessionService:
    """会话服务类"""

    @classmethod
    async def create_ragflow_session(
            cls,
            db: AsyncSession,
            chat_id: str,
            session_name: str,
            user_id: str,
            doc_ids: list[str] = None
    ):
        """
        创建会话
        :param chat_id: 聊天助手ID
        :param session_name: 会话名称
        :param doc_ids: 文档ID列表
        :param user_id: 用户ID
        :return: (会话ID, 本地会话记录)
        """
        # 1. 验证聊天助手存在
        ragflow_chats = rag_object.list_chats(id=chat_id)
        if not ragflow_chats:
            raise ValueError(f"聊天助手不存在: {chat_id}")

        # 2. 创建RAGFlow会话
        url = f"{RagflowConfig.BASE_URL}/api/v1/chats/{chat_id}/sessions"
        headers = {
            "Authorization": f"Bearer {RagflowConfig.API_KEY}",
            "Content-Type": "application/json"
        }
        data = {
            "name": session_name,
            "doc_ids": doc_ids
        }

        try:
            response = requests.post(url, headers=headers, json=data, timeout=30)
            response.raise_for_status()
            result = json.loads(response.text).get("data")
            rag_session_id = result.get("id")
            if not rag_session_id:
                raise ValueError("RAGFlow创建会话失败，未返回session_id")
        except Exception as e:
            logger.error(f"RAGFlow会话创建失败: {str(e)}")
            raise RuntimeError(f"RAGFlow会话创建失败: {str(e)}") from e

        # 3. 创建本地会话记录
        # session_id = get_uuid()
        session_record = AppChatSession(
            id=rag_session_id,
            user_id=user_id,
            agent_id=os.getenv("AGENT_FAWU_ID", ""),
            session_name=session_name,
            type="READ",
            info={
                "doc_ids": doc_ids,
                "rag_session_id": rag_session_id,
                "chat_id": chat_id
            },
            create_time=datetime.now(),
            update_time=datetime.now()
        )

        db.add(session_record)
        await db.commit()
        await db.refresh(session_record)

        return rag_session_id

    # @classmethod
    # async def delete_ragflow_session(cls, db: AsyncSession, chat_id: str, session_ids: list):
    #     """
    #     删除会话
    #     """
    #     assistant = rag_object.list_chats(id=chat_id)
    #     assistant = assistant[0]
    #     res = assistant.delete_sessions(ids=session_ids)
    #     return res

    @classmethod
    async def delete_ragflow_session(
            cls,
            db: AsyncSession,
            chat_id: str,
            rag_session_id: str,
            user_id: str
    ) -> bool:
        """
        删除会话（包括RAGFlow会话和本地会话记录）
        :param chat_id: 聊天助手ID
        :param rag_session_id: RAGFlow会话ID
        :param user_id: 用户ID（用于验证权限）
        :return: 是否成功
        """
        try:
            # 1. 获取聊天助手
            assistant = rag_object.list_chats(id=chat_id)
            if not assistant:
                raise ValueError(f"聊天助手不存在: {chat_id}")

            # 2. 删除RAGFlow会话
            assistant[0].delete_sessions(ids=[rag_session_id])

            # 3. 删除本地会话记录
            result = await db.execute(
                select(AppChatSession)
                .where(
                    AppChatSession.info["rag_session_id"] == rag_session_id,
                    AppChatSession.user_id == user_id
                )
            )
            local_session = result.scalars().first()
            if local_session:
                # 先删除关联的消息
                await db.execute(
                    text("DELETE FROM app_chat_message WHERE session_id = :session_id"),
                    {"session_id": local_session.id}
                )
                # 再删除会话
                await db.delete(local_session)
                await db.commit()

            return True
        except Exception as e:
            logger.error(f"删除会话失败: {str(e)}")
            await db.rollback()
            raise RuntimeError(f"删除会话失败: {str(e)}") from e

    @classmethod
    async def update_ragflow_session(cls, db: AsyncSession, chat_id: str, session_name: str):
        """
        更新会话
        """
        assistant = rag_object.list_chats(id=chat_id)
        assistant = assistant[0]
        res = assistant.update({"name": session_name})
        return res

    @classmethod
    async def query_ragflow_sessions(cls, db: AsyncSession, chat_id: str, page: int = None, page_size: int = None,
                                     session_id: str = None):
        """
        查询会话
        """
        url = f"{RagflowConfig.BASE_URL}/api/v1/chats/{chat_id}/sessions"
        headers = {
            "Authorization": "Bearer %s" % RagflowConfig.API_KEY,
            "Content-Type": "application/json"
        }
        params = {
            "page_size": page_size,
            "page": page,
            "id": session_id
        }
        documents = requests.get(url=url, headers=headers, params=params)
        documents.raise_for_status()
        return json.loads(documents.text).get("data")
        # assistant = rag_object.list_chats(id=chat_id)
        # assistant = assistant[0]
        # if session_id:
        #     res = assistant.list_sessions(id=session_id, page=page, page_size=page_size)
        # else:
        #     res = assistant.list_sessions(page=page, page_size=page_size)
        # return res

    @classmethod
    async def query_ragflow_sessions_by_api(cls, chat_id: str, session_id: str):
        """
        查询会话
        """
        url = f"{RagflowConfig.BASE_URL}/api/v1/conversation/list"
        headers = {
            "Authorization": f"Bearer {RagflowConfig.API_KEY}",
            "Content-Type": "application/json"
        }
        params = {
            "dialog_id": chat_id,
        }
        session_obj = {}
        try:
            session_res = requests.get(url=url, headers=headers, params=params)
            session_res.raise_for_status()
            result = json.loads(session_res.text).get("data")
            if result:
                for i in result:
                    if session_id == i.get("id"):
                        session_obj = i
        except Exception as e:
            raise RuntimeError(f"RAGFlow获取会话失败: {str(e)}") from e
        return session_obj

    # @classmethod
    # async def converse_with_chat_assistant(
    #         cls,
    #         db: AsyncSession,
    #         chat_id: str,
    #         rag_session_id: str,
    #         question: str,
    #         doc_ids: list[str] = None
    # ) -> AsyncGenerator[bytes, None]:
    #     """
    #     与聊天助手交谈（流式输出）- 符合ragflow数据结构格式
    #     :return: 异步生成器，每次 yield 符合SSE格式的字节块
    #     """
    #     try:
    #         # 处理默认值，确保不为None
    #         doc_ids = doc_ids or []
    #
    #         # 将列表转换为逗号分隔的字符串
    #         doc_ids_str = ",".join(doc_ids) if doc_ids else None
    #
    #         # 1. 获取聊天助手
    #         assistant = rag_object.list_chats(id=chat_id)
    #         if not assistant:
    #             error_data = {
    #                 "code": 500,
    #                 "data": {"message": "Chat assistant not found"}
    #             }
    #             yield f"data: {json.dumps(error_data, ensure_ascii=False)}\n\n".encode('utf-8')
    #             return
    #
    #         # 2. 获取会话
    #         session = assistant[0].list_sessions(id=rag_session_id)
    #         if not session:
    #             error_data = {
    #                 "code": 500,
    #                 "data": {"message": "Session not found"}
    #             }
    #             yield f"data: {json.dumps(error_data, ensure_ascii=False)}\n\n".encode('utf-8')
    #             return
    #
    #         # 3. 初始化跟踪变量
    #         last_content = ""
    #         response_id = ""  # 用于记录响应ID
    #
    #         # 4. 开始流式对话
    #         kwargs = {}
    #         if doc_ids_str:
    #             kwargs["doc_ids"] = doc_ids_str
    #         for response in session[0].ask(question, stream=True, **kwargs):
    #             # 提取基础信息
    #             current_content = response.content
    #             response_id = getattr(response, "id", response_id)  # 保留首次获取的ID
    #
    #             # 计算新增内容
    #             if current_content.startswith(last_content):
    #                 new_content = current_content[len(last_content):]
    #             else:
    #                 new_content = current_content  # 内容不连续时直接使用当前内容
    #
    #             # 格式化内容
    #             formatted_content = await cls.format_response(new_content, last_content)
    #             last_content = current_content  # 更新历史内容
    #
    #             # 构建响应数据结构
    #             response_data = {
    #                 "code": 0,
    #                 "data": {
    #                     "answer": formatted_content,  # 字符串形式，不编码
    #                     "reference": getattr(response, "reference", {}),
    #                     "audio_binary": getattr(response, "audio_binary", None),
    #                     "id": response_id,
    #                     "session_id": rag_session_id
    #                 }
    #             }
    #
    #             # 转换为SSE格式并yield
    #             yield f"data: {json.dumps(response_data, ensure_ascii=False)}\n\n".encode('utf-8')
    #
    #         # 发送结束标志
    #         yield b'data: {"code": 0, "data": true}\n\n'
    #
    #     except Exception as e:
    #         logger.error(f"对话失败: {str(e)}")
    #         error_data = {
    #             "code": 500,
    #             "data": {"message": f"对话失败: {str(e)}"}
    #         }
    #         yield f"data: {json.dumps(error_data, ensure_ascii=False)}\n\n".encode('utf-8')

    @classmethod
    async def converse_with_chat_assistant(
            cls,
            db: AsyncSession,
            chat_id: str,
            rag_session_id: str,
            question: str,
            doc_ids: list[str] = None
    ) -> AsyncGenerator[bytes, None]:
        """
        与聊天助手交谈（流式输出）- 符合ragflow数据结构格式
        :return: 异步生成器，每次 yield 符合SSE格式的字节块
        """
        try:
            # 处理默认值，确保不为None
            doc_ids = doc_ids or []

            # 将列表转换为逗号分隔的字符串
            doc_ids_str = ",".join(doc_ids) if doc_ids else None

            # 1. 获取聊天助手
            assistant = rag_object.list_chats(id=chat_id)
            if not assistant:
                error_data = {
                    "code": 500,
                    "data": {"message": "Chat assistant not found"}
                }
                yield f"data: {json.dumps(error_data, ensure_ascii=False)}\n\n".encode('utf-8')
                return

            # 2. 获取会话
            session = assistant[0].list_sessions(id=rag_session_id)
            if not session:
                error_data = {
                    "code": 500,
                    "data": {"message": "Session not found"}
                }
                yield f"data: {json.dumps(error_data, ensure_ascii=False)}\n\n".encode('utf-8')
                return

            # 3. 初始化跟踪变量
            last_content = ""
            response_id = ""  # 用于记录响应ID

            # 4. 开始流式对话
            kwargs = {}
            if doc_ids_str:
                kwargs["doc_ids"] = doc_ids_str
            for response in session[0].ask(question, stream=True, **kwargs):
                # 提取基础信息
                current_content = response.content
                response_id = getattr(response, "id", response_id)  # 保留首次获取的ID

                # # 计算新增内容
                # if current_content.startswith(last_content):
                #     new_content = current_content[len(last_content):]
                # else:
                #     new_content = current_content  # 内容不连续时直接使用当前内容
                #
                # # 直接使用原始内容，不做任何格式化处理 - 这是唯一需要修改的部分
                # last_content = current_content  # 更新历史内容

                # 构建响应数据结构
                response_data = {
                    "code": 0,
                    "data": {
                        "answer": current_content,  # 直接使用原始内容
                        "reference": getattr(response, "reference", {}),
                        "audio_binary": getattr(response, "audio_binary", None),
                        "id": response_id,
                        "session_id": rag_session_id
                    }
                }

                # 转换为SSE格式并yield
                yield f"data: {json.dumps(response_data, ensure_ascii=False)}\n\n".encode('utf-8')

            # 发送结束标志
            yield b'data: {"code": 0, "data": true}\n\n'

        except Exception as e:
            logger.error(f"对话失败: {str(e)}")
            error_data = {
                "code": 500,
                "data": {"message": f"对话失败: {str(e)}"}
            }
            yield f"data: {json.dumps(error_data, ensure_ascii=False)}\n\n".encode('utf-8')

    @classmethod
    async def format_response(cls, new_content: str, previous_content: str) -> str:
        """
        格式化响应内容，添加适当的换行和缩进
        """
        # 添加换行规则：
        # 1. 在句号、问号、感叹号后添加换行
        # 2. 在列表项（•）前添加换行
        # 3. 在"注："前添加换行
        # 4. 在"[知识库 ID="后添加换行

        formatted = new_content

        # 添加句子结束后的换行
        for punct in [".", "。", "?", "？", "!", "！"]:
            if punct in formatted:
                formatted = formatted.replace(punct, punct + "\n")

        # 添加列表项前的换行
        if "•" in formatted and not previous_content.endswith("\n"):
            formatted = "\n" + formatted

        # 添加注释前的换行
        if "注：" in formatted and not previous_content.endswith("\n"):
            formatted = "\n" + formatted

        # 添加知识库引用后的换行
        if "[知识库 ID=" in formatted:
            formatted = formatted.replace("[知识库 ID=", "\n[知识库 ID=")

        return formatted

    @classmethod
    async def create_session(
            cls,
            db: AsyncSession,
            user_id: str,
            chat_id: str,
            session_name: str,
            knowledge_base_id: str,
            doc_ids: list[str] = None
    ) -> dict:
        """
        创建会话完整流程
        """
        # 1. 验证知识库属于用户
        kb = await db.execute(
            select(AppRagflowKnowledgeBase)
            .where(
                AppRagflowKnowledgeBase.knowledge_base_id == knowledge_base_id,
                AppRagflowKnowledgeBase.user_id == user_id
            )
        )
        kb = kb.scalars().first()
        if not kb:
            raise PermissionError("用户无权访问该知识库")

        # 2. 验证文档属于知识库
        document_utils = BackendDocumentUtils()
        if doc_ids:
            for doc_id in doc_ids:
                doc_info = await document_utils.bd_get_document_status(
                    db=db,
                    knowledge_base_id=knowledge_base_id,
                    document_id=doc_id
                )
                if "error" in doc_info or not doc_info:
                    raise ValueError(f"文档不存在或无权访问: {doc_id}")

                # 检查文档是否已解析完成
                if doc_info.get('status_obj').get('progress', 0) < 1:
                    raise ValueError(f"文档未完成解析: {doc_id}")

        # 3. 创建会话
        rag_session_id = await cls.create_ragflow_session(
            db=db,
            chat_id=chat_id,
            session_name=session_name,
            doc_ids=doc_ids,
            user_id=user_id
        )

        return {
            "rag_session_id": rag_session_id,
            "session_name": session_name,
            "doc_ids": doc_ids,
        }
    @classmethod
    async def get_read_sessions_by_doc_ids(
            self,
            db: AsyncSession,
            user_id: str,
            doc_ids: list[str],
            page: int = 1,
            page_size: int = 10
    ):
        """
        获取指定用户下type='READ'且doc_ids匹配的会话记录
        """

        # 处理传入的doc_ids：去重并标准化（转为集合方便比较）
        input_doc_ids = set(doc_ids)
        input_count = len(input_doc_ids)
        logger.debug(f"传入的doc_ids（去重后）: {input_doc_ids}，数量: {input_count}")

        # 1. 先查询符合基础条件的所有记录（不过滤doc_ids，只做基础筛选）
        # 这里不分页，因为需要在应用层过滤后再分页（如果数据量大可优化为分批查询）
        base_query = select(AppChatSession).where(
            AppChatSession.user_id == user_id,
            AppChatSession.type == "READ",
            AppChatSession.is_delete == 0
        )

        # 执行基础查询
        try:
            result = await db.execute(base_query)
            all_sessions = result.scalars().all()
            logger.debug(f"基础条件查询到{len(all_sessions)}条记录，开始过滤doc_ids")
        except Exception as e:
            logger.error(f"基础查询失败: {str(e)}", exc_info=True)
            raise

        # 2. 在应用层过滤出doc_ids匹配的记录
        matched_sessions = []
        for session in all_sessions:
            try:
                # 解析数据库中的doc_ids（处理可能的格式问题）
                # 注意：info可能是JSON字符串或字典，根据实际存储格式调整
                session_info = session.info if isinstance(session.info, dict) else json.loads(session.info)
                db_doc_ids = session_info.get("doc_ids", [])

                # 确保db_doc_ids是列表（容错处理）
                if not isinstance(db_doc_ids, list):
                    logger.warning(f"会话ID {session.id} 的doc_ids不是列表，实际类型: {type(db_doc_ids)}")
                    continue

                # 转换为集合进行比较（忽略顺序，只看元素是否完全相同）
                db_doc_ids_set = set(db_doc_ids)
                logger.debug(f"会话ID {session.id} 的doc_ids: {db_doc_ids_set}")

                # 匹配条件：元素完全相同（数量和内容都一致）
                if db_doc_ids_set == input_doc_ids:
                    matched_sessions.append(session)
                    logger.debug(f"会话ID {session.id} 匹配成功")

            except Exception as e:
                logger.error(f"解析会话ID {session.id} 的info字段失败: {str(e)}", exc_info=True)
                continue

        # 3. 按创建时间倒序排序
        matched_sessions.sort(
            key=lambda x: x.create_time,  # 按创建时间排序
            reverse=True  # 倒序（最新的在前）
        )

        total = len(matched_sessions)
        start = (page - 1) * page_size
        end = start + page_size
        paginated_sessions = matched_sessions[start:end]

        logger.debug(f"过滤后总匹配数: {total}，当前页({page})数据量: {len(paginated_sessions)}")

        return {
            "sessions": paginated_sessions,
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": (total + page_size - 1) // page_size
        }


class AppRagflowKnowledgeBaseApi:
    """
    AppRagflowKnowledgeBase增删改查
    """

    async def get_knowledge_base_by_user_knowledge_id(
            self,
            db: AsyncSession,
            knowledge_base_id: str,
            user_id: str,
    ) -> AppRagflowKnowledgeBase:
        """
        通过ID获取知识库
        """
        kb_exists = await db.execute(
            select(AppRagflowKnowledgeBase)
            .where(
                AppRagflowKnowledgeBase.knowledge_base_id == knowledge_base_id,
                AppRagflowKnowledgeBase.user_id == user_id
            )
        )
        return kb_exists.scalars().first()

    async def get_knowledge_base_by_user_id(
            self,
            db: AsyncSession,
            user_id: str,
            page: int = 1,
            page_size: int = 10,
    ):
        result = await db.execute(
            select(AppRagflowKnowledgeBase)
            .where(AppRagflowKnowledgeBase.user_id == user_id)
            .order_by(AppRagflowKnowledgeBase.create_time.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        knowledge_bases = result.scalars().all()
        return knowledge_bases

    async def get_appchatsession_by_session_user_id(
            self,
            db: AsyncSession,
            session_id: str,
            user_id: str,
    ):
        sessions = await db.execute(
            select(AppChatSession)
            .where(
                AppChatSession.id == session_id,
                AppChatSession.user_id == user_id,
                AppChatSession.is_delete == 0
            )
        )
        session = sessions.scalars().first()
        return session