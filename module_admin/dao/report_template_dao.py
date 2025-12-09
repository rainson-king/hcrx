from datetime import datetime
from typing import List
from sqlalchemy import String, and_, case, cast, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased  # 必须导入

from module_admin.entity.do.report_template_do import ReportTemplateBaseInfo, ReportTemplateConfigInfo, ReportTemplateDetailInfo, ReportTemplateFavoritesInfo, ReportTemplateHistoryInfo, ReportTemplateInterfaceInfo
from module_admin.entity.do.third_interface_do import ThirdTycInterfaceBaseInfo, ThirdWfqInterfaceBaseInfo
from module_admin.entity.vo.report_template_vo import ReportTemplateListReqModel, ReportTemplateListResModel
from utils.page_util import PageUtil

class ReportTemplateFavoritesInfoDao:
    
    @classmethod
    async def create_favorites(cls, db: AsyncSession, model: ReportTemplateFavoritesInfo):
        db.add(model)
        await db.flush()

    @classmethod
    async def upd_favorites(cls, db: AsyncSession, model: dict) -> None:
        assert "id" in model, "id is required"
        await db.execute(update(ReportTemplateFavoritesInfo), [model])

    @classmethod
    async def get_favorites_info_by_id(cls, db: AsyncSession, id: int):
        result = await db.execute(
            select(ReportTemplateFavoritesInfo).where(
                ReportTemplateFavoritesInfo.id == id
            )
        )
        return result.scalars().one_or_none()

    @classmethod
    async def query_favorites_info(cls, db: AsyncSession, user_id: int, interface_id: str):
        result = await db.execute(
            select(ReportTemplateFavoritesInfo).where(
                ReportTemplateFavoritesInfo.user_id == user_id,
                ReportTemplateFavoritesInfo.interface_id == interface_id
            )
        )
        return result.scalars().all()

    @classmethod
    async def query_favorites_list(cls, db: AsyncSession, user_id: int):

        # 1. 给每个表起别名（用 alias() 方法，支持链式调用）
        fa = aliased(ReportTemplateFavoritesInfo, name="fa")  # ReportTemplateFavoritesInfo → 别名 fa
        tyc = aliased(ThirdTycInterfaceBaseInfo, name="tyc")  # ThirdTycInterfaceBaseInfo → 别名 tyc
        wfq = aliased(ThirdWfqInterfaceBaseInfo, name="wfq")  # ThirdWfqInterfaceBaseInfo → 别名 wfq

        # 获得我的收藏列表
        result = await db.execute(
            select(
                fa.id,
                fa.interface_id,
                fa.interface_resource,
                case(
                    (fa.interface_resource == "TYC", tyc.fname),  # WHEN 'TYC' THEN tyc.fname
                    else_=wfq.name  # ELSE wfq.name
                ).label("interface_name")
            ).join(
                tyc,
                and_(
                    fa.interface_resource == "TYC",
                    cast(tyc.oid, String) == fa.interface_id
                ),
                isouter=True
            ).join(
                wfq,
                and_(
                    fa.interface_resource == "WFQ",
                    wfq.api_code == fa.interface_id
                ),
                isouter=True
            ).where(
                and_(
                    fa.deleted == 0,
                    fa.user_id == user_id
                )
            )
        )

        records = result.all()
        if not records:
            return []
        
        return [
            {
                "id": record.id,
                "interface_resource": record.interface_resource,
                "interface_id": record.interface_id,
                "interface_name": record.interface_name
            }
            for record in records
        ]

