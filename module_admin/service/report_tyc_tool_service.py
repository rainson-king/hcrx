from collections import defaultdict
from config.constant import DataInterfaceConstant
from config.env import TianYanChaConfig
from typing import Any, List
from sqlalchemy.ext.asyncio import AsyncSession
from module_admin.dao.dict_dao import DictDataDao
from module_admin.dao.third_interface_dao import ThirdTycInterfaceDetailInfoDao, ThirdTycReturnFieldInfoDao
from module_admin.entity.vo.report_template_vo import BarChartTypeModel, BaseInfoDataModel, PrevReportTempInfoResModel
from module_tool.util.function_data_util import fetch_data
from utils.common_util import get_uuid
from utils.log_util import logger
from utils.time_format_util import timestamp_to_date_str

class ReportTycToolService:
    """
    module_admin.service.report_tyc_tool_service 的 Docstring
    天眼查所有接口 返回给模板需要得结果 工具
    """
    
    # @classmethod
    # async def send_tyc_interface_request(cls, db: AsyncSession,
    #                                      model: TycInterfaceReqModel):
    #     logger.info(f"tycInterfaceReq start model:{model}, userName:{userInfo.user_name}")
        
    #     tycInterfaceInfo = await ThirdTycInterfaceBaseInfoDao.query_tyc_interface_info(db, model.showId)
    #     if not tycInterfaceInfo:
    #         logger.error(f"tycInterfaceReq showId:{model.showId}, interface is not exists")
    #         raise ValueError("该接口不存在")
        
    #     reqUrl = f"{cls.TYC_REQUEST_URL}{tycInterfaceInfo.furl}?{model.params}"

    #     # 天眼查token3
    #     tokenThreeList = await DictDataDao.query_dict_data_list(db, "tyc_token_three_interface")
    #     result = []
    #     token = TianYanChaConfig.TIANYAN_TOKEN
    #     useToken = "token2"
    #     if tokenThreeList is None:
    #         logger.info("tycInterfaceReq end no config tyc_token_three_interface info")
    #     else:
    #         result = {
    #             int(dictData.dict_value)
    #             for dictData in tokenThreeList
    #         }
    #         if tycInterfaceInfo.oid in result:
    #             token = TianYanChaConfig.TIANYAN_JUHE_TOKEN
    #             useToken = "token3"
    #     companyCode = "管理后台接口调用"
    #     logger.info(f"tycInterfaceReq 三方接口请求地址：【{reqUrl}】, companyCode：{companyCode}, \
    #                 user_id:{userInfo.user_id}, useToken:{useToken}")
    #     try:
    #         data = fetch_data(reqUrl, token, companyCode, str(userInfo.user_id))
    #     except Exception as e:
    #         raise ValueError(e)

    #     resData = data.get('result', {}) or {}
    #     logger.info(f"tycInterfaceReq end model:{model}, userName:{userInfo.user_name}")
    #     return resData

    @classmethod
    async def parse_tyc_company_base_info(cls, db: AsyncSession, data: Any):
        """
        工商信息--企业基本信息（接口 1116）返回结果解析
        param: data 三方接口返回的 result 部分
        """
        logger.info(f"parse_tyc_company_base_info {DataInterfaceConstant.TYC_COMPANY_BASE_INFO} start")
        records = list()
        tyc_valid_field_list = await ThirdTycReturnFieldInfoDao.query_valid_tyc_field_Info(db, DataInterfaceConstant.TYC_COMPANY_BASE_INFO, list())
        tyc_valid_field_dict = {item.name: item for item in tyc_valid_field_list}

        # 添加头部固定的企业基本信息
        record_fixed = PrevReportTempInfoResModel.model_construct(
            key = get_uuid(),
            interface_id = str(DataInterfaceConstant.TYC_COMPANY_BASE_INFO_MOBILE),
            show_title = "企业基本信息",
            show_type = DataInterfaceConstant.SHOW_TYPE_BASE_INFO,
            show_data = BaseInfoDataModel.model_construct(
                **data
            )
        )
        record_fixed.show_data.estiblishTime = timestamp_to_date_str(record_fixed.show_data.estiblishTime, "%Y-%m-%d")
        record_fixed.show_data.approvedTime = timestamp_to_date_str(record_fixed.show_data.approvedTime, "%Y-%m-%d")
        startTime = timestamp_to_date_str(data["fromTime"], "%Y-%m-%d") if data["fromTime"] else data["estiblishTime"]
        endTime = timestamp_to_date_str(data["toTime"], "%Y-%m-%d") if data["toTime"] else "无固定期限"
        record_fixed.show_data.fromToTime = f"{startTime} 至 {endTime}"
        
        for attr_name, attr_value in vars(record_fixed.show_data).items(): # 获取对象的属性字典（{属性名: 属性值}），仅包含实例自身属性
            if not attr_value:
                setattr(record_fixed.show_data, attr_name, "-")  # 动态给对象属性赋值 "-"
        tag_list = record_fixed.show_data.tags.split(";")
        record_fixed.show_data.tags = [ tag for tag in tag_list if tag != data["regStatus"] ]
        records.append(record_fixed)

        # 添加企业基本信息
        # show_data_list = list()
        # for key, value in data.items():
        #     if not tyc_valid_field_dict.get(key, None):
        #         continue
        #     if key == "industryAll":
        #         for sub_key, sub_value in value.items():
        #             if not tyc_valid_field_dict.get(sub_key, None):
        #                 continue
        #             show_data = {
        #                 "label" : tyc_valid_field_dict.get(sub_key, "未知字段").remark,
        #                 "value" : sub_value if sub_value else "-"
        #             }
        #             show_data_list.append(show_data)
        #         continue
        #     show_data = {
        #         "label" : tyc_valid_field_dict.get(key, "未知字段").remark,
        #         "value" : value if value else "-"
        #     }
        #     show_data_list.append(show_data)
        # record = PrevReportTempInfoResModel.model_construct(
        #     key = get_uuid(),
        #     interface_id = str(DataInterfaceConstant.TYC_COMPANY_BASE_INFO),
        #     show_title = "企业基本信息",
        #     show_type = DataInterfaceConstant.SHOW_TYPE_TEXT,
        #     show_data = show_data_list
        # )
        # records.append(record)
        logger.info(f"parse_tyc_company_base_info {DataInterfaceConstant.TYC_COMPANY_BASE_INFO} end")
        return records

    @classmethod
    async def parse_tyc_company_base_info_mobile(cls, db: AsyncSession, data: Any):
        """
        工商信息--企业基本信息（含企业联系方式）（接口 818）返回结果解析
        param: data 三方接口返回的 result 部分
        """
        logger.info(f"parse_tyc_company_base_info_mobile {DataInterfaceConstant.TYC_COMPANY_BASE_INFO_MOBILE} start")
        records = list()
        tyc_valid_field_list = await ThirdTycReturnFieldInfoDao.query_valid_tyc_field_Info(db, DataInterfaceConstant.TYC_COMPANY_BASE_INFO_MOBILE, list())
        tyc_valid_field_dict = {item.name: item for item in tyc_valid_field_list}

        # 添加头部固定的企业基本信息
        record_fixed = PrevReportTempInfoResModel.model_construct(
            key = get_uuid(),
            interface_id = str(DataInterfaceConstant.TYC_COMPANY_BASE_INFO_MOBILE),
            show_title = "企业基本信息（含企业联系方式）",
            show_type = DataInterfaceConstant.SHOW_TYPE_BASE_INFO,
            show_data = BaseInfoDataModel.model_construct(
                **data
            )
        )
        record_fixed.show_data.estiblishTime = timestamp_to_date_str(record_fixed.show_data.estiblishTime, "%Y-%m-%d")
        record_fixed.show_data.approvedTime = timestamp_to_date_str(record_fixed.show_data.approvedTime, "%Y-%m-%d")
        startTime = timestamp_to_date_str(data["fromTime"], "%Y-%m-%d") if data["fromTime"] else data["estiblishTime"]
        endTime = timestamp_to_date_str(data["toTime"], "%Y-%m-%d") if data["toTime"] else "无固定期限"
        record_fixed.show_data.fromToTime = f"{startTime} 至 {endTime}"
        
        for attr_name, attr_value in vars(record_fixed.show_data).items(): # 获取对象的属性字典（{属性名: 属性值}），仅包含实例自身属性
            if not attr_value:
                setattr(record_fixed.show_data, attr_name, "-")  # 动态给对象属性赋值 "-"
        tag_list = record_fixed.show_data.tags.split(";")
        record_fixed.show_data.tags = [ tag for tag in tag_list if tag != data["regStatus"] ]
        records.append(record_fixed)

        # 添加企业基本信息
        # show_data_list = list()
        # for key, value in data.items():
        #     if not tyc_valid_field_dict.get(key, None):
        #         continue
        #     if key == "industryAll":
        #         industry_alls = {}
        #         for sub_key, sub_value in value.items():
        #             if not tyc_valid_field_dict.get(sub_key, None):
        #                 continue
        #             show_data = {
        #                 "label" : tyc_valid_field_dict.get(sub_key, "未知字段").remark,
        #                 "value" : sub_value if sub_value else "-"
        #             }
        #             show_data_list.append(show_data)
        #             industry_alls[tyc_valid_field_dict.get(sub_key, "未知字段").remark] = sub_value
        #         show_data_all = {
        #             "label": tyc_valid_field_dict.get(key, "未知字段").remark,
        #             "value": industry_alls if industry_alls else "-"
        #         }
        #         show_data_list.append(show_data_all)
        #         continue
        #     show_data = {
        #         "label" : tyc_valid_field_dict.get(key, "未知字段").remark,
        #         "value" : value if value else "-"
        #     }
        #     show_data_list.append(show_data)
        # record = PrevReportTempInfoResModel.model_construct(
        #     key = get_uuid(),
        #     interface_id = str(DataInterfaceConstant.TYC_COMPANY_BASE_INFO_MOBILE),
        #     show_title = "企业基本信息（含企业联系方式）",
        #     show_type = DataInterfaceConstant.SHOW_TYPE_TEXT,
        #     show_data = show_data_list
        # )
        # records.append(record)
        logger.info(f"parse_tyc_company_base_info_mobile {DataInterfaceConstant.TYC_COMPANY_BASE_INFO_MOBILE} end")
        return records

    @classmethod
    async def parse_tyc_equity_ratio_info(cls, db: AsyncSession, data: Any):
        """
        关系发现--股权结构图（接口 453）返回结果解析
        param: data 三方接口返回的 result 部分
        """
        logger.info(f"parse_tyc_equity_ratio_info {DataInterfaceConstant.TYC_EQUITY_RATIO_INFO} start")
        records = list()

        # 主要控股
        root_nodes = await cls._build_relation_tree(data.get("path", []), data.get("structure", {}).get("id", ""))
        record_main = PrevReportTempInfoResModel.model_construct(
            key = get_uuid(),
            interface_id = str(DataInterfaceConstant.TYC_EQUITY_RATIO_INFO),
            show_title = "主要控股",
            show_type = DataInterfaceConstant.SHOW_TYPE_TREE,
            show_data = root_nodes
        )
        records.append(record_main)

        # 股权结构
        show_data_list = list()
        
        tyc_valid_field_list = await ThirdTycReturnFieldInfoDao.query_valid_tyc_field_Info(db, DataInterfaceConstant.TYC_EQUITY_RATIO_INFO, list())
        tyc_valid_field_root_dict = {item.name: item for item in tyc_valid_field_list if item.full_key.startswith("result.structure") and len(item.full_key.split(".")) == 3}
        tyc_valid_field_child_dict = {item.full_key: item for item in tyc_valid_field_list if item.full_key.startswith("result.structure") and len(item.full_key.split(".")) > 3}
        
        company_tree = await cls._build_company_tree(data.get("structure", {}), tyc_valid_field_root_dict, tyc_valid_field_child_dict)
        show_data_list.append(company_tree)
        
        record = PrevReportTempInfoResModel.model_construct(
            key = get_uuid(),
            interface_id = str(DataInterfaceConstant.TYC_EQUITY_RATIO_INFO),
            show_title = "股权结构",
            show_type = DataInterfaceConstant.SHOW_TYPE_TREE,
            show_data = show_data_list
        )
        records.append(record)
        logger.info(f"parse_tyc_equity_ratio_info {DataInterfaceConstant.TYC_EQUITY_RATIO_INFO} end")
        return records

    @classmethod
    async def _build_relation_tree(cls, path: list, root_id: str) -> list:
        """
        根据 path 列表生成树形结构关联关系
        规则：
        1. type="name" 是实体节点（个人/公司），id 为唯一标识，cid 是父节点 id
        2. type="percent" 是持股比例，位于两个 name 节点之间，作为前一个 name 对后一个 name 的持股比例
        :param path: 原始路径列表
        :return: 树形结构列表（根节点集合）
        """
        # 第一步：提取所有实体节点（type="name"），构建 id -> 实体信息的映射
        entity_map = {}
        for item in path:
            if item["type"] == "name" and item["id"]:  # 过滤有效实体（非空 id）
                entity_map[item["id"]] = {
                    "id": item["id"],
                    "name": item["value"],
                    # "type": "entity",  # 标记为实体节点
                    "children": []  # 初始化子节点列表
                }
        
        # 第二步：提取实体间的持股比例（两个 name 之间的 percent 节点）
        # 构建「父实体 id -> 子实体 id: 持股比例」的映射
        percent_map = {}
        i = 0
        while i < len(path):
            # 寻找「实体 → 比例 → 实体」的组合
            if (i + 2 < len(path) and
                path[i]["type"] == "name" and path[i]["id"] and
                path[i+1]["type"] == "percent" and
                path[i+2]["type"] == "name" and path[i+2]["id"]):
                parent_id = path[i]["id"]
                child_id = path[i+2]["id"]
                percent = path[i+1]["value"]
                percent_map[(parent_id, child_id)] = percent  # 记录父子对的比例
                i += 3  # 跳过已处理的 3 个节点
            else:
                i += 1
        # 第三步：构建父子关联（通过 cid 匹配父节点）
        root_nodes = []  # 根节点（无父实体的节点）
        for entity_id, entity in entity_map.items():
            cid = next((item["cid"] for item in path if item["id"] == entity_id), "") # 找到第一个匹配项就停止
            if cid and cid in entity_map:
                # 找到父节点，添加为子节点，并补充分红比例
                child_node = entity.copy()
                child_node["hold_percent"] = percent_map.get((entity_id, cid), "")  # 关联比例
                entity_map[cid]["children"].append(child_node)
            else:
                if entity_id == root_id:
                    # 无父节点，加入根节点
                    root_nodes.append(entity)
        
        return root_nodes

    @classmethod
    async def _build_company_tree(cls, structure: dict, root_field_dict: dict, child_field_dict: dict) -> dict:
        """
        生成以目标公司为根节点的树形关联结构
        :param structure: 原始数据字典
        :param target_company: 目标根节点公司名称（默认：深圳市腾讯计算机系统有限公司）
        :return: 结构化树形数据
        """
        # 递归处理子节点，格式化每个节点的关键信息
        # formatted = {
        #     "id": node["id"],
        #     "name": node["name"],
        #     "type": node["type"],  # C=公司，H=个人
        #     "percent": node["percent"],  # 持股比例
        #     "amount": node["amount"],  # 持股金额
        #     "actual_holding": node["actualHolding"],  # 是否实际控股
        #     "parent_name": node["parentName"],  # 父节点名称
        #     "parent_id": node["cid"],  # 父节点ID
        #     "tags": [tag["name"] for tag in node["tagList"]],  # 标签（如"最终受益人"）
        #     "children": []  # 子节点列表（递归填充）
        # }
        def format_node(node: dict, field_dict: dict) -> dict:
            print("node-----------------------", node)
            formatted = {}
            if field_dict:
                for key, value in field_dict.items():
                    # 提取当前节点的有效字段
                    if len(value.full_key.split(".")) == 3:
                        formatted[key] = node[key]
                    else:
                        if "tagList" in str(key):
                            formatted["tagList"] = [ item["name"] for item in node.get("tagList", []) ] if node.get("tagList", []) else []
                        else:
                            sub_key = key.split(".")[-1:]
                            formatted[sub_key[0]] = node[sub_key[0]]
            
                # 递归处理当前节点的子节点
                if node.get("children") and isinstance(node["children"], list):
                    formatted["children"] = [format_node(child, child_field_dict) for child in node["children"]]
            
            return formatted
        # 根节点
        tree = format_node(structure, root_field_dict)
        
        return tree

    @classmethod
    async def parse_tyc_abnormal_info(cls, db: AsyncSession, data: Any):
        """
        经营风险--经营异常（接口 848）返回结果解析
        param: data 三方接口返回的 result 部分
        """
        logger.info(f"parse_tyc_abnormal_info {DataInterfaceConstant.TYC_ABNORMAL_INFO} start")
        records = list()
        tyc_valid_field_list = await ThirdTycReturnFieldInfoDao.query_valid_tyc_field_Info(db, DataInterfaceConstant.TYC_ABNORMAL_INFO, list())
        tyc_valid_field_name_list = [item.name for item in tyc_valid_field_list]

        # 添加经营异常
        show_data = await cls._table_change(tyc_valid_field_list, data.get("items",[]))
        column_dict = {item["prop"]: item for item in show_data["columns"]}

        # 目标顺序
        target_order = [
            "putDate",
            "putReason",
            "putDepartment",
            "removeDate",
            "removeReason",
            "removeDepartment"
        ]

        target_result = [target for target in target_order if target in tyc_valid_field_name_list]
        
        # 按顺序取键
        ordered_dict = [column_dict.get(prop) for prop in target_result if column_dict.get(prop, {})]
        show_data["columns"] = ordered_dict
        total = data.get("total", len(data.get("items",[])))
        show_title = f"经营异常 (合计：{total} 条记录)"
        record = PrevReportTempInfoResModel.model_construct(
            key = get_uuid(),
            interface_id = str(DataInterfaceConstant.TYC_ABNORMAL_INFO),
            show_title = show_title,
            show_type = DataInterfaceConstant.SHOW_TYPE_TABLE,
            show_data = show_data
        )
        records.append(record)
        logger.info(f"parse_tyc_abnormal_info {DataInterfaceConstant.TYC_ABNORMAL_INFO} end")
        return records

    @classmethod
    async def parse_tyc_illegal_info(cls, db: AsyncSession, data: Any):
        """
        经营风险--严重违法（接口 846）返回结果解析
        param: data 三方接口返回的 result 部分
        """
        logger.info(f"parse_tyc_illegal_info {DataInterfaceConstant.TYC_ILLEGAL_INFO} start")
        records = list()
        tyc_valid_field_list = await ThirdTycReturnFieldInfoDao.query_valid_tyc_field_Info(db, DataInterfaceConstant.TYC_ILLEGAL_INFO, list())
        tyc_valid_field_name_list = [item.name for item in tyc_valid_field_list]
        # 添加严重违法记录
        show_data = await cls._table_change(tyc_valid_field_list, data.get("items",[]))
        column_dict = {item["prop"]: item for item in show_data["columns"]}

        # 目标顺序
        target_order = [
            "putDate",
            "putReason",
            "putDepartment",
            "removeDate",
            "removeReason",
            "removeDepartment"
        ]

        target_result = [target for target in target_order if target in tyc_valid_field_name_list]
        
        # 按顺序取键
        ordered_dict = [column_dict.get(prop) for prop in target_result if column_dict.get(prop, {})]
        show_data["columns"] = ordered_dict
        total = data.get("total", len(data.get("items",[])))
        show_title = f"严重违法 (合计：{total} 条记录)"
        record = PrevReportTempInfoResModel.model_construct(
            key = get_uuid(),
            interface_id = str(DataInterfaceConstant.TYC_ILLEGAL_INFO),
            show_title = show_title,
            show_type = DataInterfaceConstant.SHOW_TYPE_TABLE,
            show_data = show_data
        )
        records.append(record)
        logger.info(f"parse_tyc_illegal_info {DataInterfaceConstant.TYC_ILLEGAL_INFO} end")
        return records

    @classmethod
    async def parse_tyc_punishment_info(cls, db: AsyncSession, data: Any):
        """
        经营风险--行政处罚（接口 1124）返回结果解析
        param: data 三方接口返回的 result 部分
        """
        logger.info(f"parse_tyc_punishment_info {DataInterfaceConstant.TYC_PUNISHMENT_INFO} start")
        records = list()
        tyc_valid_field_list = await ThirdTycReturnFieldInfoDao.query_valid_tyc_field_Info(db, DataInterfaceConstant.TYC_PUNISHMENT_INFO, list())
        tyc_valid_field_name_list = [item.name for item in tyc_valid_field_list]

        # 添加行政处罚记录
        show_data = await cls._table_change(tyc_valid_field_list, data.get("items",[]))
        column_dict = {item["prop"]: item for item in show_data["columns"]}

        # 目标顺序
        target_order = [
            "decisionDate",
            "punishNumber",
            "departmentName",
            "reason",
            "content",
            "pecuniary",
            "source",
            "legalPersonName",
            "remark",
            "punishStatus",
            "type",
            "typeSecond",
            "evidence",
            "punishName"
        ]

        target_result = [target for target in target_order if target in tyc_valid_field_name_list]
        
        # 按顺序取键
        ordered_dict = [column_dict.get(prop) for prop in target_result if column_dict.get(prop, {})]
        show_data["columns"] = ordered_dict
        total = data.get("total", len(data.get("items",[])))
        show_title = f"行政处罚 (合计：{total} 条记录)"
        record = PrevReportTempInfoResModel.model_construct(
            key = get_uuid(),
            interface_id = str(DataInterfaceConstant.TYC_PUNISHMENT_INFO),
            show_title = show_title,
            show_type = DataInterfaceConstant.SHOW_TYPE_TABLE,
            show_data = show_data
        )
        records.append(record)
        logger.info(f"parse_tyc_punishment_info {DataInterfaceConstant.TYC_PUNISHMENT_INFO} end")
        return records

    @classmethod
    async def parse_tyc_judicial_risk_info(cls, db: AsyncSession, data: Any):
        """
        组合接口--司法风险（接口 1002）返回结果解析
        param: data 三方接口返回的 result 部分
        """
        logger.info(f"parse_tyc_judicial_risk_info {DataInterfaceConstant.TYC_JUDICIAL_RISK_INFO} start")
        records = list()
        tyc_valid_field_list = await ThirdTycReturnFieldInfoDao.query_valid_tyc_field_Info(db, DataInterfaceConstant.TYC_JUDICIAL_RISK_INFO, list())

        lawSuitList = data.get("lawSuitList", [])
        ktAnnouncementList = data.get("ktAnnouncementList", [])
        zhixingList = data.get("zhixingList", [])
        courtAnnouncementList = data.get("courtAnnouncementList", [])
        courtRegisterList = data.get("courtRegisterList", [])
        sendAnnouncementList = data.get("sendAnnouncementList", [])
        dishonestList = data.get("dishonestList", [])
        
        show_data_list = list()
        
        # 目标顺序
        law_suit_target_order = [
            "id",
            "uuid",
            "judgetime",
            "title",
            "caseno",
            "casereason",
            "casetype",
            "plaintiffs",
            "defendants",
            "court",
            "doctype",
            "submittime",
            "agent",
            "thirdParties",
            "parties",
            "abstracts",
            "url",
            "lawsuitUrl"
        ]
        tyc_valid_field_name_list = [item.name for item in tyc_valid_field_list if item.full_key.startswith("result.lawSuitList") and len(item.full_key.split(".")) == 4]
        tyc_valid_field_filter_list = [item for item in tyc_valid_field_list if item.full_key.startswith("result.lawSuitList") and len(item.full_key.split(".")) == 4]
        show_data_list.append(await cls._parse_children_info(tyc_valid_field_filter_list, tyc_valid_field_name_list, lawSuitList, law_suit_target_order, "诉讼信息"))
        
        # 目标顺序
        court_register_target_order = [
            "filingDate",
            "caseNo",
            "caseReason",
            "court",
            "plaintiff",
            "defendant",
            "caseStatus",
            "caseType",
            "department",
            "assistant",
            "juge",
            "litigantGids",
            "litigant",
            "third",
            "area",
            "source",
            "createTime",
            "startTime",
            "closeDate",
            "content",
            "sourceUrl"
        ]
        tyc_valid_field_name_list = [item.name for item in tyc_valid_field_list if item.full_key.startswith("result.courtRegisterList") and len(item.full_key.split(".")) == 4]
        tyc_valid_field_filter_list = [item for item in tyc_valid_field_list if item.full_key.startswith("result.courtRegisterList") and len(item.full_key.split(".")) == 4]
        show_data_list.append(await cls._parse_children_info(tyc_valid_field_filter_list, tyc_valid_field_name_list, courtRegisterList, court_register_target_order, "立案信息"))
        
        # 目标顺序
        zhixing_target_order = [
            "id",
            "caseCreateTime",
            "caseCode",
            "execMoney",
            "pname",
            "execCourtName",
            "partyCardNum"
        ]
        tyc_valid_field_name_list = [item.name for item in tyc_valid_field_list if item.full_key.startswith("result.zhixingList") and len(item.full_key.split(".")) == 4]
        tyc_valid_field_filter_list = [item for item in tyc_valid_field_list if item.full_key.startswith("result.zhixingList") and len(item.full_key.split(".")) == 4]
        show_data_list.append(await cls._parse_children_info(tyc_valid_field_filter_list, tyc_valid_field_name_list, zhixingList, zhixing_target_order, "被执行人信息"))
        
        # 目标顺序
        dishonest_target_order = [
            "gistid",
            "regdate",
            "iname",
            "cardnum",
            "type",
            "courtname",
            "performedPart",
            "disrupttypename",
            "performance",
            "businessentity",
            "staff",
            "gistunit",
            "unperformPart",
            "areaname",
            "duty",
            "publishdate",
            "content"
        ]
        tyc_valid_field_name_list = [item.name for item in tyc_valid_field_list if item.full_key.startswith("result.dishonestList") and len(item.full_key.split(".")) == 4]
        tyc_valid_field_filter_list = [item for item in tyc_valid_field_list if item.full_key.startswith("result.dishonestList") and len(item.full_key.split(".")) == 4]
        show_data_list.append(await cls._parse_children_info(tyc_valid_field_filter_list, tyc_valid_field_name_list, dishonestList, dishonest_target_order, "失信人信息"))
        
        # 目标顺序
        court_announcement_target_order = [
            "id",
            "publishdate",
            "publishpage",
            "bltnno",
            "bltntypename",
            "caseno",
            "party1",
            "party2",
            "reason",
            "dealgradename",
            "courtcode",
            "province",
            "judge",
            "judgephone",
            "mobilephone",
            "content"
        ]
        tyc_valid_field_name_list = [item.name for item in tyc_valid_field_list if item.full_key.startswith("result.courtAnnouncementList") and len(item.full_key.split(".")) == 4]
        tyc_valid_field_filter_list = [item for item in tyc_valid_field_list if item.full_key.startswith("result.courtAnnouncementList") and len(item.full_key.split(".")) == 4]
        show_data_list.append(await cls._parse_children_info(tyc_valid_field_filter_list, tyc_valid_field_name_list, courtAnnouncementList, court_announcement_target_order, "法院公告"))
        
        # 目标顺序
        kt_announcement_target_order = [
            "id",
            "startDate",
            "caseNo",
            "caseReason",
            "court",
            "plaintiff",
            "defendant",
            "courtroom",
            "contractors",
            "judge",
            "litigant"
        ]
        tyc_valid_field_name_list = [item.name for item in tyc_valid_field_list if item.full_key.startswith("result.ktAnnouncementList") and len(item.full_key.split(".")) == 4]
        tyc_valid_field_filter_list = [item for item in tyc_valid_field_list if item.full_key.startswith("result.ktAnnouncementList") and len(item.full_key.split(".")) == 4]
        show_data = await cls._parse_children_info(tyc_valid_field_filter_list, tyc_valid_field_name_list, ktAnnouncementList, kt_announcement_target_order, "开庭公告")
        if show_data.show_data["data"]:
            for item in show_data.show_data["data"]:
                plaintiff = item.get("plaintiff", [])
                if plaintiff and plaintiff != "-":
                    item["plaintiff"] = [item["name"] for item in plaintiff if item.get("name", "")]
                defendant = item.get("defendant", [])
                if defendant and defendant != "-":
                    item["defendant"] = [item["name"] for item in defendant if item.get("name", "")]
        show_data_list.append(show_data)
        
        # 目标顺序
        send_announcement_target_order = [
            "startDate",
            "title",
            "court",
            "content"
        ]
        tyc_valid_field_name_list = [item.name for item in tyc_valid_field_list if item.full_key.startswith("result.sendAnnouncementList") and len(item.full_key.split(".")) == 4]
        tyc_valid_field_filter_list = [item for item in tyc_valid_field_list if item.full_key.startswith("result.sendAnnouncementList") and len(item.full_key.split(".")) == 4]
        show_data_list.append(await cls._parse_children_info(tyc_valid_field_filter_list, tyc_valid_field_name_list, sendAnnouncementList, send_announcement_target_order, "送达公告"))

        record = PrevReportTempInfoResModel.model_construct(
            key = get_uuid(),
            interface_id = str(DataInterfaceConstant.TYC_JUDICIAL_RISK_INFO),
            show_title = "司法风险",
            show_type = DataInterfaceConstant.SHOW_TYPE_MULTI_TABLE,
            children = show_data_list
        )
        records.append(record)
        logger.info(f"parse_tyc_judicial_risk_info {DataInterfaceConstant.TYC_JUDICIAL_RISK_INFO} end")
        return records

    @classmethod
    async def _parse_children_info(cls, tyc_valid_field_list: List, 
                                   tyc_valid_field_name_list: List,
                                   data: Any, 
                                   target_order: List[str],
                                   show_title: str):
        # 添加记录
        show_data = await cls._table_change(tyc_valid_field_list, data)
        column_dict = {item["prop"]: item for item in show_data["columns"]}

        target_result = [target for target in target_order if target in tyc_valid_field_name_list]
        
        # 按顺序取键
        ordered_dict = [column_dict.get(prop) for prop in target_result if column_dict.get(prop, {})]
        show_data["columns"] = ordered_dict
        record = PrevReportTempInfoResModel.model_construct(
            key = get_uuid(),
            interface_id = str(DataInterfaceConstant.TYC_JUDICIAL_RISK_INFO),
            show_title = show_title,
            show_type = DataInterfaceConstant.SHOW_TYPE_TABLE,
            show_data = show_data
        )
        return record


    @classmethod
    async def parse_tyc_law_suit_info(cls, db: AsyncSession, data: Any):
        """
        司法风险--法律诉讼（接口 1114）返回结果解析
        param: data 三方接口返回的 result 部分
        """
        logger.info(f"parse_tyc_law_suit_info {DataInterfaceConstant.TYC_LAW_SUIT_INFO} start")
        records = list()
        tyc_valid_field_list = await ThirdTycReturnFieldInfoDao.query_valid_tyc_field_Info(db, DataInterfaceConstant.TYC_LAW_SUIT_INFO, list())
        tyc_valid_field_filter_list = list()
        tyc_valid_field_name_list = list()
        for item in tyc_valid_field_list:
            if len(item.full_key.split(".")) == 4:
                tyc_valid_field_filter_list.append(item)
                tyc_valid_field_name_list.append(item.name)

        # 添加法律诉讼记录
        show_data = await cls._table_change(tyc_valid_field_filter_list, data.get("items",[]))
        if show_data["data"]:
            for item in show_data["data"]:
                tmp_list = list()
                for case_item in item.get("casePersons", []):
                    role = case_item.get("role", "")
                    name = case_item.get("name", "")
                    tmp = case_item.get("result", "")
                    tmp_list.append(f"{role}（{name}）：{tmp}" if tmp else f"{role}（{name}）")
                item["casePersons"] = tmp_list
        column_dict = {item["prop"]: item for item in show_data["columns"]}

        # 目标顺序
        target_order = [
            "id",
            "uuid",
            "judgeTime",
            "caseNo",
            "title",
            "caseReason",
            "caseType",
            "court",
            "caseMoney",
            "docType",
            "submitTime",
            "casePersons",
            "lawsuitUrl",
            "lawsuitH5Url"
        ]

        target_result = [target for target in target_order if target in tyc_valid_field_name_list]
        
        # 按顺序取键
        ordered_dict = [column_dict.get(prop) for prop in target_result if column_dict.get(prop, {})]
        show_data["columns"] = ordered_dict
        total = data.get("total", len(data.get("items",[])))
        show_title = f"法律诉讼 (合计：{total} 条记录)"
        record = PrevReportTempInfoResModel.model_construct(
            key = get_uuid(),
            interface_id = str(DataInterfaceConstant.TYC_LAW_SUIT_INFO),
            show_title = show_title,
            show_type = DataInterfaceConstant.SHOW_TYPE_TABLE,
            show_data = show_data
        )
        records.append(record)
        logger.info(f"parse_tyc_law_suit_info {DataInterfaceConstant.TYC_LAW_SUIT_INFO} end")
        return records

    @classmethod
    async def parse_tyc_judgment_debtor_info(cls, db: AsyncSession, data: Any):
        """
        司法风险--被执行人（接口 839）返回结果解析
        param: data 三方接口返回的 result 部分
        """
        logger.info(f"parse_tyc_judgment_debtor_info {DataInterfaceConstant.TYC_JUDGMENT_DEBTOR_INFO} start")
        records = list()
        tyc_valid_field_list = await ThirdTycReturnFieldInfoDao.query_valid_tyc_field_Info(db, DataInterfaceConstant.TYC_JUDGMENT_DEBTOR_INFO, list())
        tyc_valid_field_name_list = [item.name for item in tyc_valid_field_list]

        # 添加被执行人记录
        show_data = await cls._table_change(tyc_valid_field_list, data.get("items",[]))
        for item in show_data["data"]:
            if item["caseCreateTime"] and item["caseCreateTime"] != "-":
                item["caseCreateTime"] = timestamp_to_date_str(int(item["caseCreateTime"]), "%Y-%m-%d")

        column_dict = {item["prop"]: item for item in show_data["columns"]}

        # 目标顺序
        target_order = [
            "caseCreateTime",
            "execMoney",
            "caseCode",
            "execCourtName",
            "pname",
            "partyCardNum"
        ]

        target_result = [target for target in target_order if target in tyc_valid_field_name_list]
        
        # 按顺序取键
        ordered_dict = [column_dict.get(prop) for prop in target_result if column_dict.get(prop, {})]
        show_data["columns"] = ordered_dict
        total = data.get("total", len(data.get("items",[])))
        show_title = f"被执行人 (合计：{total} 条记录)"
        record = PrevReportTempInfoResModel.model_construct(
            key = get_uuid(),
            interface_id = str(DataInterfaceConstant.TYC_JUDGMENT_DEBTOR_INFO),
            show_title = show_title,
            show_type = DataInterfaceConstant.SHOW_TYPE_TABLE,
            show_data = show_data
        )
        records.append(record)
        logger.info(f"parse_tyc_judgment_debtor_info {DataInterfaceConstant.TYC_JUDGMENT_DEBTOR_INFO} end")
        return records

    @classmethod
    async def parse_tyc_balance_sheet_info(cls, db: AsyncSession, data: Any):
        """
        上市信息--资产负债表（接口 972）返回结果解析
        param: data 三方接口返回的 result 部分
        """
        logger.info(f"parse_tyc_balance_sheet_info {DataInterfaceConstant.TYC_BALANCE_SHEET_INFO} start")
        tyc_valid_field_list = await ThirdTycReturnFieldInfoDao.query_valid_tyc_field_Info(db, DataInterfaceConstant.TYC_BALANCE_SHEET_INFO, list())
        tyc_valid_field_name_list = [item.name for item in tyc_valid_field_list if item.full_key.startswith("result.corpBalanceSheet") and len(item.full_key.split(".")) == 4]
        corpBalanceSheet = data.get("corpBalanceSheet", [])
        show_data_list = list()
        if corpBalanceSheet:
            for sheet in corpBalanceSheet:
                show_data_list.append({key:value if value else "-" for key, value in sheet.items() if key in tyc_valid_field_name_list})
        records = list()
        record = PrevReportTempInfoResModel.model_construct(
            key = get_uuid(),
            interface_id = str(DataInterfaceConstant.TYC_BALANCE_SHEET_INFO),
            show_title = "资产负债表",
            show_type = DataInterfaceConstant.SHOW_TYPE_BALANCE_SHEET_INFO,
            show_data = show_data_list
        )
        records.append(record)
        logger.info(f"parse_tyc_balance_sheet_info {DataInterfaceConstant.TYC_BALANCE_SHEET_INFO} end")
        return records

    @classmethod
    async def parse_tyc_profit_info(cls, db: AsyncSession, data: Any):
        """
        上市信息--利润表（接口 971）返回结果解析
        param: data 三方接口返回的 result 部分
        """
        logger.info(f"parse_tyc_profit_info {DataInterfaceConstant.TYC_PROFIT_INFO} start")
        tyc_valid_field_list = await ThirdTycReturnFieldInfoDao.query_valid_tyc_field_Info(db, DataInterfaceConstant.TYC_PROFIT_INFO, list())
        tyc_valid_field_name_list = [item.name for item in tyc_valid_field_list if item.full_key.startswith("result.corpProfit") and len(item.full_key.split(".")) == 4]
        corpBalanceSheet = data.get("corpProfit", [])
        show_data_list = list()
        if corpBalanceSheet:
            for sheet in corpBalanceSheet:
                show_data_list.append({key:value if value else "-" for key, value in sheet.items() if key in tyc_valid_field_name_list})
        records = list()
        record = PrevReportTempInfoResModel.model_construct(
            key = get_uuid(),
            interface_id = str(DataInterfaceConstant.TYC_PROFIT_INFO),
            show_title = "利润表",
            show_type = DataInterfaceConstant.SHOW_TYPE_PROFIT_INFO,
            show_data = show_data_list
        )
        records.append(record)
        logger.info(f"parse_tyc_profit_info {DataInterfaceConstant.TYC_PROFIT_INFO} end")
        return records

    @classmethod
    async def parse_tyc_bids_info(cls, db: AsyncSession, data: Any):
        """
        经营信息--企业招投标信息（接口 887）返回结果解析
        param: data 三方接口返回的 result 部分
        """
        logger.info(f"parse_tyc_bids_info {DataInterfaceConstant.TYC_BIDS_INFO} start")
        records = list()
        tyc_valid_field_list = await ThirdTycReturnFieldInfoDao.query_valid_tyc_field_Info(db, DataInterfaceConstant.TYC_BIDS_INFO, list())
        tyc_valid_field_name_list = [item.name for item in tyc_valid_field_list]

        # 添加企业招投标信息
        show_data = await cls._table_change(tyc_valid_field_list, data.get("items",[]))
        for item in show_data["data"]:
            if item["publishTime"] and item["publishTime"] != "-":
                item["publishTime"] = timestamp_to_date_str(int(item["publishTime"]), "%Y-%m-%d")

        column_dict = {item["prop"]: item for item in show_data["columns"]}

        # 目标顺序
        target_order = [
            "publishTime",
            "title",
            "purchaser",
            "type",
            "province",
            "stage",
            "proxy",
            "bidAmount",
            "bidWinner",
            "content"
        ]

        target_result = [target for target in target_order if target in tyc_valid_field_name_list]
        
        # 按顺序取键
        ordered_dict = [column_dict.get(prop) for prop in target_result if column_dict.get(prop, {})]
        show_data["columns"] = ordered_dict
        total = data.get("total", len(data.get("items",[])))
        show_title = f"企业招投标信息 (合计：{total} 条记录)"
        record = PrevReportTempInfoResModel.model_construct(
            key = get_uuid(),
            interface_id = str(DataInterfaceConstant.TYC_BIDS_INFO),
            show_title = show_title,
            show_type = DataInterfaceConstant.SHOW_TYPE_TABLE,
            show_data = show_data
        )
        records.append(record)
        logger.info(f"parse_tyc_bids_info {DataInterfaceConstant.TYC_BIDS_INFO} end")
        return records

    @classmethod
    async def parse_tyc_news_info(cls, db: AsyncSession, data: Any):
        """
        增值服务--新闻舆情（接口 943）返回结果解析
        param: data 三方接口返回的 result 部分
        """
        logger.info(f"parse_tyc_news_info {DataInterfaceConstant.TYC_NEWS_INFO} start")
        records = list()
        tyc_valid_field_list = await ThirdTycReturnFieldInfoDao.query_valid_tyc_field_Info(db, DataInterfaceConstant.TYC_NEWS_INFO, list())
        tyc_valid_field_name_list = [item.name for item in tyc_valid_field_list]

        # 添加新闻舆情信息
        show_data_list = list()
        for item in data.get("items",[]):
            show_data = {field: item[field] for field in tyc_valid_field_name_list}
            if show_data["rtm"] and show_data["rtm"] != "-":
                show_data["rtm"] = timestamp_to_date_str(int(show_data["rtm"]), "%Y-%m-%d %H:%M")
            show_data_list.append(show_data)
        total = data.get("total", len(data.get("items",[])))
        show_title = f"新闻舆情 (合计：{total} 条记录)"
        record = PrevReportTempInfoResModel.model_construct(
            key = get_uuid(),
            interface_id = str(DataInterfaceConstant.TYC_NEWS_INFO),
            show_title = show_title,
            show_type = DataInterfaceConstant.SHOW_TYPE_NEWS_INFO,
            show_data = show_data_list
        )
        records.append(record)
        logger.info(f"parse_tyc_news_info {DataInterfaceConstant.TYC_NEWS_INFO} end")
        return records



    @classmethod
    async def parse_tyc_company_holder_info(cls, db: AsyncSession, data: Any):
        """
        工商信息--企业股东（接口 821）返回结果解析
        param: data 三方接口返回的 result 部分
        """
        logger.info(f"parse_tyc_company_holder_info {DataInterfaceConstant.TYC_COMPANY_HOLDER_INFO} start")
        records = list()
        tyc_valid_field_list = await ThirdTycReturnFieldInfoDao.query_valid_tyc_field_Info(db, DataInterfaceConstant.TYC_COMPANY_HOLDER_INFO, list())
        tyc_valid_field_dict = {item.name: item for item in tyc_valid_field_list}
        
        # 添加企业股东持股比例饼图
        series = list()
        for item in data.get("items",[]):
            capitals = item.get("capital", [])
            if capitals:

                percent = capitals[0].get("percent", "0")
                if percent and len(percent) > 0:
                    percent_f = float(percent.replace("%", ""))
                serie = {
                    "name":item.get("name", ""),
                    "value":percent_f
                }
                series.append(serie)
        show_data = {
            "series":series,
            "unit":"%"
        }
        record_table = PrevReportTempInfoResModel.model_construct(
            key = get_uuid(),
            interface_id = str(DataInterfaceConstant.TYC_COMPANY_HOLDER_INFO),
            show_title = "企业股东持股比例",
            show_type = DataInterfaceConstant.SHOW_TYPE_PIE_CHART,
            show_data = show_data
        )
        records.append(record_table)
        
        tyc_all_field_list = await ThirdTycReturnFieldInfoDao.query_tyc_field_list(db, DataInterfaceConstant.TYC_COMPANY_HOLDER_INFO)
        tyc_field_parent_id_dict = defaultdict(list)
        for all_field in tyc_all_field_list:
            tyc_field_parent_id_dict[all_field.parent_id].append(all_field)

        # 添加企业股东
        table_show_data = {}
        table_heads = list()
        capital_info = tyc_valid_field_dict.get("capital", "")
        capital_child_list = tyc_field_parent_id_dict.get(capital_info.id, [])
        capital_child_parent_id = capital_child_list[0].id
        for field in tyc_valid_field_list:
            if field.name == "name":
                head = {
                    "prop":field.name,
                    "label":field.remark
                }
                table_heads.append(head)
            if field.name in ["amomon", "paymet", "percent"] and field.parent_id == capital_child_parent_id:
                head = {
                    "prop":field.name,
                    "label":field.remark
                }
                table_heads.append(head)
        table_show_data["columns"] = table_heads

        temp_list = list()
        for row in data.get("items",[]):
            capital = row.get("capital", [])
            if len(capital) > 0:
                temp = {
                    "name":row.get("name", ""),
                    "amomon":capital[0].get("amomon", ""),
                    "paymet":capital[0].get("paymet", ""),
                    "percent":capital[0].get("percent", "")
                }
                temp_list.append(temp)
        table_show_data["data"] = temp_list
        total = data.get("total", len(data.get("items",[])))
        show_title = f"企业股东 (合计：{total} 条记录)"
        record = PrevReportTempInfoResModel.model_construct(
            key = get_uuid(),
            interface_id = str(DataInterfaceConstant.TYC_COMPANY_HOLDER_INFO),
            show_title = show_title,
            show_type = DataInterfaceConstant.SHOW_TYPE_TABLE,
            show_data = table_show_data
        )
        records.append(record)
        logger.info(f"parse_tyc_company_holder_info {DataInterfaceConstant.TYC_COMPANY_HOLDER_INFO} end")
        return records

    @classmethod
    async def parse_tyc_company_change_info(cls, db: AsyncSession, data: Any):
        """
        工商信息--变更记录（接口 822）返回结果解析
        param: data 三方接口返回的 result 部分
        """
        logger.info(f"parse_tyc_company_change_info {DataInterfaceConstant.TYC_COMPANY_CHANGE_INFO} start")
        records = list()
        tyc_valid_field_list = await ThirdTycReturnFieldInfoDao.query_valid_tyc_field_Info(db, DataInterfaceConstant.TYC_COMPANY_CHANGE_INFO, list())

        # 添加变更记录
        show_data = await cls._table_change(tyc_valid_field_list, data.get("items",[]))
        total = data.get("total", len(data.get("items",[])))
        show_title = f"变更记录 (合计：{total} 条记录)"
        record = PrevReportTempInfoResModel.model_construct(
            key = get_uuid(),
            interface_id = str(DataInterfaceConstant.TYC_COMPANY_CHANGE_INFO),
            show_title = show_title,
            show_type = DataInterfaceConstant.SHOW_TYPE_TABLE,
            show_data = show_data
        )
        records.append(record)
        logger.info(f"parse_tyc_company_change_info {DataInterfaceConstant.TYC_COMPANY_CHANGE_INFO} end")
        return records

    @classmethod
    async def parse_tyc_judicial_case_info(cls, db: AsyncSession, data: Any):
        """
        司法风险--司法解析（接口 1041）返回结果解析
        param: data 三方接口返回的 result 部分
        """
        logger.info(f"parse_tyc_judicial_case_info {DataInterfaceConstant.TYC_JUDICIAL_CASE_INFO} start")
        records = list()
        tyc_valid_field_list = await ThirdTycReturnFieldInfoDao.query_valid_tyc_field_Info(db, DataInterfaceConstant.TYC_JUDICIAL_CASE_INFO, list())

        # 添加变更记录
        show_data = await cls._table_change(tyc_valid_field_list, data.get("items",[]))
        total = data.get("total", len(data.get("items",[])))
        show_title = f"司法解析 (合计：{total} 条记录)"
        record = PrevReportTempInfoResModel.model_construct(
            key = get_uuid(),
            interface_id = str(DataInterfaceConstant.TYC_JUDICIAL_CASE_INFO),
            show_title = show_title,
            show_type = DataInterfaceConstant.SHOW_TYPE_TABLE,
            show_data = show_data
        )
        records.append(record)
        logger.info(f"parse_tyc_judicial_case_info {DataInterfaceConstant.TYC_JUDICIAL_CASE_INFO} end")
        return records





    @classmethod
    async def _table_change(cls, tyc_valid_field_list: List, example_result: dict):
        table_heads = list()
        show_data = {}
        
        for item in tyc_valid_field_list:
            if item.name == "total":
                continue
            head = {
                "prop":item.name,
                "label":item.remark
            }
            table_heads.append(head)
        show_data["columns"] = table_heads
        show_data["data"] = [
            {
                valid_field.name: item[valid_field.name] if item[valid_field.name] else "-" 
                for valid_field in tyc_valid_field_list if valid_field.name != "total"
            } 
            for item in example_result
        ]
        return show_data
 
    @classmethod
    async def _text_change(cls, tyc_valid_field_dict: dict, example_result: dict):
        show_data_list = list()
        for key, value in example_result.items():
            if not tyc_valid_field_dict.get(key, None):
                continue
            show_data = {
                "label" : tyc_valid_field_dict.get(key, "未知字段").remark,
                "value" : value
            }
            show_data_list.append(show_data)
        return show_data_list

 
    @classmethod
    async def _bar_chart_change(cls, data: Any) -> BarChartTypeModel:
        pass
 
    @classmethod
    async def _pie_chart_change(cls, tyc_valid_field_list: List, example_result: dict, interface_id: int, show_title: str):
        match interface_id:
            case 821:# 工商信息--企业股东
                series = list()
                for item in example_result.get("items",[]):
                    capitals = item.get("capital", [])
                    if capitals:

                        percent = capitals[0].get("percent", "0")
                        if percent and len(percent) > 0:
                            percent_f = float(percent.replace("%", ""))
                        serie = {
                            "name":item.get("name", ""),
                            "value":percent_f
                        }
                        series.append(serie)
                show_data = {
                    "series":series,
                    "unit":"%"
                }
                show_title = f"{show_title}持股比例"
                return show_data, show_title

 
    @classmethod
    async def _line_chart_change(cls, data: Any) -> BarChartTypeModel:
        pass
