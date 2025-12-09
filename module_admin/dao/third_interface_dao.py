from datetime import datetime
from typing import List, Set
from sqlalchemy import String, and_, cast, func, literal, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from module_admin.entity.do.third_interface_do import ThirdTycInterfaceBaseInfo, ThirdTycInterfaceDetailInfo, \
    ThirdTycInterfaceExtendInfo, ThirdTycReturnFieldInfo, ThirdWfqInterfaceBaseInfo, ThirdWfqInterfaceDetailInfo, \
    ThirdWfqReturnFieldInfo
from module_admin.entity.vo.data_manage_vo import TycInterfaceListReqModel, TycInterfaceListResModel, \
    WfqInterfaceListReqModel, WfqInterfaceListResModel
from module_admin.entity.vo.report_template_vo import InterfaceListReqModel, InterfaceListResModel
from module_admin.entity.vo.tyc_parent_vo import TycExtendInfo, TycParentDetailInfo, TycParentInfo
from module_admin.entity.vo.wfq_vo import WfqBaseInfo, WfqDetailInfo
from utils.page_util import PageRespModel, PageUtil


class ThirdTycInterfaceBaseInfoDao:

    @classmethod
    async def create_tyc(cls, db: AsyncSession, model: TycParentInfo, user_name: str):
        tycParentInfo = ThirdTycInterfaceBaseInfo(
            **model.model_dump(),
            create_by=user_name, update_by=user_name,
            create_time=datetime.now(),
            update_time=datetime.now()
        )
        db.add(tycParentInfo)
        await db.flush()

    @classmethod
    async def query_tyc_interface_type_list(cls, db: AsyncSession):
        # 获得所有的接口大分类
        result = await db.execute(
            select(ThirdTycInterfaceBaseInfo).where(
                and_(
                    ThirdTycInterfaceBaseInfo.deleted == 0,
                    ThirdTycInterfaceBaseInfo.parent_id.is_(None)
                )
            )
        )
        tycTypeInfos = result.scalars().all()
        dictResult = {
            item.oid: item.fname for item in tycTypeInfos if item.oid is not None
        }
        return dictResult

    @classmethod
    async def query_all_tyc_interface_list(cls, db: AsyncSession):
        # 获得所有的接口
        result = await db.execute(
            select(ThirdTycInterfaceBaseInfo).where(
                ThirdTycInterfaceBaseInfo.deleted == 0,
                ThirdTycInterfaceBaseInfo.status == 0
            )
        )
        return result.scalars().all()

    @classmethod
    async def query_tyc_interface_list(cls, db: AsyncSession,
                                       model: TycInterfaceListReqModel,
                                       dictResult: dict,
                                       is_page: bool = True):
        cond = [
            ThirdTycInterfaceBaseInfo.deleted == 0,
            ThirdTycInterfaceBaseInfo.parent_id.is_not(None)
        ]

        if model.name:
            cond.append(
                ThirdTycInterfaceBaseInfo.fname.like(func.concat("%", model.name, "%"))
            )

        query = select(ThirdTycInterfaceBaseInfo).where(
            *cond
        ).order_by(ThirdTycInterfaceBaseInfo.id)

        def callback(result: List[TycInterfaceListResModel]):
            tycInterfaceList = [TycInterfaceListResModel.model_construct(**x.__dict__) for x in result]
            if not tycInterfaceList:
                tycInterfaceList = []

            for item in tycInterfaceList:
                # DOTO: 需要统计，临时设置为0
                item.count = 0
                item.status = item.status == 0
                item.type = dictResult[item.parent_id]
                if item.oid in [1117, 426]:
                    item.specialSign = True

            return tycInterfaceList

        return await PageUtil.paginate(db, query, model.page_num, model.page_size, is_page, row_callback=callback)

    @classmethod
    async def query_tyc_interface_info(cls, db: AsyncSession, showId: str):
        assert showId, "showId is null"
        result = await db.execute(
            select(ThirdTycInterfaceBaseInfo).where(
                and_(
                    ThirdTycInterfaceBaseInfo.deleted == 0,
                    ThirdTycInterfaceBaseInfo.show_id == showId
                )
            )
        )
        tycTypeInfo = result.scalars().one_or_none()
        return tycTypeInfo

    @classmethod
    async def query_tyc_interface_parent_id(cls, db: AsyncSession, oid: int):
        assert oid, "oid is null"
        result = await db.execute(
            select(ThirdTycInterfaceBaseInfo).where(
                ThirdTycInterfaceBaseInfo.oid == oid
            )
        )
        tycInfo = result.scalars().one_or_none()
        return tycInfo

    @classmethod
    async def edit_tyc(cls, db: AsyncSession, tycBaseInfo: dict, userName: str) -> None:
        assert "id" in tycBaseInfo, "id is required"
        if "update_time" not in tycBaseInfo:
            tycBaseInfo["update_time"] = datetime.now()
        if "update_by" not in tycBaseInfo:
            tycBaseInfo["update_by"] = userName
        await db.execute(update(ThirdTycInterfaceBaseInfo), [tycBaseInfo])

    @classmethod
    async def query_tyc_interface_list_oids(cls, db: AsyncSession, oids: List[int]):
        result = await db.execute(
            select(ThirdTycInterfaceBaseInfo).where(
                ThirdTycInterfaceBaseInfo.oid.in_(oids),
                ThirdTycInterfaceBaseInfo.deleted == 0,
                ThirdTycInterfaceBaseInfo.status == 0
            )
        )
        tyc_info_list = result.scalars().all()
        return tyc_info_list