class ReportTemplateBaseInfoDao:
    
    @classmethod
    async def query_report_template_list(cls, db: AsyncSession,
                                         model: ReportTemplateListReqModel, 
                                         is_page: bool = True):
        cond = [
            ReportTemplateBaseInfo.deleted == 0
        ]

        if model.name:
            cond.append(
                ReportTemplateBaseInfo.template_name.ilike(func.concat("%", model.name, "%"))
            )
        if model.type:
            if model.type == "config":
                cond.append(
                    ReportTemplateBaseInfo.template_status == 1
                )
            elif model.type == "unconfig":
                cond.append(
                    ReportTemplateBaseInfo.template_status == 0
                )

        query = select(ReportTemplateBaseInfo).where(
            *cond
        ).order_by(ReportTemplateBaseInfo.create_time.desc())

        
        def callback(result: List[ReportTemplateListResModel]):
            list = [ReportTemplateListResModel.model_construct(**x.__dict__) for x in result]
            if not list:
                list = []
            
            for item in list:
                item.status = item.status == 0 # 状态（0：启用；1：停用）
                match item.open_port: # 开放端口（1：移动端；2：PC；3：移动端/PC）
                    case 1:
                        item.open_port_name = "移动端"
                    case 2:
                        item.open_port_name = "PC"
                    case 3:
                        item.open_port_name = "移动端/PC"
                    case _:
                        item.open_port_name = ""

                item.template_status_name = "已配置" if item.template_status == 1 else "未配置" # 模板状态（0：未配置；1：已配置）
            
            return list

        return await PageUtil.paginate(db, query, model.page_num, model.page_size, is_page, row_callback=callback)
    
    @classmethod
    async def upd_report_template_status(cls, db: AsyncSession, info: dict, user_name: str) -> None:
        assert "id" in info, "id is required"
        if "update_time" not in info:
            info["update_time"] = datetime.now()
        if "update_by" not in info:
            info["update_by"] = user_name
        await db.execute(update(ReportTemplateBaseInfo), [info])

    @classmethod
    async def query_report_template_info(cls, db: AsyncSession, id: int):
        assert id, "id is null"
        result = await db.execute(
            select(ReportTemplateBaseInfo).where(
                ReportTemplateBaseInfo.id == id,
                ReportTemplateBaseInfo.deleted == 0
            )
        )
        return result.scalars().one_or_none()

    @classmethod
    async def query_valid_report_template_info(cls, db: AsyncSession, template_id: int):
        assert template_id, "template_id is null"
        result = await db.execute(
            select(ReportTemplateBaseInfo).where(
                ReportTemplateBaseInfo.id == template_id,
                ReportTemplateBaseInfo.deleted == 0,
                ReportTemplateBaseInfo.status == 0,
                ReportTemplateBaseInfo.template_status == 1
            )
        )
        return result.scalars().one_or_none()

    @classmethod
    async def query_report_template_exist(cls, db: AsyncSession, name: str):
        assert name, "templateName is null"
        result = await db.execute(
            select(func.count(ReportTemplateBaseInfo.id)).where(
                ReportTemplateBaseInfo.template_name.ilike(func.concat("%", name, "%"))
            )
        )
        return result.scalar()

    @classmethod
    async def query_report_template_exist_without_id(cls, db: AsyncSession, name: str, ids: List[int]):
        assert name, "name is null"
        assert ids, "ids is null"
        result = await db.execute(
            select(func.count(ReportTemplateBaseInfo.id)).where(
                ReportTemplateBaseInfo.template_name.ilike(func.concat("%", name, "%")),
                ReportTemplateBaseInfo.id.not_in(ids)
            )
        )
        return result.scalar()
       
    @classmethod
    async def create_base_info(cls, db: AsyncSession, model: ReportTemplateBaseInfo):
        db.add(model)
        await db.flush()

    @classmethod
    async def upd_base_info(cls, db: AsyncSession, model: dict) -> None:
        assert "id" in model, "id is required"
        await db.execute(update(ReportTemplateBaseInfo), [model])

    @classmethod
    async def query_report_template_info_List(cls, db: AsyncSession):
        result = await db.execute(
            select(ReportTemplateBaseInfo.id, ReportTemplateBaseInfo.template_name)
            .where(
                ReportTemplateBaseInfo.deleted == 0,
                ReportTemplateBaseInfo.status == 0,
                ReportTemplateBaseInfo.template_status == 1
            )
        )
        return result.all()


