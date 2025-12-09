from datetime import datetime
from sqlalchemy import JSON, Column, DateTime, Integer, SmallInteger, String, Text
from config.database import Base

class ReportTemplateFavoritesInfo(Base):
    """
    报告模板我的收藏信息表
    """

    __tablename__ = "report_template_favorites_info"

    id = Column(Integer, primary_key=True, autoincrement=True, comment="主键自增ID")
    user_id = Column(Integer, comment="用户id", default=0)
    interface_resource = Column(String(3), comment="接口来源（WFQ：微风企；TYC：天眼查）", default="")
    interface_type_code = Column(String(50), comment="接口大分类id", default="")
    interface_id = Column(String(50), comment="接口id", default="")
    deleted = Column(SmallInteger, comment="是否删除（0：未删除；1：删除）", default=0)
    create_by = Column(String(64), comment="创建者", default="")
    create_time = Column(DateTime, comment="创建时间", default=datetime.now())
    update_by = Column(String(64), comment="更新者", default="")
    update_time = Column(DateTime, comment="更新时间", default=datetime.now(), onupdate=datetime.now())

class ReportTemplateBaseInfo(Base):
    """
    报告模板信息表
    """

    __tablename__ = "report_template_base_info"

    id = Column(Integer, primary_key=True, autoincrement=True, comment="主键自增ID")
    template_name = Column(String(100), comment="模板名称", default="")
    template_desc = Column(String(1000), comment="模板描述", default="")
    template_resource = Column(Integer, comment="模板来源(1:空白模板；2：从现有模板复制的)", default=1)
    sel_template_id = Column(Integer, comment="复制的模板id", default=0)
    interface_count = Column(Integer, comment="数据接口的数量", default=0)
    template_status = Column(Integer, comment="模板状态（0：未配置；1：已配置）", default=1)
    open_port = Column(Integer, comment="开放端口（1：移动端；2：PC；3：移动端/PC）", default=3)
    status = Column(Integer, comment="状态（0：启用；1：停用）", default=0)
    deleted = Column(SmallInteger, comment="是否删除（0：未删除；1：删除）", default=0)
    create_by = Column(String(64), comment="创建者", default="")
    create_time = Column(DateTime, comment="创建时间", default=datetime.now())
    update_by = Column(String(64), comment="更新者", default="")
    update_time = Column(DateTime, comment="更新时间", default=datetime.now(), onupdate=datetime.now())

class ReportTemplateDetailInfo(Base):
    """
    报告模板详细信息表
    """

    __tablename__ = "report_template_detail_info"

    id = Column(Integer, primary_key=True, autoincrement=True, comment="主键自增ID")
    template_id = Column(Integer, comment="模板id")
    left_sel_info = Column(JSON, comment="左侧数据选择模块信息（JSON）")
    right_show_sort_info = Column(JSON, comment="右侧数据选择模块展示顺序信息（JSON）")
    report_template_config_info = Column(JSON, comment="报告页面整体配置信息（JSON）")
    deleted = Column(SmallInteger, comment="是否删除（0：未删除；1：删除）", default=0)
    create_by = Column(String(64), comment="创建者", default="")
    create_time = Column(DateTime, comment="创建时间", default=datetime.now())
    update_by = Column(String(64), comment="更新者", default="")
    update_time = Column(DateTime, comment="更新时间", default=datetime.now(), onupdate=datetime.now())

class ReportTemplateInterfaceInfo(Base):
    """
    报告模板绑定接口信息表
    """

    __tablename__ = "report_template_interface_info"

    id = Column(Integer, primary_key=True, autoincrement=True, comment="主键自增ID")
    template_id = Column(Integer, comment="模板id")
    interface_resource = Column(String(3), comment="接口来源（WFQ：微风企；TYC：天眼查）", default="")
    interface_type_code = Column(String(50), comment="接口大分类id", default="")
    interface_id = Column(String(50), comment="接口id", default="")
    interface_data_show_type = Column(String(20), comment="接口数据PDF展示类型（text：文本；table：表格；barChart：柱状图；pieChart：饼状图；lineChart：折线图）", default="")
    interface_sort = Column(Integer, comment="接口的排序（从1开始，数越大越靠后）")
    deleted = Column(SmallInteger, comment="是否删除（0：未删除；1：删除）", default=0)
    create_by = Column(String(64), comment="创建者", default="")
    create_time = Column(DateTime, comment="创建时间", default=datetime.now())
    update_by = Column(String(64), comment="更新者", default="")
    update_time = Column(DateTime, comment="更新时间", default=datetime.now(), onupdate=datetime.now())