class ThirdTycInterfaceDetailInfoDao:

    @classmethod
    async def create_tyc_detail(cls, db: AsyncSession, model: TycParentDetailInfo):
        tycParentDetailInfo = ThirdTycInterfaceDetailInfo(
            **model.model_dump()
        )
        db.add(tycParentDetailInfo)
        await db.flush()

    @classmethod
    async def query_tyc_interface_detail_info(cls, db: AsyncSession, oid: int):
        assert oid, "oid is null"
        result = await db.execute(
            select(ThirdTycInterfaceDetailInfo).where(
                ThirdTycInterfaceDetailInfo.fid == oid
            )
        )
        tycDetailInfo = result.scalars().one_or_none()
        return tycDetailInfo

class ThirdTycReturnFieldInfoDao:

    @classmethod
    async def create_tyc_field(cls, db: AsyncSession, tycFieldInfos: List[ThirdTycReturnFieldInfo]):
        db.add_all(tycFieldInfos)
        await db.flush()

    @classmethod
    async def query_tyc_field_list(cls, db: AsyncSession, oid: int):
        assert oid, "oid is null"
        result = await db.execute(
            select(ThirdTycReturnFieldInfo).where(
                ThirdTycReturnFieldInfo.oid == oid,
                ThirdTycReturnFieldInfo.deleted == 0
            ).order_by(ThirdTycReturnFieldInfo.id)
        )
        tycFieldList = result.scalars().all()
        return tycFieldList

    @classmethod
    async def query_tyc_special_field_list(cls, db: AsyncSession, oid: int, extend: str):
        assert oid, "oid is null"
        result = await db.execute(
            select(ThirdTycReturnFieldInfo).where(
                ThirdTycReturnFieldInfo.oid == oid,
                ThirdTycReturnFieldInfo.extend_info == extend,
                ThirdTycReturnFieldInfo.deleted == 0
            ).order_by(ThirdTycReturnFieldInfo.id)
        )
        tycFieldList = result.scalars().all()
        return tycFieldList

    @classmethod
    async def query_valid_tyc_field_Info(cls, db: AsyncSession, oid: int, fields: List[str]):
        assert oid, "oid is null"
        if fields:
            if "_child" not in fields:
                fields.append("_child")
        else:
            fields.append("_child")
        result = await db.execute(
            select(ThirdTycReturnFieldInfo).where(
                ThirdTycReturnFieldInfo.oid == oid,
                ThirdTycReturnFieldInfo.status == 0,
                ThirdTycReturnFieldInfo.deleted == 0,
                ThirdTycReturnFieldInfo.parent_id.is_not(None),
                ThirdTycReturnFieldInfo.name.not_in(fields),
                ThirdTycReturnFieldInfo.remark.is_not(None),
                ThirdTycReturnFieldInfo.remark != ""
            ).order_by(ThirdTycReturnFieldInfo.id)
        )
        tycFieldInfos = result.scalars().all()
        return tycFieldInfos

    @classmethod
    async def query_tyc_field_Info(cls, db: AsyncSession, ids: List[str]):
        assert ids, "ids is null"
        result = await db.execute(
            select(ThirdTycReturnFieldInfo).where(
                ThirdTycReturnFieldInfo.id.in_(ids),
                ThirdTycReturnFieldInfo.deleted == 0
            )
        )
        tycFieldInfos = result.scalars().all()
        return tycFieldInfos

    @classmethod
    async def batch_upd_tyc_field_status(cls, db: AsyncSession,
                                         ids: List[str],
                                         user_name: str,
                                         upd_status: int):
        # 1. 构造单条 update 语句（支持复杂条件/字段）
        stmt = (
            update(ThirdTycReturnFieldInfo)
            .where(ThirdTycReturnFieldInfo.id.in_(ids))  # 主键匹配
            .values(
                status=upd_status,
                update_by=user_name,
                update_time=datetime.now()
            )
        )

        # 2. 异步执行单条 SQL
        await db.execute(stmt)

    @classmethod
    async def batch_upd_tyc_field_full_key(cls, db: AsyncSession,
                                           info: dict):
        assert "id" in info, "id is required"
        await db.execute(update(ThirdTycReturnFieldInfo), [info])