class ReportTemplateDetailInfoDao:
       
    @classmethod
    async def create_detail_info(cls, db: AsyncSession, model: ReportTemplateDetailInfo):
        db.add(model)
        await db.flush()

    @classmethod
    async def upd_detail_info(cls, db: AsyncSession, model: dict) -> None:
        assert "id" in model, "id is required"
        await db.execute(update(ReportTemplateDetailInfo), [model])

    @classmethod
    async def query_detail_Info(cls, db: AsyncSession, template_id: int):
        assert template_id, "template_id is null"
        result = await db.execute(
            select(ReportTemplateDetailInfo).where(
                ReportTemplateDetailInfo.template_id == template_id,
                ReportTemplateDetailInfo.deleted == 0
            )
        )
        return result.scalars().one_or_none()

class ReportTemplateConfigInfoDao:
       
    @classmethod
    async def create_config_info(cls, db: AsyncSession, model: ReportTemplateConfigInfo):
        db.add(model)
        await db.flush()

    @classmethod
    async def upd_config_info(cls, db: AsyncSession, model: dict) -> None:
        assert "id" in model, "id is required"
        await db.execute(update(ReportTemplateConfigInfo), [model])

    @classmethod
    async def query_config_Info(cls, db: AsyncSession, template_id: int):
        assert template_id, "template_id is null"
        result = await db.execute(
            select(ReportTemplateConfigInfo).where(
                ReportTemplateConfigInfo.template_id == template_id,
                ReportTemplateConfigInfo.deleted == 0
            )
        )
        return result.scalars().one_or_none()

class ReportTemplateInterfaceInfoDao:
       
    @classmethod
    async def create_interface_info(cls, db: AsyncSession, model: List[ReportTemplateInterfaceInfo]):
        db.add_all(model)
        await db.flush()

    @classmethod
    async def batch_del_interface_info(cls, db: AsyncSession, template_id: int, user_name: str):
        # 1. 构造单条 update 语句（支持复杂条件/字段）
        stmt = (
            update(ReportTemplateInterfaceInfo)
            .where(
                ReportTemplateInterfaceInfo.template_id == template_id,
                ReportTemplateInterfaceInfo.deleted == 0
            )
            .values(
                deleted=1,
                update_by=user_name,
                update_time=datetime.now()
            )
        )

        # 2. 异步执行单条 SQL
        await db.execute(stmt)

    @classmethod
    async def query_interface_Infos(cls, db: AsyncSession, template_id: int):
        assert template_id, "template_id is null"
        result = await db.execute(
            select(ReportTemplateInterfaceInfo).where(
                ReportTemplateInterfaceInfo.template_id == template_id,
                ReportTemplateInterfaceInfo.deleted == 0
            )
        )
        return result.scalars().all()

class ReportTemplateHistoryInfoDao:
       
    @classmethod
    async def create_histroy_info(cls, db: AsyncSession, model: ReportTemplateHistoryInfo):
        db.add(model)
        await db.flush()

    @classmethod
    async def query_report_template_history_list(cls, db: AsyncSession, id: int):
        assert id, "id is null"
        result = await db.execute(
            select(ReportTemplateHistoryInfo).where(
                ReportTemplateHistoryInfo.template_id == id,
                ReportTemplateHistoryInfo.deleted == 0
            ).order_by(ReportTemplateHistoryInfo.create_time.desc())
        )
        return result.scalars().all()

    @classmethod
    async def query_report_template_history_Info(cls, db: AsyncSession, history_id: int):
        assert id, "id is null"
        result = await db.execute(
            select(ReportTemplateHistoryInfo).where(
                ReportTemplateHistoryInfo.id == history_id,
                ReportTemplateHistoryInfo.deleted == 0
            )
        )
        return result.scalars().one_or_none()