class ReportTemplateConfigInfo(Base):
    """
    报告模板配置信息表
    """

    __tablename__ = "report_template_config_info"

    id = Column(Integer, primary_key=True, autoincrement=True, comment="主键自增ID")
    template_id = Column(Integer, comment="模板id")
    report_show_type = Column(Integer, comment="报告呈现方式（1：紧凑型）")
    cover_url = Column(String(200), comment="封面图片URL", default="")
    background_transparency = Column(Integer, comment="背景透明度（不带%的数字）")
    logo_url = Column(String(200), comment="logo图片URL", default="")
    logo_location = Column(String(10), comment="logo位置(left:左上角;center:居中;right:右上角)", default="")
    logo_size = Column(Integer, comment="logo大小（单位px）", default=0)
    title = Column(String(50), comment="标题", default="")
    title_x = Column(Integer, comment="标题x轴开始位置")
    title_y = Column(Integer, comment="标题y轴开始位置")
    title_size = Column(Integer, comment="标题大小（单位px）")
    title_color = Column(String(20), comment="标题颜色", default="")
    company_name = Column(String(50), comment="公司名称", default="")
    company_size = Column(Integer, comment="公司名称字号，单位px")
    company_x = Column(Integer, comment="公司x轴开始位置")
    company_y = Column(Integer, comment="公司y轴开始位置")
    company_color = Column(String(20), comment="公司颜色", default="")
    bottom_company_name = Column(String(50), comment="底部检测公司名称", default="")
    bottom_company_x = Column(Integer, comment="底部检测公司x轴开始位置")
    bottom_company_y = Column(Integer, comment="底部检测公司y轴开始位置")
    bottom_company_prefix = Column(String(20), comment="底部检测公司前缀", default="")
    bottom_report_time_format = Column(String(25), comment="底部报告生成时间格式", default="")
    bottom_report_time_x = Column(Integer, comment="底部报告生成时间x轴开始位置")
    bottom_report_time_y = Column(Integer, comment="底部报告生成时间y轴开始位置")
    bottom_report_time_prefix = Column(String(20), comment="底部报告生成时间前缀", default="")
    theme_color = Column(String(20), comment="主题颜色", default="")
    page_head_style = Column(Integer, comment="页头样式（1：样式1；2：样式2；3：样式3；4：自定义样式）")
    watermark_status = Column(Integer, comment="水印状态（1：开启；0：关闭）")
    watermark_size = Column(Integer, comment="水印大小（1：小；2：中；3：大）")
    watermark_logo = Column(Integer, comment="是否启用logo作为水印（1：启用；0：不启用）")
    page_num_status = Column(Integer, comment="页码状态（1：开启；0：关闭）")
    page_num_location = Column(String(10), comment="页码位置(center:底部居中;right:右下角)", default="")
    table_color_type = Column(Integer, comment="表格颜色类型（1：按主题色；2：自定义颜色）")
    table_custom_color = Column(String(20), comment="表格自定义颜色", default="")
    table_style = Column(Integer, comment="表格样式（1：默认分割；2：行渐变色）")
    deleted = Column(SmallInteger, comment="是否删除（0：未删除；1：删除）", default=0)
    create_by = Column(String(64), comment="创建者", default="")
    create_time = Column(DateTime, comment="创建时间", default=datetime.now())
    update_by = Column(String(64), comment="更新者", default="")
    update_time = Column(DateTime, comment="更新时间", default=datetime.now(), onupdate=datetime.now())

class ReportTemplateHistoryInfo(Base):
    """
    报告模板历史信息表
    """

    __tablename__ = "report_template_history_info"

    id = Column(Integer, primary_key=True, autoincrement=True, comment="主键自增ID")
    template_id = Column(Integer, comment="模板id")
    template_name = Column(String(100), comment="模板名称", default="")
    template_desc = Column(String(1000), comment="模板描述", default="")
    template_resource = Column(Integer, comment="模板来源(0:空白模板；大于0：从现有模板复制的模板id)", default=0)
    interface_count = Column(Integer, comment="数据接口的数量", default=0)
    template_status = Column(Integer, comment="模板状态（0：未配置；1：已配置）", default=1)
    open_port = Column(Integer, comment="开放端口（1：移动端；2：PC；3：移动端/PC）", default=3)
    left_sel_info = Column(JSON, comment="左侧数据选择模块信息（JSON）")
    right_show_sort_info = Column(JSON, comment="右侧数据选择模块展示顺序信息（JSON）")
    report_template_config_info = Column(JSON, comment="报告页面整体配置信息（JSON）")
    deleted = Column(SmallInteger, comment="是否删除（0：未删除；1：删除）", default=0)
    create_by = Column(String(64), comment="创建者", default="")
    create_time = Column(DateTime, comment="创建时间", default=datetime.now())