class ThirdTycInterfaceExtendInfoDao:

    @classmethod
    async def create_tyc_extend(cls, db: AsyncSession, model: TycExtendInfo):
        tycExtendInfo = ThirdTycInterfaceExtendInfo(
            **model.model_dump()
        )
        db.add(tycExtendInfo)
        await db.flush()

class ThirdWfqInterfaceBaseInfoDao:

    @classmethod
    async def create_wfq(cls, db: AsyncSession, model: WfqBaseInfo, user_name: str):
        wfqBaseInfo = ThirdWfqInterfaceBaseInfo(
            **model.model_dump(),
            create_by=user_name, update_by=user_name,
            create_time=datetime.now(),
            update_time=datetime.now()
        )
        db.add(wfqBaseInfo)
        await db.flush()

    @classmethod
    async def edit_wfq(cls, db: AsyncSession, wfq_base_info: dict, user_name: str) -> None:
        assert "id" in wfq_base_info, "id is required"
        if "update_time" not in wfq_base_info:
            wfq_base_info["update_time"] = datetime.now()
        if "update_by" not in wfq_base_info:
            wfq_base_info["update_by"] = user_name
        await db.execute(update(ThirdWfqInterfaceBaseInfo), [wfq_base_info])

    @classmethod
    async def query_wfq_base_info_by_product_code(cls, db: AsyncSession, product_code: str):
        assert product_code, "query product_code is required"
        result = await db.execute(
            select(ThirdWfqInterfaceBaseInfo).where(
                and_(
                    ThirdWfqInterfaceBaseInfo.product_code == product_code,
                    ThirdWfqInterfaceBaseInfo.oid.is_(None),
                    or_(
                        ThirdWfqInterfaceBaseInfo.api_code.is_(None),
                        ThirdWfqInterfaceBaseInfo.api_code == ""
                    )
                )
            )
        )
        wfq_base_info = result.scalars().one_or_none()
        return wfq_base_info

    @classmethod
    async def query_wfq_interface_type_list(cls, db: AsyncSession):
        # 获得所有的接口大分类
        result = await db.execute(
            select(ThirdWfqInterfaceBaseInfo).where(
                and_(
                    ThirdWfqInterfaceBaseInfo.deleted == 0,
                    or_(
                        ThirdWfqInterfaceBaseInfo.api_code.is_(None),
                        ThirdWfqInterfaceBaseInfo.api_code == ""
                    )
                )
            )
        )
        wfqTypeInfos = result.scalars().all()
        dictResult = {
            item.product_code: item.product_name for item in wfqTypeInfos if item.product_code is not None
        }
        return dictResult

    @classmethod
    async def query_all_wfq_interface_list(cls, db: AsyncSession):
        # 获得所有的接口
        result = await db.execute(
            select(ThirdWfqInterfaceBaseInfo).where(
                ThirdWfqInterfaceBaseInfo.deleted == 0,
                ThirdWfqInterfaceBaseInfo.status == 0
            )
        )
        return result.scalars().all()

    @classmethod
    async def query_wfq_interface_list(cls, db: AsyncSession,
                                       model: WfqInterfaceListReqModel,
                                       specialList: dict,
                                       is_page: bool = True):
        cond = [
            ThirdWfqInterfaceBaseInfo.deleted == 0,
            ThirdWfqInterfaceBaseInfo.api_code.is_not(None),
            ThirdWfqInterfaceBaseInfo.api_code != ""
        ]

        if model.name:
            cond.append(
                ThirdWfqInterfaceBaseInfo.name.like(func.concat("%", model.name, "%"))
            )

        query = select(ThirdWfqInterfaceBaseInfo).where(
            *cond
        ).order_by(ThirdWfqInterfaceBaseInfo.id)

        def callback(result: List[WfqInterfaceListResModel]):
            wfqInterfaceList = [WfqInterfaceListResModel.model_construct(**x.__dict__) for x in result]
            if not wfqInterfaceList:
                wfqInterfaceList = []

            for item in wfqInterfaceList:
                # DOTO: 需要统计，临时设置为0
                item.count = 0
                item.status = item.status == 0
                item.specialSign = True if item.api_code in specialList else False

            return wfqInterfaceList

        return await PageUtil.paginate(db, query, model.page_num, model.page_size, is_page, row_callback=callback)

    @classmethod
    async def query_wfq_interface_info(cls, db: AsyncSession, showId: str):
        assert showId, "query showId is required"
        result = await db.execute(
            select(ThirdWfqInterfaceBaseInfo).where(
                ThirdWfqInterfaceBaseInfo.show_id == showId,
                ThirdWfqInterfaceBaseInfo.deleted == 0
            )
        )
        wfqBaseInfo = result.scalars().one_or_none()
        return wfqBaseInfo

    @classmethod
    async def query_wfq_interface_parent_id(cls, db: AsyncSession, api_code: str):
        assert api_code, "query api_code is required"
        result = await db.execute(
            select(ThirdWfqInterfaceBaseInfo).where(
                ThirdWfqInterfaceBaseInfo.api_code == api_code
            )
        )
        wfqBaseInfo = result.scalars().one_or_none()
        return wfqBaseInfo


