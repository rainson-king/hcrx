from datetime import datetime
from typing import List
from sqlalchemy import Integer, cast, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from module_app.entity.do.app_order_do import AppGoodsSku
from module_app.entity.vo.app_goods_vo import AppGoodsCreateReqModel, AppGoodsEditReqModel, AppGoodsInfoReqModel, AppGoodsResModel, AppGoodsSkuReqModel
from utils.common_util import get_uuid
from utils.page_util import PageUtil

class AppGoodsSkuDao:

    @classmethod
    async def create_sku(cls, db: AsyncSession, model: AppGoodsEditReqModel, user_name: str):
        goods = AppGoodsSku(
            **model.model_dump(exclude={'special','days','addReportCount','addOtherReportCount','addBusinessReportCount', 'months'}),
            create_by=user_name, update_by=user_name
        )
        db.add(goods)
        await db.flush()

    @classmethod
    async def edit_sku(cls, db: AsyncSession, app_goods_sku: dict) -> None:
        assert 'id' in app_goods_sku, 'id is required'
        if 'update_time' not in app_goods_sku:
            app_goods_sku['update_time'] = datetime.now()
        await db.execute(update(AppGoodsSku), [app_goods_sku])

    @classmethod
    async def query_goods_list(cls, db: AsyncSession, model: AppGoodsSkuReqModel, is_page: bool = True):
        assert model, 'query is required'
        query = select(AppGoodsSku).where(
            AppGoodsSku.title.like(f"%{model.title}%") if model.title else True
        ).order_by(AppGoodsSku.create_time.desc())

        def callback(result: List[AppGoodsSku]):

            goods_list = [AppGoodsResModel.model_construct(**x.__dict__) for x in result]
            for item in goods_list:
                item.days = item.specs.get("vipRenewal", {}).get("days", 0) # 默认为0（根据业务需求调整）
                item.addReportCount = item.specs.get("addReportCount", 0)
                item.months = item.specs.get("months", 0)
                item.addBusinessReportCount = item.specs.get("addBusinessReportCount", 0)
                item.addOtherReportCount = item.specs.get("addOtherReportCount", 0)
                item.special = item.specs.get("special", 0)
                item.detailImagesItems = item.detail_images
                item.detail_images = ",".join(item.detail_images)
                item.mainImageItem = [ item.main_image ]
                item.specs = None
            return goods_list

        return await PageUtil.paginate(db, query, model.page_num, model.page_size, is_page, row_callback=callback)

    @classmethod
    async def query_goods_info(cls, db: AsyncSession, model: AppGoodsInfoReqModel):
        assert model, 'query is required'
        result = await db.execute(select(AppGoodsSku)
                .where(AppGoodsSku.id == model.id))
        goods_info = result.scalars().one()
        return goods_info

    @classmethod
    async def query_special_goods_exist(cls, db: AsyncSession, special: int):
        result = await db.execute(select(func.count(AppGoodsSku.id))
                                  .where(cast(func.json_extract_path_text(AppGoodsSku.specs, 'special'),
                                              Integer) == special))
        count = result.scalar()
        return count

    @classmethod
    async def query_goods_exist(cls, db: AsyncSession, title: str):
        result = await db.execute(select(func.count(AppGoodsSku.id))
                                  .where(AppGoodsSku.title == title))
        count = result.scalar()
        return count
