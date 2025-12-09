from config.constant import DataInterfaceConstant
from collections import defaultdict
from datetime import datetime
from typing import Any, Dict, List
from sqlalchemy.ext.asyncio import AsyncSession

from config.env import TianYanChaConfig
from module_admin.dao.dict_dao import DictDataDao
from module_admin.dao.report_template_dao import ReportTemplateBaseInfoDao, ReportTemplateConfigInfoDao, \
    ReportTemplateDetailInfoDao, ReportTemplateFavoritesInfoDao, ReportTemplateHistoryInfoDao, \
    ReportTemplateInterfaceInfoDao
from module_admin.dao.third_interface_dao import InterfaceInfoDao, ThirdTycInterfaceBaseInfoDao, \
    ThirdTycInterfaceDetailInfoDao, ThirdTycReturnFieldInfoDao, ThirdWfqInterfaceBaseInfoDao
from module_admin.entity.do.report_template_do import ReportTemplateBaseInfo, ReportTemplateConfigInfo, \
    ReportTemplateDetailInfo, ReportTemplateFavoritesInfo, ReportTemplateHistoryInfo, ReportTemplateInterfaceInfo
from module_admin.entity.vo.report_template_vo import BarChartTypeModel, ChildModel, ChildrenModel, FavoritesReqModel, \
    FavoritesResModel, InterfaceListReqModel, InterfaceListResModel, InterfaceModel, InterfaceResModel, \
    PieChartTypeModel, PrevReportTempInfoResModel, ReportTempConfigReqModel, ReportTempReqModel, \
    ReportTemplateDataReqModel, ReportTemplateInfoResModel, ReportTemplateListReqModel, ReportTemplateListResModel, \
    TableTypeModel, TemplateConfigModel, TextTypeModel, UpdReportTempReqModel
from module_admin.entity.vo.user_vo import UserInfoModel
from module_admin.service.report_tyc_tool_service import ReportTycToolService
from module_app.entity.vo.app_common_vo import ValueLabelResModel
from module_tool.util.function_data_util import tyq_fetch_data, wfq_fetch_data, wfq_fetch_post
from utils.common_util import sqlalchemy_model_to_dict
from utils.log_util import logger
from utils.page_util import PageRespModel
from utils.time_format_util import to_date_str