class ThirdWfqInterfaceDetailInfoDao:

    @classmethod
    async def create_wfq_detail(cls, db: AsyncSession, model: WfqDetailInfo):
        wfqDetailInfo = ThirdWfqInterfaceDetailInfo(
            **model.model_dump()
        )
        db.add(wfqDetailInfo)
        await db.flush()

    @classmethod
    async def query_wfq_interface_detail_info(cls, db: AsyncSession, apiCode: str):
        assert apiCode, "query apiCode is null"
        result = await db.execute(
            select(ThirdWfqInterfaceDetailInfo).where(
                ThirdWfqInterfaceDetailInfo.api_code == apiCode
            )
        )
        wfqDetailInfo = result.scalars().one_or_none()
        return wfqDetailInfo


class ThirdWfqReturnFieldInfoDao:

    @classmethod
    async def create_wfq_field(cls, db: AsyncSession, wfqFieldInfo: List[ThirdWfqReturnFieldInfo]):
        db.add_all(wfqFieldInfo)
        await db.flush()

    @classmethod
    async def query_wfq_field_list(cls, db: AsyncSession, apiCode: str):
        assert apiCode, "query apiCode is null"
        result = await db.execute(
            select(ThirdWfqReturnFieldInfo).where(
                ThirdWfqReturnFieldInfo.api_code == apiCode,
                ThirdWfqReturnFieldInfo.deleted == 0
            ).order_by(ThirdWfqReturnFieldInfo.id)
        )
        wfqFieldList = result.scalars().all()
        return wfqFieldList

    @classmethod
    async def query_wfq_root_field_list(cls, db: AsyncSession, apiCode: str):
        assert apiCode, "query apiCode is null"
        result = await db.execute(
            select(ThirdWfqReturnFieldInfo).where(
                and_(
                    ThirdWfqReturnFieldInfo.api_code == apiCode,
                    ThirdWfqReturnFieldInfo.deleted == 0,
                    or_(
                        ThirdWfqReturnFieldInfo.parent_id.is_(None),
                        ThirdWfqReturnFieldInfo.parent_id == ""
                    )
                )
            ).order_by(ThirdWfqReturnFieldInfo.id)
        )
        wfqRootFieldList = result.scalars().all()
        return wfqRootFieldList

    @classmethod
    async def query_wfq_field_list_byIds(cls, db: AsyncSession, apiCode: str, ids: List):
        assert apiCode, "query apiCode is null"
        assert ids, "query ids is null"
        result = await db.execute(
            select(ThirdWfqReturnFieldInfo).where(
                ThirdWfqReturnFieldInfo.api_code == apiCode,
                ThirdWfqReturnFieldInfo.deleted == 0,
                ThirdWfqReturnFieldInfo.parent_id.in_(ids)
            ).order_by(ThirdWfqReturnFieldInfo.id)
        )
        wfqFieldList = result.scalars().all()
        return wfqFieldList

    @classmethod
    async def query_wfq_field_Info(cls, db: AsyncSession, ids: List[str]):
        assert ids, "ids is null"
        result = await db.execute(
            select(ThirdWfqReturnFieldInfo).where(
                ThirdWfqReturnFieldInfo.id.in_(ids),
                ThirdWfqReturnFieldInfo.deleted == 0
            )
        )
        wfqFieldInfos = result.scalars().all()
        return wfqFieldInfos

    @classmethod
    async def batch_upd_wfq_field_status(cls, db: AsyncSession,
                                         ids: List[str],
                                         user_name: str,
                                         upd_status: int):
        # 1. 构造单条 update 语句（支持复杂条件/字段）
        stmt = (
            update(ThirdWfqReturnFieldInfo)
            .where(ThirdWfqReturnFieldInfo.id.in_(ids))  # 主键匹配
            .values(
                status=upd_status,
                update_by=user_name,
                update_time=datetime.now()
            )
        )

        # 2. 异步执行单条 SQL
        await db.execute(stmt)


