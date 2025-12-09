from typing import Any, List, Literal, Optional, Union
from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

from module_admin.annotation.pydantic_annotation import as_query
from module_admin.entity.vo.common_vo import BasePageModel


class ChildrenModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    interface_resource: Optional[str] = Field(default=None, description="接口来源（WFQ：微风企；TYC：天眼查）")
    interface_id: Optional[str] = Field(default=None, description="接口id")
    label: Optional[str] = Field(default=None, description="接口名称")


class InterfaceResModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    interface_resource: Optional[str] = Field(default=None, description="接口来源（WFQ：微风企；TYC：天眼查）")
    interface_id: Optional[str] = Field(default=None, description="接口大分类id")
    label: Optional[str] = Field(default=None, description="接口大分类名称")
    count: Optional[int] = Field(default=None, description="该分类下的接口数")
    children: Optional[List[ChildrenModel]] = Field(default=None, description="接口大分类名称")


class FavoritesResModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    id: Optional[int] = Field(default=None, description="主键ID")
    interface_resource: Optional[str] = Field(default=None, description="接口来源（WFQ：微风企；TYC：天眼查）")
    interface_id: Optional[str] = Field(default=None, description="接口id")
    interface_name: Optional[str] = Field(default=None, description="接口名称")


class FavoritesReqModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    interface_id: str = Field(..., description="接口id")
    is_favorites: Any = Field(..., description="是否是我的收藏（true：是；false：否）")


class InterfaceListResModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    interface_resource: Optional[str] = Field(default=None, description="接口来源（WFQ：微风企；TYC：天眼查）")
    interface_type_code: Optional[str] = Field(default=None, description="接口分类code")
    interface_type_name: Optional[str] = Field(default=None, description="接口分类name")
    interface_id: Optional[str] = Field(default=None, description="接口id")
    interface_name: Optional[str] = Field(default=None, description="接口名称")
    interface_desc: Optional[str] = Field(default=None, description="接口描述")
    interface_method: Optional[str] = Field(default=None, description="接口请求方法")
    interface_keyWord: Optional[Any] = Field(default=None, description="接口关键字")
    interface_count: Optional[int] = Field(default=None, description="调用次数")
    show_id: Optional[str] = Field(default=None, description="数据接口编号")
    is_favorites: Optional[Any] = Field(default=None, description="是否是我的收藏（true：是；false：否）")
    id: Optional[int] = Field(default=None, description="表id（排序用）", exclude=True)


@as_query
class InterfaceListReqModel(BasePageModel):
    keyword: str = Field(..., description="接口名称，接口描述，关键词")


@as_query
class ReportTemplateListReqModel(BasePageModel):
    name: Optional[str] = Field(default=None, description="模板名称")
    type: Optional[str] = Field(default=None,
                                description="查询类型（不传查询全部；config：查询已配置的；unconfig：查询未配置的）")


class ReportTemplateListResModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    id: Optional[int] = Field(default=None, description="历史记录id")
    template_id: Optional[int] = Field(default=None, description="模板id")
    template_name: Optional[str] = Field(default=None, description="模板名称")
    template_desc: Optional[str] = Field(default=None, description="模板描述")
    interface_count: Optional[int] = Field(default=None, description="数据接口的数量")
    template_status: Optional[int] = Field(default=None, description="模板状态（0：未配置；1：已配置）")
    template_status_name: Optional[str] = Field(default=None, description="模板状态（0：未配置；1：已配置）")
    open_port: Optional[int] = Field(default=None, description="开放端口（1：移动端；2：PC；3：移动端/PC）")
    open_port_name: Optional[str] = Field(default=None, description="开放端口（1：移动端；2：PC；3：移动端/PC）")
    status: Optional[Any] = Field(default=None, description="状态（true：启用；false：停用）")


class UpdReportTempReqModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    id: int = Field(..., description="表id")
    status: Any = Field(..., description="状态（true：启用；false：停用）")


class TemplateConfigModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    report_show_type: Optional[int] = Field(default=None, description="报告呈现方式（1：紧凑型）")
    cover_url: Optional[str] = Field(default=None, description="封面图片URL")
    background_transparency: Optional[int] = Field(default=None, description="背景透明度（不带%的数字）")
    logo_url: Optional[str] = Field(default=None, description="logo图片URL")
    logo_location: Optional[str] = Field(default=None, description="logo位置(left:左上角;center:居中;right:右上角)")
    logo_size: Optional[int] = Field(default=None, description="logo大小（单位px）")
    title: Optional[str] = Field(default=None, description="标题")
    title_x: Optional[int] = Field(default=None, description="标题X轴开始位置")
    title_y: Optional[int] = Field(default=None, description="标题y轴开始位置")
    title_size: Optional[int] = Field(default=None, description="标题大小（单位px）")
    title_color: Optional[str] = Field(default=None, description="标题颜色")
    company_name: Optional[str] = Field(default=None, description="公司名称")
    company_size: Optional[int] = Field(default=None, description="公司名称字号，单位px")
    company_x: Optional[int] = Field(default=None, description="公司X轴开始位置")
    company_y: Optional[int] = Field(default=None, description="公司y轴开始位置")
    company_color: Optional[str] = Field(default=None, description="公司颜色")
    bottom_company_name: Optional[str] = Field(default=None, description="底部检测公司名称")
    bottom_company_x: Optional[int] = Field(default=None, description="底部检测公司X轴开始位置")
    bottom_company_y: Optional[int] = Field(default=None, description="底部检测公司y轴开始位置")
    bottom_company_prefix: Optional[str] = Field(default=None, description="底部检测公司前缀")
    bottom_report_time_format: Optional[str] = Field(default=None, description="底部报告生成时间格式")
    bottom_report_time_x: Optional[int] = Field(default=None, description="底部报告生成时间X轴开始位置")
    bottom_report_time_y: Optional[int] = Field(default=None, description="底部报告生成时间y轴开始位置")
    bottom_report_time_prefix: Optional[str] = Field(default=None, description="底部报告生成时间前缀")
    theme_color: Optional[str] = Field(default=None, description="主题颜色")
    page_head_style: Optional[int] = Field(default=None, description="页头样式（1：样式1；2：样式2；3：样式3；4：自定义样式）")
    watermark_status: Optional[int] = Field(default=None, description="水印状态（1：开启；0：关闭）")
    watermark_size: Optional[int] = Field(default=None, description="水印大小（1：小；2：中；3：大）")
    watermark_logo: Optional[Any] = Field(default=None, description="是否启用logo作为水印（true：启用；false：不启用）")
    page_num_status: Optional[int] = Field(default=None, description="页码状态（1：开启；0：关闭）")
    page_num_location: Optional[str] = Field(default=None, description="页码位置(center:底部居中;right:右下角)")
    table_color_type: Optional[int] = Field(default=None, description="表格颜色类型（1：按主题色；2：自定义颜色）")
    table_custom_color: Optional[str] = Field(default=None, description="表格自定义颜色")
    table_style: Optional[int] = Field(default=None, description="表格样式（1：默认分割；2：行渐变色）")


class ChildModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    interface_resource: Optional[str] = Field(default=None, description="接口来源（WFQ：微风企；TYC：天眼查）")
    id: Optional[str] = Field(default=None, description="接口id")
    label: Optional[str] = Field(default=None, description="接口名称")
    interface_type_code: Optional[str] = Field(default=None, description="接口大分类id")
    interface_type_name: Optional[str] = Field(default=None, description="接口大分类名称")
    interface_desc: Optional[str] = Field(default=None, description="接口描述")
    interface_data_show_type: Optional[str] = Field(default=None,
                                                    description="接口数据PDF展示类型（text：文本；table：表格；barChart：柱状图；pieChart：饼状图；lineChart：折线图）")
    interface_select: Optional[bool] = Field(default=False, description="是否被选中（true：选中；false：未选中）")


class InterfaceModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    interface_resource: Optional[str] = Field(default=None, description="接口来源（WFQ：微风企；TYC：天眼查）")
    id: Optional[str] = Field(default=None, description="接口大分类id")
    label: Optional[str] = Field(default=None, description="接口大分类名称")
    children: Optional[List[ChildModel]] = Field(default=None, description="接口大分类名称")


class ReportTempReqModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    id: Optional[int] = Field(default=None, description="表id")
    template_name: str = Field(..., description="模板名称")
    template_desc: Optional[str] = Field(default=None, description="模板描述")
    template_resource: Optional[Literal[1, 2]] = Field(default=1, description="模板来源(1:空白模板；2：从现有模板复制的)")
    sel_template_id: Optional[int] = Field(default=0, description="复制的模板id")
    left_sel_info: Optional[List[InterfaceModel]] = Field(default=[], description="左侧数据选择模块信息")
    right_show_sort_info: Optional[List[InterfaceModel]] = Field(default=[], description="右侧数据选择模块展示顺序信息")


class ReportTempConfigReqModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    template_id: int = Field(..., description="模板id")
    report_template_config_info: Union[dict, TemplateConfigModel] = Field(default={},
                                                                          description="报告页面整体配置信息")


class ReportTemplateInfoResModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    id: Optional[int] = Field(default=None, description="表id")
    template_name: Optional[str] = Field(default=None, description="模板名称")
    template_desc: Optional[str] = Field(default=None, description="模板描述")
    template_resource: Optional[int] = Field(default=0, description="模板来源(1:空白模板；2：从现有模板复制的)")
    sel_template_id: Optional[int] = Field(default=0, description="复制的模板id")
    left_sel_info: Optional[List[InterfaceModel]] = Field(default=[], description="左侧数据选择模块信息")
    right_show_sort_info: Optional[List[InterfaceModel]] = Field(default=[], description="右侧数据选择模块展示顺序信息")
    report_template_config_info: Union[dict, TemplateConfigModel] = Field(default={},
                                                                          description="报告页面整体配置信息")