class ReportTemplateService:

    @classmethod
    async def query_all_interface_list(cls, db: AsyncSession) -> List[InterfaceResModel]:
        logger.info("query_all_interface_list start")

        result = []
        # 所有天眼查接口列表
        result.extend(await cls._get_all_tyc_interface_list(db))

        # 所有微风企接口列表
        result.extend(await cls._get_all_wfq_interface_list(db))

        logger.info("query_all_interface_list end")
        return result

    @classmethod
    async def _get_all_tyc_interface_list(cls, db: AsyncSession) -> List[InterfaceResModel]:
        # 查询所有天眼查接口列表
        tyc_all_list = await ThirdTycInterfaceBaseInfoDao.query_all_tyc_interface_list(db)

        tyc_root_list = list()
        parent_child_map = {}
        for item in tyc_all_list:
            interface_id = str(item.oid)
            if item.parent_id:
                parent_id_str = str(item.parent_id)
                if parent_id_str not in parent_child_map:
                    parent_child_map[parent_id_str] = []
                tyc_list = ChildrenModel.model_construct(
                    interface_resource="TYC",
                    interface_id=interface_id,
                    label=item.fname
                )
                parent_child_map[parent_id_str].append(tyc_list)
            else:
                parent_list = InterfaceResModel.model_construct(
                    interface_resource="TYC",
                    interface_id=interface_id,
                    label=item.fname
                )
                tyc_root_list.append(parent_list)

        result = []
        for record in tyc_root_list:
            record.children = parent_child_map[record.interface_id]
            record.count = len(record.children)
            result.append(record)
        return result

    @classmethod
    async def _get_all_wfq_interface_list(cls, db: AsyncSession) -> List[InterfaceResModel]:
        # 查询所有微风企接口列表
        wfq_all_list = await ThirdWfqInterfaceBaseInfoDao.query_all_wfq_interface_list(db)
        wfq_root_list = list()
        wfq_parent_child_map = {}
        for item in wfq_all_list:
            if item.api_code:
                if item.product_code not in wfq_parent_child_map:
                    wfq_parent_child_map[item.product_code] = []
                wfq_list = ChildrenModel.model_construct(
                    interface_resource="WFQ",
                    interface_id=item.api_code,
                    label=item.name
                )
                wfq_parent_child_map[item.product_code].append(wfq_list)
            else:
                wfq_parent_list = InterfaceResModel.model_construct(
                    interface_resource="WFQ",
                    interface_id=item.product_code,
                    label=item.product_name
                )
                wfq_root_list.append(wfq_parent_list)

        result = []
        for record in wfq_root_list:
            record.children = wfq_parent_child_map[record.interface_id]
            record.count = len(record.children)
            result.append(record)
        return result

    @classmethod
    async def save_my_favorites(cls, db: AsyncSession, model: FavoritesReqModel, user: UserInfoModel):
        logger.info(f"save_my_favorites start user_id:{user.user_id}, user_name: {user.user_name}, model:{model}")

        try:
            if model.interface_id.isdigit():
                resource = "TYC"
                tyc_info = await ThirdTycInterfaceBaseInfoDao.query_tyc_interface_parent_id(db, int(model.interface_id))
                type_code = str(tyc_info.parent_id)
            else:
                resource = "WFQ"
                wfq_info = await ThirdWfqInterfaceBaseInfoDao.query_wfq_interface_parent_id(db, model.interface_id)
                type_code = wfq_info.product_code
            fa_info = await ReportTemplateFavoritesInfoDao.query_favorites_info(db, user.user_id,
                                                                                str(model.interface_id))
            if model.is_favorites:  # 添加收藏
                if fa_info:
                    if len(fa_info) > 1:
                        raise ValueError("该接口存在多条记录，请联系管理员")
                    else:
                        if fa_info[0].deleted == 1:
                            upd_info = {
                                "id": fa_info[0].id,
                                "deleted": 0,
                                "update_by": user.user_name,
                                "update_time": datetime.now()
                            }
                            await ReportTemplateFavoritesInfoDao.upd_favorites(db, upd_info)
                            logger.info(f"save_my_favorites add update end")
                        else:
                            raise ValueError("该接口已经存在")
                else:
                    info = ReportTemplateFavoritesInfo(
                        user_id=user.user_id,
                        interface_resource=resource,
                        interface_type_code=type_code,
                        interface_id=model.interface_id,
                        create_by=user.user_name,
                        create_time=datetime.now(),
                        update_time=datetime.now(),
                        update_by=user.user_name
                    )
                    await ReportTemplateFavoritesInfoDao.create_favorites(db, info)
                    logger.info(f"save_my_favorites save end")
            else:  # 取消收藏
                if fa_info:
                    if len(fa_info) > 1:
                        raise ValueError("该接口存在多条记录，请联系管理员")
                    else:
                        if fa_info[0].deleted == 0:
                            upd_info = {
                                "id": fa_info[0].id,
                                "deleted": 1,
                                "update_by": user.user_name,
                                "update_time": datetime.now()
                            }
                            await ReportTemplateFavoritesInfoDao.upd_favorites(db, upd_info)
                            logger.info(f"save_my_favorites cancel update end")
                        else:
                            raise ValueError("该接口已经存在")

            await db.commit()

        except Exception as e:
            await db.rollback()
            raise e

        logger.info(f"save_my_favorites end user_id:{user.user_id}, user_name: {user.user_name}, model:{model}")

    @classmethod
    async def query_my_favorites_list(cls, db: AsyncSession, user_id: int) -> List[FavoritesResModel]:
        logger.info(f"query_my_favorites_list start user_id:{user_id}")

        # 所有我的收藏列表
        favorites = await ReportTemplateFavoritesInfoDao.query_favorites_list(db, user_id)
        logger.info(f"query_my_favorites_list end user_id:{user_id}")
        return favorites

    @classmethod
    async def query_interface_list_by_param(cls, db: AsyncSession,
                                            model: InterfaceListReqModel,
                                            user_id: int) -> PageRespModel[InterfaceListResModel]:
        logger.info(f"query_interface_list_by_param start model:{model}, user_id:{user_id}")
        if len(model.keyword) < 2:
            raise ValueError("检索关键词至少两个字符")
        # 所有我的收藏列表
        favorites = await ReportTemplateFavoritesInfoDao.query_favorites_list(db, user_id)
        favorites_map = {
            item["interface_id"]: True
            for item in favorites
        }

        list = await InterfaceInfoDao.query_interface_list_by_param(db, model, favorites_map)
        logger.info(f"query_interface_list_by_param end model:{model}, user_id:{user_id}")
        return list

    @classmethod
    async def query_report_template_list(cls, db: AsyncSession,
                                         model: ReportTemplateListReqModel) -> PageRespModel[
        ReportTemplateListResModel]:
        logger.info(f"query_report_template_list start model:{model}")
        # 所有报告模板列表
        list = await ReportTemplateBaseInfoDao.query_report_template_list(db, model)
        logger.info(f"query_report_template_list end model:{model}")
        return list

    @classmethod
    async def upd_report_template_status(cls, db: AsyncSession, model: UpdReportTempReqModel, user_name: str):
        logger.info(f"upd_report_template_status start model:{model}, user_name:{user_name}")
        if model.id <= 0:
            raise ValueError("该报告模板不存在")
        temp_info = await ReportTemplateBaseInfoDao.query_report_template_info(db, model.id)
        if not temp_info:
            logger.error(f"upd_report_template_status id:{model.id}, template is not exists")
            raise ValueError("该报告模板不存在")

        result_info = {
            "id": model.id,
            "status": 0 if model.status else 1
        }

        try:
            await ReportTemplateBaseInfoDao.upd_report_template_status(db, result_info, user_name)
            await db.commit()
            logger.info(f"upd_report_template_status end model:{model}, user_name:{user_name}")
        except Exception as e:
            await db.rollback()
            logger.info(f"upd_report_template_status end exception:{e}")
            raise e

    @classmethod
    async def save_report_template(cls, db: AsyncSession, model: ReportTempReqModel, user_name: str):
        logger.info(f"save_report_template start user_name: {user_name}, model:{model}")

        try:
            if model.id and model.id > 0:
                # 编辑处理
                info = await ReportTemplateBaseInfoDao.query_report_template_info(db, model.id)
                if not info:
                    raise ValueError("该模板不存在")

                count = await ReportTemplateBaseInfoDao.query_report_template_exist_without_id(db, model.template_name,
                                                                                               [model.id])
                if count > 0:
                    raise ValueError("该模板已经存在")

                # 更新基本信息
                await cls._update_base_info(db, model, user_name)

                # 更新其他关联信息
                await cls._update_other_info(db, model, user_name, info)
                logger.info(f"save_report_template update end")
                template_id = model.id
            else:
                # 添加处理
                count = await ReportTemplateBaseInfoDao.query_report_template_exist(db, model.template_name)
                if count > 0:
                    raise ValueError("该模板已经存在")
                # 保存基本信息
                info = await cls._save_base_info(db, model, user_name)

                # 保存其他关联信息
                await cls._save_other_info(db, model, user_name, info)
                logger.info(f"save_report_template save end")
                template_id = info.id
            await db.commit()
        except Exception as e:
            await db.rollback()
            raise e

        logger.info(f"save_report_template end user_name: {user_name}")
        return template_id

    @classmethod
    async def save_report_template_config(cls, db: AsyncSession, model: ReportTempConfigReqModel, user_name: str):
        logger.info(f"save_report_template_config start user_name: {user_name}, model:{model}")

        try:
            # 编辑处理
            info = await ReportTemplateBaseInfoDao.query_report_template_info(db, model.template_id)
            if not info:
                raise ValueError("该模板不存在")

            # 保存模板配置信息
            report_template_config_info = model.report_template_config_info.model_dump() if model.report_template_config_info else {}
            detail_info = await ReportTemplateDetailInfoDao.query_detail_Info(db, model.template_id)
            if detail_info:
                # 更新模板详情
                upd_detail_info = {
                    "id": model.template_id,
                    "report_template_config_info": report_template_config_info,
                    "update_time": datetime.now(),
                    "update_by": user_name
                }
                await ReportTemplateDetailInfoDao.upd_detail_info(db, upd_detail_info)

            config_info = await ReportTemplateConfigInfoDao.query_config_Info(db, model.template_id)
            if config_info:
                await cls._update_config_info(db, model, config_info.id, user_name)
            else:
                await cls._save_config_info(db, model, model.template_id, user_name)

            await cls._save_history_info(db, info, detail_info.left_sel_info, detail_info.right_show_sort_info,
                                         report_template_config_info, user_name)

            await db.commit()
        except Exception as e:
            await db.rollback()
            raise e

        logger.info(f"save_report_template_config end user_name: {user_name}")

    @classmethod
    async def _update_base_info(cls, db: AsyncSession, model: ReportTempReqModel, user_name: str):
        logger.info(f"_update_base_info template_id:{model.id}")
        interface_count = 0
        for item in model.left_sel_info or []:
            for child in item.children or []:
                if child.interface_select:
                    interface_count += 1

        # 更新基本信息
        upd_info_dict = {
            "id": model.id,
            "template_name": model.template_name,
            "template_desc": model.template_desc,
            "template_resource": model.template_resource,
            "sel_template_id": model.sel_template_id if model.template_resource == 2 and model.sel_template_id else 0,
            "interface_count": interface_count,
            "template_status": 1 if model.right_show_sort_info and len(model.right_show_sort_info) > 0 else 0,
            "update_time": datetime.now(),
            "update_by": user_name
        }
        await ReportTemplateBaseInfoDao.upd_base_info(db, upd_info_dict)

    @classmethod
    async def _update_other_info(cls, db: AsyncSession, model: ReportTempReqModel, user_name: str,
                                 info: ReportTemplateBaseInfo):
        logger.info(f"_update_other_info template_id:{info.id}")
        left_sel_info = [item.model_dump() for item in model.left_sel_info] if model.left_sel_info else []
        right_show_sort_info = [item.model_dump() for item in
                                model.right_show_sort_info] if model.right_show_sort_info else []

        detail_info = await ReportTemplateDetailInfoDao.query_detail_Info(db, model.id)
        if detail_info:
            await cls._update_detail_info(db, model, detail_info.id, left_sel_info, right_show_sort_info, user_name)
        else:
            await cls._save_detail_info(db, info.id, left_sel_info, right_show_sort_info, {}, user_name)

        interface_infos = await ReportTemplateInterfaceInfoDao.query_interface_Infos(db, model.id)
        if interface_infos and len(interface_infos) > 0:
            await cls._update_interface_info(db, model, info.id, user_name)
        else:
            await cls._save_interface_info(db, model, info.id, user_name)

        await cls._save_history_info(db, info, left_sel_info, right_show_sort_info,
                                     detail_info.report_template_config_info, user_name)

    @classmethod
    async def _save_base_info(cls, db: AsyncSession, model: ReportTempReqModel, user_name: str):
        logger.info(f"_save_base_info start")
        interface_count = 0
        for item in model.left_sel_info or []:
            for child in item.children or []:
                if child.interface_select:
                    interface_count += 1

        # 保存基本信息
        info = ReportTemplateBaseInfo(
            template_name=model.template_name,
            template_desc=model.template_desc,
            template_resource=model.template_resource,
            sel_template_id=model.sel_template_id if model.template_resource == 2 and model.sel_template_id else 0,
            interface_count=interface_count,
            status=1,
            template_status=1 if model.right_show_sort_info and len(model.right_show_sort_info) > 0 else 0,
            create_by=user_name,
            create_time=datetime.now(),
            update_time=datetime.now(),
            update_by=user_name
        )
        await ReportTemplateBaseInfoDao.create_base_info(db, info)
        return info

    @classmethod
    async def _save_other_info(cls, db: AsyncSession, model: ReportTempReqModel, user_name: str,
                               info: ReportTemplateBaseInfo):
        logger.info(f"_save_other_info template_id:{info.id}")
        left_sel_info = [item.model_dump() for item in model.left_sel_info] if model.left_sel_info else []
        right_show_sort_info = [item.model_dump() for item in
                                model.right_show_sort_info] if model.right_show_sort_info else []

        await cls._save_detail_info(db, info.id, left_sel_info, right_show_sort_info, {}, user_name)
        await cls._save_interface_info(db, model, info.id, user_name)
        await cls._save_config_info(db, model, info.id, user_name)

    @classmethod
    async def _update_detail_info(cls, db: AsyncSession,
                                  model: ReportTempReqModel,
                                  id: int,
                                  left_sel_info: List,
                                  right_show_sort_info: List,
                                  user_name: str):
        logger.info(f"_update_detail_info template_id:{model.id}")
        # 更新模板详情
        upd_detail_info = {
            "id": id,
            "left_sel_info": left_sel_info,
            "right_show_sort_info": right_show_sort_info,
            "update_time": datetime.now(),
            "update_by": user_name
        }
        await ReportTemplateDetailInfoDao.upd_detail_info(db, upd_detail_info)

    @classmethod
    async def _save_detail_info(cls, db: AsyncSession,
                                template_id: int,
                                left_sel_info: List,
                                right_show_sort_info: List,
                                report_template_config_info: List,
                                user_name: str):
        logger.info(f"_save_detail_info template_id:{template_id}")
        # 保存模板详情
        detail_info = ReportTemplateDetailInfo(
            template_id=template_id,
            left_sel_info=left_sel_info,
            right_show_sort_info=right_show_sort_info,
            report_template_config_info=report_template_config_info,
            create_by=user_name,
            create_time=datetime.now(),
            update_time=datetime.now(),
            update_by=user_name
        )
        await ReportTemplateDetailInfoDao.create_detail_info(db, detail_info)

    @classmethod
    async def _update_interface_info(cls, db: AsyncSession,
                                     model: ReportTempReqModel,
                                     template_id: int,
                                     user_name: str):
        logger.info(f"_update_interface_info template_id:{template_id}")
        # 批量逻辑删除模板接口
        await ReportTemplateInterfaceInfoDao.batch_del_interface_info(db, template_id, user_name)
        # 保存模板接口
        await cls._save_interface_info(db, model, template_id, user_name)

    @classmethod
    async def _save_interface_info(cls, db: AsyncSession,
                                   model: ReportTempReqModel,
                                   template_id: int,
                                   user_name: str):
        logger.info(f"_save_interface_info template_id:{template_id}")
        # 保存模板接口
        interface_infos = list()
        for item in model.right_show_sort_info or []:
            for idx, child in enumerate(item.children or []):
                interface_info = ReportTemplateInterfaceInfo(
                    template_id=template_id,
                    interface_resource=child.interface_resource,
                    interface_type_code=item.id,
                    interface_id=child.id,
                    interface_data_show_type=child.interface_data_show_type,
                    interface_sort=idx,
                    create_by=user_name,
                    create_time=datetime.now(),
                    update_time=datetime.now(),
                    update_by=user_name
                )
                interface_infos.append(interface_info)
        if len(interface_infos) > 0:
            await ReportTemplateInterfaceInfoDao.create_interface_info(db, interface_infos)

    @classmethod
    async def _update_config_info(cls, db: AsyncSession,
                                  model: ReportTempReqModel,
                                  id: int,
                                  user_name: str):
        logger.info(f"_update_config_info template_id:{model.id}")
        # 保存模板配置
        if model.report_template_config_info:
            upd_config_info = {
                **model.report_template_config_info.model_dump(),
                "id": id,
                "update_time": datetime.now(),
                "update_by": user_name
            }
            await ReportTemplateConfigInfoDao.upd_config_info(db, upd_config_info)
        else:
            upd_config_info = {
                "id": id,
                "deleted": 1,
                "update_time": datetime.now(),
                "update_by": user_name
            }
            await ReportTemplateConfigInfoDao.upd_config_info(db, upd_config_info)

    @classmethod
    async def _save_config_info(cls, db: AsyncSession,
                                model: ReportTempReqModel,
                                template_id: int,
                                user_name: str):
        logger.info(f"_save_config_info template_id:{template_id}")
        # 保存模板配置
        if model.report_template_config_info:
            config_info = ReportTemplateConfigInfo(
                **model.report_template_config_info.model_dump(),
                template_id=template_id,
                create_by=user_name,
                create_time=datetime.now(),
                update_time=datetime.now(),
                update_by=user_name
            )
            await ReportTemplateConfigInfoDao.create_config_info(db, config_info)

    @classmethod
    async def _save_history_info(cls, db: AsyncSession,
                                 info: ReportTemplateBaseInfo,
                                 left_sel_info: List,
                                 right_show_sort_info: List,
                                 report_template_config_info: List,
                                 user_name: str):
        logger.info(f"_save_history_info template_id:{info.id}")
        # 保存模板历史信息
        history_info = ReportTemplateHistoryInfo(
            template_id=info.id,
            template_name=info.template_name,
            template_desc=info.template_desc,
            template_resource=info.template_resource,
            interface_count=info.interface_count,
            template_status=info.template_status,
            open_port=3,
            left_sel_info=left_sel_info,
            right_show_sort_info=right_show_sort_info,
            report_template_config_info=report_template_config_info,
            create_by=user_name,
            create_time=datetime.now()
        )
        await ReportTemplateHistoryInfoDao.create_histroy_info(db, history_info)

    @classmethod
    async def query_report_template_Info(cls, db: AsyncSession, id: int) -> ReportTemplateInfoResModel:
        logger.info(f"query_report_template_Info start id: {id}")

        report_template_base_info = await ReportTemplateBaseInfoDao.query_report_template_info(db, id)
        if not report_template_base_info:
            logger.error(f"query_report_template_Info id:{id}, template is not exists")
            raise ValueError("该报告模板不存在")

        report_template_detail_info = await ReportTemplateDetailInfoDao.query_detail_Info(db, id)
        left_sel_info = list()
        right_show_sort_info = list()
        report_template_config_info = {}
        if report_template_detail_info:
            if report_template_detail_info.left_sel_info:
                for item in report_template_detail_info.left_sel_info:
                    left_sel_info.append(await cls._change_interface_model(item))

            if report_template_detail_info.right_show_sort_info:
                for item in report_template_detail_info.right_show_sort_info:
                    right_show_sort_info.append(await cls._change_interface_model(item))

            if report_template_detail_info.report_template_config_info:
                report_template_config_info = TemplateConfigModel.model_construct(
                    **report_template_detail_info.report_template_config_info)

        result = ReportTemplateInfoResModel.model_construct(
            **sqlalchemy_model_to_dict(report_template_base_info),
            left_sel_info=left_sel_info,
            right_show_sort_info=right_show_sort_info,
            report_template_config_info=report_template_config_info
        )

        logger.info(f"query_report_template_Info end id: {id}, result:{result}")
        return result

    @classmethod
    async def _change_interface_model(cls, item: dict) -> InterfaceModel:
        left_sel_info_item = InterfaceModel.model_construct(
            interface_resource=item.get("interface_resource", ""),
            id=item.get("id", ""),
            label=item.get("label", ""),
            children=[ChildModel.model_construct(**child) for child in item.get("children", [])]
        )
        return left_sel_info_item

    @classmethod
    async def query_report_template_history_list(cls, db: AsyncSession,
                                                 id: int) -> List[ReportTemplateListResModel]:
        logger.info(f"query_report_template_history_list start id:{id}")
        # 所有报告模板历史记录列表
        history_list = await ReportTemplateHistoryInfoDao.query_report_template_history_list(db, id)
        if not history_list:
            logger.info(f"query_report_template_history_list id:{id}, has not history list")
            return []

        result = [ReportTemplateListResModel.model_construct(**x.__dict__) for x in history_list]
        for item in result:
            item.status = item.status == 0  # 状态（0：启用；1：停用）
            match item.open_port:  # 开放端口（1：移动端；2：PC；3：移动端/PC）
                case 1:
                    item.open_port_name = "移动端"
                case 2:
                    item.open_port_name = "PC"
                case 3:
                    item.open_port_name = "移动端/PC"
                case _:
                    item.open_port_name = ""

            item.template_status_name = "已配置" if item.template_status == 1 else "未配置"  # 模板状态（0：未配置；1：已配置）

        logger.info(f"query_report_template_history_list end id:{id}")
        return result

    @classmethod
    async def query_report_template_history_Info(cls, db: AsyncSession,
                                                 history_id: int) -> ReportTemplateInfoResModel:
        logger.info(f"query_report_template_history_Info start history_id:{history_id}")
        # 所有报告模板历史记录详情
        histroy_info = await ReportTemplateHistoryInfoDao.query_report_template_history_Info(db, history_id)
        if not histroy_info:
            logger.info(f"query_report_template_history_Info history_id:{history_id} has not history info")
            return None
        left_sel_info = list()
        right_show_sort_info = list()
        report_template_config_info = {}
        if histroy_info.left_sel_info:
            for item in histroy_info.left_sel_info:
                left_sel_info.append(await cls._change_interface_model(item))

        if histroy_info.right_show_sort_info:
            for item in histroy_info.right_show_sort_info:
                right_show_sort_info.append(await cls._change_interface_model(item))

        if histroy_info.report_template_config_info:
            report_template_config_info = TemplateConfigModel.model_construct(
                **histroy_info.report_template_config_info)

        exclude_list = ["left_sel_info", "right_show_sort_info", "report_template_config_info"]
        result = ReportTemplateInfoResModel.model_construct(
            **sqlalchemy_model_to_dict(histroy_info, exclude_fields=exclude_list),
            left_sel_info=left_sel_info,
            right_show_sort_info=right_show_sort_info,
            report_template_config_info=report_template_config_info
        )
        logger.info(f"query_report_template_history_Info end history_id:{history_id}")
        return result

    @classmethod
    async def query_pdf_show_type_list(cls, db: AsyncSession) -> List[ValueLabelResModel]:
        logger.info(f"query_pdf_show_type_list start")

        # 查询字典表
        dictList = await DictDataDao.query_dict_data_list(db, "report_template_view_type")
        if list is None:
            logger.info("query_pdf_show_type_list end no data")
            return []
        result = [
            {"value": dictData.dict_value, "label": dictData.dict_label}
            for dictData in dictList
        ]

        logger.info(f"query_pdf_show_type_list end result：{result}")
        return result

    @classmethod
    async def preview_report_template_Info(cls, db: AsyncSession, templateId: int) -> List[PrevReportTempInfoResModel]:
        logger.info(f"preview_report_template_Info start templateId: {templateId}")

        report_template_interface_infos = await ReportTemplateInterfaceInfoDao.query_interface_Infos(db, templateId)
        if not report_template_interface_infos and len(report_template_interface_infos) < 0:
            logger.error(f"preview_report_template_Info templateId:{templateId}, template interface info is not exists")
            raise ValueError("该报告模板没有接口数据，无法预览")

        result = list()

        for item in report_template_interface_infos:
            if item.interface_resource == "TYC":
                tyc_detail_info = await ThirdTycInterfaceDetailInfoDao.query_tyc_interface_detail_info(db,
                                                                                                       int(item.interface_id))
                example_result = tyc_detail_info.return_correct_example_json.get("result", {})
                match int(item.interface_id):
                    case DataInterfaceConstant.TYC_COMPANY_BASE_INFO_MOBILE:  # 工商信息--企业基本信息（含企业联系方式）（接口 818）
                        result.extend(await ReportTycToolService.parse_tyc_company_base_info_mobile(db, example_result))
                    case DataInterfaceConstant.TYC_COMPANY_HOLDER_INFO:  # 工商信息--企业股东（接口 821）
                        result.extend(await ReportTycToolService.parse_tyc_company_holder_info(db, example_result))
                    case DataInterfaceConstant.TYC_COMPANY_CHANGE_INFO:  # 工商信息--变更记录（接口 822）
                        result.extend(await ReportTycToolService.parse_tyc_company_change_info(db, example_result))
                    case DataInterfaceConstant.TYC_JUDICIAL_CASE_INFO:  # 司法风险--司法解析（接口 1041）
                        result.extend(await ReportTycToolService.parse_tyc_judicial_case_info(db, example_result))
                    case DataInterfaceConstant.TYC_COMPANY_BASE_INFO:  # 工商信息--企业基本信息（接口 1116）
                        result.extend(await ReportTycToolService.parse_tyc_company_base_info(db, example_result))
                    case DataInterfaceConstant.TYC_EQUITY_RATIO_INFO:  # 关系发现--股权结构图（接口 453）
                        result.extend(await ReportTycToolService.parse_tyc_equity_ratio_info(db, example_result))
                    case DataInterfaceConstant.TYC_ABNORMAL_INFO:  # 经营风险--经营异常（接口 848）
                        result.extend(await ReportTycToolService.parse_tyc_abnormal_info(db, example_result))
                    case DataInterfaceConstant.TYC_ILLEGAL_INFO:  # 经营风险--严重违法（接口 846）
                        result.extend(await ReportTycToolService.parse_tyc_illegal_info(db, example_result))
                    case DataInterfaceConstant.TYC_PUNISHMENT_INFO:  # 经营风险--行政处罚（接口 1124）
                        result.extend(await ReportTycToolService.parse_tyc_punishment_info(db, example_result))
                    case DataInterfaceConstant.TYC_JUDGMENT_DEBTOR_INFO:  # 司法风险--被执行人（接口 839）
                        result.extend(await ReportTycToolService.parse_tyc_judgment_debtor_info(db, example_result))
                    case DataInterfaceConstant.TYC_JUDICIAL_RISK_INFO:  # 组合接口--司法风险（接口 1002）
                        result.extend(await ReportTycToolService.parse_tyc_judicial_risk_info(db, example_result))
                    case DataInterfaceConstant.TYC_LAW_SUIT_INFO:  # 司法风险--法律诉讼（接口 1114）
                        result.extend(await ReportTycToolService.parse_tyc_law_suit_info(db, example_result))
                    case DataInterfaceConstant.TYC_BALANCE_SHEET_INFO:  # 上市信息--资产负债表（接口 972）
                        result.extend(await ReportTycToolService.parse_tyc_balance_sheet_info(db, example_result))
                    case DataInterfaceConstant.TYC_PROFIT_INFO:  # 上市信息--利润表（接口 971）
                        result.extend(await ReportTycToolService.parse_tyc_profit_info(db, example_result))
                    case DataInterfaceConstant.TYC_BIDS_INFO:  # 经营信息--企业招投标信息（接口 887）
                        result.extend(await ReportTycToolService.parse_tyc_bids_info(db, example_result))
                    case DataInterfaceConstant.TYC_NEWS_INFO:  # 增值服务--新闻舆情（接口 943）
                        result.extend(await ReportTycToolService.parse_tyc_news_info(db, example_result))

        logger.info(f"preview_report_template_Info end templateId: {templateId}")
        return result

    @classmethod
    async def query_report_template_data_req(cls, db: AsyncSession, userId, companyName, companyCode, templateId):
        '''
        根据用户ID、公司名称、公司代码和报告类别，查询并返回对应的报告模板数据。
             后台配置模版：https://admin.dev.22ies.com/reportTemplate/reportTemplate/index
        Args:
            userId (str): 当前操作用户的唯一标识符，用于权限验证和数据隔离。
            companyName (str): 目标公司的全称或标准名称，用于精确查找。
            companyCode (str): 目标公司的唯一编码（如统一社会信用代码），是查询的关键条件。
            templateId (int): 所需报告模板的ID。

        Returns:
            str: 返回查询到的报告模板数据，通常是JSON格式的字符串或序列化后的数据。
        '''
        if not companyName and not companyCode:
            raise ValueError("请提供公司名称或公司代码")

        temlist = await cls.query_report_template_info_List(db)
        categoryDic = {name: id for id, name in [item for item in temlist]}
        if templateId not in categoryDic.values():
            raise ValueError("查询报告模板的ID不存在！")

        logger.info(f"query_report_template_data_req templateId:{templateId}")
        data_dict = {
            "userId": userId,
            "companyName": companyName,
            "companyCode": companyCode,
            "templateId": templateId,
        }
        model_instance = ReportTemplateDataReqModel(**data_dict)
        return await ReportTemplateService.query_report_template_data(db, model_instance)

    @classmethod
    async def query_report_template_data(cls, db: AsyncSession, model: ReportTemplateDataReqModel):
        logger.info(f"query_report_template_data start model:{model}")

        # 1. 校验模板信息
        valid_report_template_info = await ReportTemplateBaseInfoDao.query_valid_report_template_info(db,
                                                                                                      model.template_id)
        if not valid_report_template_info:
            logger.warning(f"query_report_template_data templateId:{model.template_id}, template info is not exists")
            return None

        # 2. 校验接口信息
        report_template_interface_infos = await ReportTemplateInterfaceInfoDao.query_interface_Infos(db,
                                                                                                     model.template_id)
        if not report_template_interface_infos:
            logger.warning(
                f"query_report_template_data templateId:{model.template_id}, template interface info is not exists")
            return None

        # 3. 批量查询 TYC 接口配置
        interface_ids = [int(item.interface_id) for item in report_template_interface_infos]
        tyc_info_list = await ThirdTycInterfaceBaseInfoDao.query_tyc_interface_list_oids(db, interface_ids)
        tyc_info_dict = {item.oid: item.furl for item in tyc_info_list}
        result = []
        if model.type is not None and model.type == 0:  # 只查询企业基本信息
            oid = DataInterfaceConstant.TYC_COMPANY_BASE_INFO
            furl = tyc_info_dict.get(oid)
            if not furl:
                logger.warning(
                    f"query_report_template_data TYC_COMPANY_BASE_INFO not found - oid={oid}, template_id={model.template_id}")
                return []
            # 获取接口配置（参数构造+解析函数+年份数量）
            param_builder, parser_func, year_count = ReportQueryService.TYC_INTERFACE_CONFIG[oid]

            # 调用通用函数获取数据
            interface_data = await cls._fetch_tyc_interface_data(db, model, oid, furl, param_builder, parser_func,
                                                                 year_count)
            result.extend(interface_data)
            return result

        # 4. 批量请求所有有效接口
        for item in report_template_interface_infos:
            if item.interface_resource == "TYC":
                oid = int(item.interface_id)
                logger.info(f"query_report_template_data oid:{oid}")
                furl = tyc_info_dict.get(oid)
                if not furl:
                    logger.warning(
                        f"query_report_template_data furl not found - oid={oid}, template_id={model.template_id}")
                    continue

                # 获取接口配置（参数构造+解析函数+年份数量）
                param_builder, parser_func, year_count = ReportQueryService.TYC_INTERFACE_CONFIG[oid]

                # 调用通用函数获取数据
                interface_data = await cls._fetch_tyc_interface_data(db, model, oid, furl, param_builder, parser_func,
                                                                     year_count)
                result.extend(interface_data)

        logger.info(f"query_report_template_data end model:{model}")
        return result

    @classmethod
    async def _fetch_tyc_interface_data(cls, db: AsyncSession,
                                        model: ReportTemplateDataReqModel,
                                        oid: int,
                                        furl: str,
                                        param_builder,
                                        parser_func,
                                        year_count: int = 0):
        results = []
        current_year = datetime.now().year
        # 构建需要请求的年份列表（0 则只请求1次，3则请求近3年）
        years = [current_year - i for i in range(year_count)] if year_count > 0 else [None]

        # 天眼查token3
        tokenThreeList = await DictDataDao.query_dict_data_list(db, "tyc_token_three_interface")
        result = []
        token = TianYanChaConfig.TIANYAN_TOKEN
        useToken = "token2"
        if tokenThreeList is None:
            logger.info("_fetch_tyc_interface_data end no config tyc_token_three_interface info")
        else:
            result = {
                int(dictData.dict_value)
                for dictData in tokenThreeList
            }
            if oid in result:
                token = TianYanChaConfig.TIANYAN_JUHE_TOKEN
                useToken = "token3"

        for year in years:
            # 构造参数
            if year is not None:
                params = param_builder(model, year)
            else:
                params = param_builder(model)

            # 构造请求 URL
            req_url = f"{DataInterfaceConstant.TYC_REQUEST_URL}{furl}?{params}"
            logger.info(
                f"_create_tyc_request_params 三方接口请求地址：【{req_url}】, oid={oid}, companyCode：{model.company_name}, \
                        user_id:{model.user_id}, useToken:{useToken}")

            data = tyq_fetch_data(req_url, token, model.company_name, model.user_id)
            # 解析数据
            example_result = data.get("result", {})
            if not example_result:
                continue
            parsed_data = await parser_func(db, example_result)
            if year_count == 0:
                results.extend(parsed_data)
            else:
                for record in parsed_data:
                    if record.show_data or current_year == year:
                        results.extend(parsed_data)
        return results

    @classmethod
    async def query_report_template_info_List(cls, db: AsyncSession):
        return await ReportTemplateBaseInfoDao.query_report_template_info_List(db)


