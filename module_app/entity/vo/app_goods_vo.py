from decimal import Decimal
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel
from module_admin.annotation.pydantic_annotation import as_query
from module_admin.entity.vo.common_vo import BasePageModel


@as_query
class AppGoodsSkuReqModel(BasePageModel):
    title: Optional[str] = Field(default=None, description='商品名称')

class AppGoodsInfoReqModel(BaseModel):
    id: str = Field(..., description='商品ID')

class AppGoodsCreateReqModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    title: str = Field(..., min_length=1, max_length=128, description='商品名称（必填）')
    subtitle: Optional[str] = Field(default=None, max_length=256, description='商品副标题（不超过256字）')
    main_image: str = Field(..., min_length=1, max_length=512, description='商品主图URL（必填）')
    detail_images: Optional[Any] = Field(default=None, description='商品详情图URL列表（可选）')

    category_id: int = Field(default=0, description='商品分类ID（可选）')
    status: Optional[int] = Field(default=0, description='商品状态：0-未上架，1-已上架，2-已下架（默认0）')
    price: Decimal = Field(..., gt=0, description='商品价格（单位：元，必须大于0）')
    origin_price: Optional[Decimal] = Field(default=None, description='商品原价（单位：元）')
    stock: int = Field(default=0, ge=0, description='库存数量（默认为0）')
    special: int = Field(default=0, description='商品类型（1：工商；2：融资；3：其它；30：月卡；365：年卡）')
    days: int = Field(default=0, ge=0, description='会员天数')
    months: int = Field(default=0, ge=0, description='会员权益(月)')
    addReportCount: int = Field(default=0, ge=0, description='融资报告数量（默认为0）')
    addOtherReportCount: int = Field(default=0, ge=0, description='其他报告数量（默认为0）')
    addBusinessReportCount: int = Field(default=0, ge=0, description='工商报告数量（默认为0）')
    specs: Optional[dict] = Field(
        default=None,
        description='商品规格信息（JSON格式，如{"颜色": ["红","蓝"], "尺寸": ["S","M"]}）'
    )

class AppGoodsResModel(AppGoodsCreateReqModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    id: Optional[str] = Field(default=None, description='商品ID')
    detailImagesItems: Optional[list[str]] = Field(default=None, description='商品详情图URL列表（数组回显用）')
    mainImageItem: Optional[list[str]] = Field(default=None, description='商品主图URL（数组回显用）')

class AppGoodsEditReqModel(AppGoodsCreateReqModel):
    id: Optional[str] = Field(default=None, description='商品ID')
    