class TextTypeModel(BaseModel):
    label: Optional[str] = Field(default=None, description="对应名称")
    value: Optional[str] = Field(default=None, description="对应内容")


class TableHeadModel(BaseModel):
    prop: Optional[str] = Field(default=None, description="字段")
    label: Optional[str] = Field(default=None, description="字段对应名称")


class TableTypeModel(BaseModel):
    columns: Optional[List[TableHeadModel]] = Field(default=None, description="表格列配置（表头）")
    data: Optional[List[dict]] = Field(default=None, description="表格行数据")


class BarChartModel(BaseModel):
    name: Optional[str] = Field(default=None, description="系列名称")
    data: Optional[List[Any]] = Field(default=None, description="对应Y轴数据")


class BarChartTypeModel(BaseModel):
    xAxis: Optional[List[str]] = Field(default=None, description="X轴数据")
    series: Optional[List[BarChartModel]] = Field(default=None, description="系列数据（可支持多系列）")
    unit: Optional[str] = Field(default=None, description="可选，数据单位（用于坐标轴或 tooltip）")


class PieChartModel(BaseModel):
    name: Optional[str] = Field(default=None, description="名称")
    value: Optional[Any] = Field(default=None, description="值")


class PieChartTypeModel(BaseModel):
    series: Optional[List[PieChartModel]] = Field(default=None, description="饼图数据（名称+值）")
    unit: Optional[str] = Field(default=None, description="可选，数据单位")


class PrevReportTempInfoResModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    key: Optional[str] = Field(default=None, description="唯一key")
    interface_id: Optional[str] = Field(default=None, description="接口id")
    show_title: Optional[str] = Field(default=None, description="模块名称")
    show_type: Optional[str] = Field(default=None,
                                     description="模块类型（text：文本；table：表格；barChart：柱状图；pieChart：饼状图；lineChart：折线图）")
    show_data: Optional[Any] = Field(default=None, description="模块数据")
    children: Optional[List[Any]] = Field(default=None, description="子模块数据(返回数据格式通父级)")
    show_data_text: Optional[List[TextTypeModel]] = Field(default=None, description="模块数据文本类型", exclude=True)
    show_data_table: Optional[TableTypeModel] = Field(default=None, description="模块数据表格类型", exclude=True)
    show_data_bar_chart: Optional[BarChartTypeModel] = Field(default=None, description="模块数据柱状图类型",
                                                             exclude=True)
    show_data_line_chart: Optional[PieChartTypeModel] = Field(default=None, description="模块数据饼状图类型",
                                                              exclude=True)
    show_data_pie_chart: Optional[BarChartTypeModel] = Field(default=None, description="模块数据折线图类型",
                                                             exclude=True)  # , exclude=True


class ReportTemplateDataReqModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    user_id: str = Field(..., description="用户id")
    template_id: int = Field(..., description="模板id")
    company_name: str = Field(..., description="公司名称（准确的）")
    company_code: Optional[str] = Field(default=None, description="公司代码")
    params: Optional[dict] = Field(default=None, description="接口请求参数 字典类型 key：参数字段；value：参数请求值")
    type: Optional[int] = Field(default=1, description="类型（0：只查询企业基本信息；1：查询模板所有接口数据）")


class BaseInfoDataModel(BaseModel):
    name: Optional[str] = Field(default=None, description="企业名")
    regStatus: Optional[str] = Field(default=None, description="企业状态")
    creditCode: Optional[str] = Field(default=None, description="统一社会信用代码")
    phoneNumber: Optional[str] = Field(default=None, description="企业联系方式")
    industry: Optional[str] = Field(default=None, description="行业")
    legalPersonName: Optional[str] = Field(default=None, description="法人")
    email: Optional[str] = Field(default=None, description="邮箱")
    staffNumRange: Optional[str] = Field(default=None, description="人员规模")
    regCapital: Optional[str] = Field(default=None, description="注册资本")
    websiteList: Optional[str] = Field(default=None, description="网址")
    socialStaffNum: Optional[Any] = Field(default=None, description="参保人数")
    estiblishTime: Optional[Any] = Field(default=None, description="成立日期")
    regLocation: Optional[str] = Field(default=None, description="注册地址")
    tags: Optional[Any] = Field(default=None, description="企业标签")
    historyNames: Optional[Any] = Field(default=None, description="曾用名")
    regNumber: Optional[str] = Field(default=None, description="注册号")
    businessScope: Optional[str] = Field(default=None, description="经营范围")
    regInstitute: Optional[str] = Field(default=None, description="登记机关")
    property3: Optional[str] = Field(default=None, description="英文名")
    companyOrgType: Optional[str] = Field(default=None, description="企业类型")
    taxNumber: Optional[str] = Field(default=None, description="纳税人识别号")
    approvedTime: Optional[str] = Field(default=None, description="核准时间")
    orgNumber: Optional[str] = Field(default=None, description="组织机构代码")
    fromToTime: Optional[str] = Field(default=None, description="营业期限")