class ReportQueryService:

    @staticmethod
    def _build_keyword_query(model, enablePage=True, search="keyword", default_page_size=20, default_page_num=1,
                             other_params=""):
        """
        构建基于关键字的查询字符串（内部函数）

        Args:
            model: 包含公司名称的模型对象
            default_page_size: 默认每页大小
            default_page_num: 默认页码

        Returns:
            格式化的查询字符串，如 "keyword=示例公司&pageSize=20&pageNum=1"
        """
        pagestr = ""
        if enablePage:
            pagestr = f"&pageSize={default_page_size}&pageNum={default_page_num}"

        if model.company_code:
            return f"{search}={model.company_code}{pagestr}{other_params}"
        return f"{search}={model.company_name}{pagestr}{other_params}"

    # 提取接口元信息映射
    # 格式：{接口常量: (参数构造函数, 解析函数, 年份请求数)}
    TYC_INTERFACE_CONFIG: Dict[int, tuple] = {
        DataInterfaceConstant.TYC_COMPANY_BASE_INFO: (
            lambda model: ReportQueryService._build_keyword_query(model, False),
            ReportTycToolService.parse_tyc_company_base_info,
            0  # 不需要多年份请求
        ),
        DataInterfaceConstant.TYC_EQUITY_RATIO_INFO: (
            lambda model: ReportQueryService._build_keyword_query(model, False),
            ReportTycToolService.parse_tyc_equity_ratio_info,
            0
        ),
        DataInterfaceConstant.TYC_ABNORMAL_INFO: (
            lambda model: ReportQueryService._build_keyword_query(model, True),
            ReportTycToolService.parse_tyc_abnormal_info,
            0
        ),
        DataInterfaceConstant.TYC_ILLEGAL_INFO: (
            lambda model: ReportQueryService._build_keyword_query(model, True),
            ReportTycToolService.parse_tyc_illegal_info,
            0
        ),
        DataInterfaceConstant.TYC_PUNISHMENT_INFO: (
            lambda model: ReportQueryService._build_keyword_query(model, True),
            ReportTycToolService.parse_tyc_punishment_info,
            0
        ),
        DataInterfaceConstant.TYC_JUDGMENT_DEBTOR_INFO: (
            lambda model: ReportQueryService._build_keyword_query(model, True),
            ReportTycToolService.parse_tyc_judgment_debtor_info,
            0
        ),
        DataInterfaceConstant.TYC_JUDICIAL_RISK_INFO: (
            lambda model: ReportQueryService._build_keyword_query(model, False),
            ReportTycToolService.parse_tyc_judicial_risk_info,
            0
        ),
        DataInterfaceConstant.TYC_LAW_SUIT_INFO: (
            lambda model: ReportQueryService._build_keyword_query(model, True),
            ReportTycToolService.parse_tyc_law_suit_info,
            0
        ),
        DataInterfaceConstant.TYC_BALANCE_SHEET_INFO: (
            # lambda model, year: f"keyword={model.company_name}&year={year}",
            lambda model, year: ReportQueryService._build_keyword_query(model, False, "keyword", 20, 1,
                                                                        "&year=" + str(year)),
            ReportTycToolService.parse_tyc_balance_sheet_info,
            3  # 需要今年、去年、前年（3年）
        ),
        DataInterfaceConstant.TYC_PROFIT_INFO: (
            # lambda model, year: f"keyword={model.company_name}&year={year}",
            lambda model, year: ReportQueryService._build_keyword_query(model, False, "keyword", 20, 1,
                                                                        "&year=" + str(year)),
            ReportTycToolService.parse_tyc_profit_info,
            3
        ),
        DataInterfaceConstant.TYC_BIDS_INFO: (
            lambda model: ReportQueryService._build_keyword_query(model, True),
            ReportTycToolService.parse_tyc_bids_info,
            0
        ),
        DataInterfaceConstant.TYC_NEWS_INFO: (
            lambda model: ReportQueryService._build_keyword_query(model, True, "name"),
            ReportTycToolService.parse_tyc_news_info,
            0
        ),
        DataInterfaceConstant.TYC_COMPANY_BASE_INFO_MOBILE: (
            lambda model: ReportQueryService._build_keyword_query(model, False),
            ReportTycToolService.parse_tyc_company_base_info_mobile,
            0
        ),
        DataInterfaceConstant.TYC_COMPANY_HOLDER_INFO: (
            lambda model: ReportQueryService._build_keyword_query(model, True),
            ReportTycToolService.parse_tyc_company_holder_info,
            0
        ),
        DataInterfaceConstant.TYC_COMPANY_CHANGE_INFO: (
            lambda model: ReportQueryService._build_keyword_query(model, True),
            ReportTycToolService.parse_tyc_company_change_info,
            0
        ),
        DataInterfaceConstant.TYC_JUDICIAL_CASE_INFO: (
            lambda model: ReportQueryService._build_keyword_query(model, True),
            ReportTycToolService.parse_tyc_judicial_case_info,
            0
        ),
    }