class InterfaceInfoDao:

    @classmethod
    async def query_interface_list_by_param(cls, db: AsyncSession,
                                            model: InterfaceListReqModel,
                                            favorites_map: dict,
                                            is_page: bool = True) -> PageRespModel[InterfaceListResModel]:
        # 1. 给表起别名（左连接自身用）
        tyc = aliased(ThirdTycInterfaceBaseInfo, name="tyc")
        tyc_l = aliased(ThirdTycInterfaceBaseInfo, name="tyc_l")
        wfq = aliased(ThirdWfqInterfaceBaseInfo, name="wfq")

        # 2. 构造第一个查询（WFQ 表查询）
        query_wfq = select(
            literal("WFQ").label("interface_resource"),  # 固定字符串 'WFQ'
            wfq.product_code.label("interface_type_code"),
            wfq.product_name.label("interface_type_name"),
            wfq.api_code.label("interface_id"),
            wfq.name.label("interface_name"),
            wfq.api_desc.label("interface_desc"),
            wfq.req_method.label("interface_method"),
            wfq.show_id.label("show_id"),
            wfq.id
        ).where(
            wfq.deleted == 0,
            wfq.status == 0,
            or_(
                wfq.api_code.is_not(None),
                wfq.api_code != ""
            ),
            # 模糊查询：name 或 api_desc 包含 keyword
            or_(
                wfq.name.ilike(func.concat("%", model.keyword, "%")),  # ilike 忽略大小写（like 区分大小写）
                wfq.api_desc.ilike(func.concat("%", model.keyword, "%"))
            )
        ).order_by(wfq.id)

        # 3. 构造第二个查询（TYC 表查询，含左连接和类型转换）
        query_tyc = select(
            literal("TYC").label("interface_resource"),  # 固定字符串 'TYC'
            cast(tyc.parent_id, String).label("interface_type_code"),
            tyc_l.fname.label("interface_type_name"),
            cast(tyc.oid, String).label("interface_id"),
            tyc.fname.label("interface_name"),
            tyc.fdesc.label("interface_desc"),
            tyc.fmethod.label("interface_method"),
            tyc.show_id.label("show_id"),
            tyc.id
        ).join(
            tyc_l,
            and_(
                tyc_l.oid == tyc.parent_id,
                tyc_l.parent_id.is_(None)
            ),
            isouter=True
        ).where(
            tyc.deleted == 0,
            tyc.status == 0,
            tyc.parent_id.is_not(None),
            # 模糊查询：fname 或 fdesc 包含 keyword
            or_(
                tyc.fname.ilike(func.concat("%", model.keyword, "%")),
                tyc.fdesc.ilike(func.concat("%", model.keyword, "%"))
            )
        ).order_by(tyc.id)

        # 4. 合并两个查询（UNION 去重，UNION ALL 保留重复，按需选择）
        query = query_tyc.union(query_wfq)  # 等价于 SQL 的 UNION

        def callback(result: List[InterfaceListResModel]):
            interfaceList = [InterfaceListResModel.model_construct(**x._asdict()) for x in result]
            if not interfaceList:
                interfaceList = []

            for item in interfaceList:
                item.is_favorites = favorites_map.get(item.interface_id, False)
                if not item.interface_desc:
                    item.interface_desc = item.interface_name
                # TODO:之后有内容需要修改，临时赋值
                item.interface_count = 0
                item.interface_keyWord = ["TYC", "基本接口"] if item.interface_id.isdigit() else []

            return interfaceList

        return await PageUtil.paginate(db, query, model.page_num, model.page_size, is_page, row_callback=callback)
