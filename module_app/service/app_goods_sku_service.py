from typing import Any, Dict
from pydantic import Field
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.dao.dict_dao import DictDataDao
from module_app.dao.app_goods_sky_dao import AppGoodsSkuDao
from module_app.entity.do.app_order_do import AppGoodsSku
from module_app.entity.vo.app_goods_vo import AppGoodsEditReqModel, AppGoodsInfoReqModel, AppGoodsResModel, AppGoodsSkuReqModel
from utils.common_util import AssertUtil, get_uuid
from utils.log_util import logger

class AppGoodsSkuService:

    @classmethod
    async def query_special_list(cls, db: AsyncSession):

        dict_data_list = await DictDataDao.query_dict_data_list(db, "goods_special_type")
        # dict_list = [item.__dict__ for item in dict_data_list]
        # # 格式化打印
        # import pprint
        # pprint.pprint(dict_list)
        if dict_data_list is None:
            return []
        result = [
            {"code": int(dict_data.dict_value), "value": dict_data.dict_label}
            for dict_data in dict_data_list
        ]
        return result
    

    @classmethod
    async def query_goods_list(cls, db: AsyncSession, model: AppGoodsSkuReqModel, is_page: bool = True):
        goods_list = await AppGoodsSkuDao.query_goods_list(db, model, is_page)
        return goods_list

    @classmethod
    async def query_goods_info(cls, db: AsyncSession, model: AppGoodsInfoReqModel):
        goods_info = await AppGoodsSkuDao.query_goods_info(db, model)
        # print(vars(goods_info)) # 打印对象的所有属性和值
        goods_info.days = goods_info.specs.get("vipRenewal", {}).get("days", 0) # 默认为0（根据业务需求调整）
        goods_info.months = goods_info.specs.get("months", 0) # 默认为0（根据业务需求调整）
        goods_info.addReportCount = goods_info.specs.get("addReportCount", 0)
        goods_info.addBusinessReportCount = goods_info.specs.get("addBusinessReportCount", 0)
        goods_info.addOtherReportCount = goods_info.specs.get("addOtherReportCount", 0)
        goods_info.special = goods_info.specs.get("special", 0)
        goods_info.detailImagesItems = goods_info.detail_images
        goods_info.mainImageItem = [ goods_info.main_image ]
        goods_info.detail_images = ",".join(goods_info.detail_images)
        goods_info.specs = None
        result = AppGoodsResModel.model_construct(
            **goods_info.__dict__
        )
        return result
    
    def map_obj(source_obj):
        """
        将源对象的属性映射到目标类的实例
        :param source_obj: 源对象（如数据库模型）
        :return: 目标类实例
        """
        # 获取源对象的所有属性字典
        if hasattr(source_obj, '__dict__'):
            source_dict = source_obj.__dict__.copy()
            # 移除 SQLAlchemy 内部属性（如 _sa_instance_state）
            source_dict.pop('_sa_instance_state', None)
        elif hasattr(source_obj, 'dict'):
            source_dict = source_obj.dict(exclude_unset=True)  # 适用于 Pydantic 模型
        else:
            raise ValueError("不支持的源对象类型")
        
        return source_dict

    @classmethod
    async def create_goods(cls, db: AsyncSession, model: AppGoodsEditReqModel, user_name: str):

        try:
            if model.id is None:
                await cls.__check_params(db, model, None)
                model.id=get_uuid()
                await AppGoodsSkuDao.create_sku(db, model, user_name)
            else:
                info = AppGoodsInfoReqModel(id=model.id)
                result = await AppGoodsSkuDao.query_goods_info(db, info)
                await cls.__check_params(db, model, result)
                app_goods_sku=model.model_dump(exclude_unset=True)
                app_goods_sku['update_by'] = user_name
                app_goods_sku['version'] = result.version
                await AppGoodsSkuDao.edit_sku(db, app_goods_sku)
            await db.commit()
        except Exception as e:
            await db.rollback()
            raise e
    
    @classmethod
    async def __check_params(cls, db: AsyncSession, model: AppGoodsEditReqModel, goodsDb: AppGoodsSku):
        quotient, remainder = divmod(model.months, 12)
        model.days = quotient * 365 + remainder * 30
        model.detail_images = model.detail_images.split(',') if model.detail_images else []
        if model.id is None: # 添加商品
            goodsCount = await AppGoodsSkuDao.query_goods_exist(db, model.title)
            if goodsCount > 0:
                raise ValueError("该商品已存在, 请修改商品名称")
        else: # 编辑商品
            if model.title != goodsDb.title:
                goodsCount = await AppGoodsSkuDao.query_goods_exist(db, model.title)
                if goodsCount > 0:
                    raise ValueError("该商品已存在, 请修改商品名称")

        if model.specs is None:
            model.specs = {}
        if model.days > 0:
            vipRenewal = {
                "days": model.days
            }
            model.specs["vipRenewal"] = vipRenewal
            model.specs["months"] = model.months
        if model.special > 0:
            model.specs["special"] = model.special
            if model.id is None: # 添加商品
                # 字典表查询特殊商品类型是否存在
                existCount = await DictDataDao.exist_dict_value_dao(db, "goods_special_type", model.special)
                if existCount == 0:
                    raise ValueError("该特殊商品类型不存在")
                
                # 商品表查询特殊商品是否存在
                count = await AppGoodsSkuDao.query_special_goods_exist(db, model.special)
                if count >= 1:
                    raise ValueError("该特殊商品已存在，如需修改请编辑商品")
            else: # 编辑商品
                if model.special != goodsDb.specs.get("special"):
                    # 字典表查询特殊商品类型是否存在
                    existCount = await DictDataDao.exist_dict_value_dao(db, "goods_special_type", model.special)
                    if existCount == 0:
                        raise ValueError("该特殊商品类型不存在")

                    # 商品表查询特殊商品是否存在
                    count = await AppGoodsSkuDao.query_special_goods_exist(db, model.special)
                    if count >= 1:
                        raise ValueError("该特殊商品已存在，如需修改请编辑商品")
        elif model.special < 0:
            raise ValueError("商品类型不正确")

        if model.addReportCount > 0:
            model.specs["addReportCount"] = model.addReportCount
        if model.addBusinessReportCount > 0:
            model.specs["addBusinessReportCount"] = model.addBusinessReportCount
        if model.addOtherReportCount > 0:
            model.specs["addOtherReportCount"] = model.addOtherReportCount
        
        # 计算商品原价
        benefit_config = {
            1: {'key': 'vip', 'price': 9.9},
            2: {'key': 'business', 'price': 2.9},
            3: {'key': 'finance', 'price': 9.9},
            4: {'key': 'other', 'price': 9.9},
        }

        model.origin_price = model.months * benefit_config[1]["price"] + \
            model.addReportCount * benefit_config[3]["price"] + \
                model.addBusinessReportCount * benefit_config[2]["price"] + \
                    model.addOtherReportCount * benefit_config[4]["price"]

