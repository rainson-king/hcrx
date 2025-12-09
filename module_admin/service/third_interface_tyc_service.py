from datetime import datetime
import json
import os
import re
import time
from typing import Any
from utils.log_util import logger
import requests
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.dao.third_interface_dao import ThirdTycInterfaceBaseInfoDao, ThirdTycInterfaceDetailInfoDao, ThirdTycInterfaceExtendInfoDao, ThirdTycReturnFieldInfoDao
from module_admin.entity.do.third_interface_do import ThirdTycReturnFieldInfo
from module_admin.entity.vo.tyc_parent_vo import ThirdInterfaceTycReq, TycExtendInfo, TycParentDetailInfo, TycParentInfo
from utils.common_util import get_uuid

class ThirdInterfaceTycService:

    @classmethod
    async def syncThirdInterfaceInfoFromTYC(cls, query_db: AsyncSession,
                                            model: ThirdInterfaceTycReq,
                                            userName: str):
        logger.info(f"syncThirdInterfaceInfoFromTYC userName:{userName}, model:{model}")

        if not model:
            raise ValueError("请求参数不能为空")
        
        if not model.type or model.type not in ["id", "all"]:
            raise ValueError("同步类型不正确")
        
        if model.type == "id":
            if model.oid is None or model.oid <= 0:
                errMsg = f"指定id：[{model.oid}] 不正确"
                raise ValueError(errMsg)
            
            logger.info(f"指定id：{model.oid} 开始同步天眼查数据")
            # 请求天眼查接口查询指定接口（接口id）的基本信息
            await cls._requestSpecifyFromTyc(query_db, userName, model.oid)
            await cls._requestSpecifyExtendFromTyc(query_db, model.oid)
            logger.info(f"指定id：{model.oid} 同步天眼查数据完成")
            return

        logger.info("开始同步天眼查所有数据")
        # 查询父级接口列表（天眼查）的请求URL
        # https://open.tianyancha.com/open-admin/home/parent.json?opened=1
        requestParentUrl = os.environ.get('TYC_GET_PARENT_INTERFACE_URL', 'https://open.tianyancha.com/open-admin/home/parent.json?opened=1')

        if not requestParentUrl:
            logger.error(f"syncThirdInterfaceInfoFromTYC userName:{userName}, request url[{requestParentUrl}] is null")
            raise ValueError("没有配置天眼查接口URL")

        try:
            logger.info(f"requestParentUrl: {requestParentUrl}")
            # 请求天眼查接口查询父级接口列表
            resultParent = requests.get(requestParentUrl)
            logger.info(f"syncThirdInterfaceInfoFromTYC 外部接口返回DATA: {resultParent.text}")
        except Exception as e:
            logger.error(e)
            raise ValueError(f"syncThirdInterfaceInfoFromTYC 请求外部接口失败:{e}")
        
        if resultParent.status_code != 200:
            logger.info(f"syncThirdInterfaceInfoFromTYC error end：{resultParent.status_code}")
            raise ValueError(f"syncThirdInterfaceInfoFromTYC 请求外部接口错误:{resultParent.status_code}")

        try:
            rescode = resultParent.json().get('code')
            resdata = resultParent.json().get('data')
            if rescode != 2000:
                msg = resultParent.json().get('message')
                logger.error(f"syncThirdInterfaceInfoFromTYC end, error:{rescode}, {msg}")
                raise ValueError(f"syncThirdInterfaceInfoFromTYC 外部接口返回错误:{rescode}, {msg}")

            if resdata and len(resdata) != 0:
                for item in resdata:
                    # 保存父级接口
                    tycParentInfo = TycParentInfo(**item)
                    tycParentInfo.oid = item.get('id')
                    tycParentInfo.last_sync_time = datetime.now()
                    tycParentInfo.show_id = get_uuid()
                    try:
                        await ThirdTycInterfaceBaseInfoDao.create_tyc(query_db, tycParentInfo, userName)
                        await query_db.commit()
                    except Exception as e:
                        await query_db.rollback()
                        raise e
                    # 查询指定父级下接口列表（天眼查）的请求URL
                    await cls._requestPageFromTyc(query_db, userName, tycParentInfo.oid)
                    logger.info(f"父级id:{tycParentInfo.oid}的数据同步完成")
                logger.info("同步天眼查所有数据完成")
            else:
                logger.error(f"syncThirdInterfaceInfoFromTYC end, resData:{resdata} is null")
        except Exception as e:
            logger.error(e)
            raise ValueError(f"syncThirdInterfaceInfoFromTYC 解析数据失败: {e}")

    @classmethod
    async def _requestPageFromTyc(cls, query_db: AsyncSession,
                                    userName: str,
                                    parentId: int):

        # 查询指定父级下接口列表（天眼查）的请求URL
        # https://open.tianyancha.com/open-admin/openInterface/page.json?opened=1&parentId=1162&ps=50&pn=1
        requestPageUrl = os.environ.get('TYC_GET_PAGE_INTERFACE_URL', 'https://open.tianyancha.com/open-admin/openInterface/page.json?opened=1&ps=50&pn=1&parentId=')
        if not requestPageUrl:
            logger.error(f"requestPageFromTyc userName:{userName}, request url[{requestPageUrl}] is null")
            raise ValueError("没有配置天眼查接口URL")

        try:
            url = requestPageUrl + str(parentId)
            logger.info(f"requestPageUrl: {url}")
            # 查询指定父级下接口列表（天眼查）的请求URL
            result = requests.get(url)
            # logger.info(f"requestPageFromTyc 外部接口返回DATA: {result.text}")
        except Exception as e:
            logger.error(e)
            raise ValueError(f"requestPageFromTyc 请求外部接口失败:{e}")
        
        if result.status_code != 200:
            logger.info(f"requestPageFromTyc error end：{result.status_code}")
            raise ValueError(f"requestPageFromTyc 请求外部接口错误:{result.status_code}")

        try:
            rescode = result.json().get('code')
            resdata = result.json().get('data')
            if rescode != 2000:
                msg = result.json().get('message')
                logger.error(f"requestPageFromTyc end, error:{rescode}, {msg}")
                raise ValueError(f"requestPageFromTyc 外部接口返回错误:{rescode}, {msg}")

            if resdata and len(resdata) != 0:
                for item in resdata.get("items"):
                    id = item.get("id")
                    logger.info(f"requestPageFromTyc id: {id} currentTime: {datetime.now()}")
                    # 请求天眼查接口查询指定接口（接口id）的基本信息
                    await cls._requestSpecifyFromTyc(query_db, userName, id)
                    await cls._requestSpecifyExtendFromTyc(query_db, id)
                    # 每次执行后休息1秒
                    time.sleep(1)
            else:
                logger.error(f"requestPageFromTyc end, resData:{resdata} is null")
        except Exception as e:
            logger.error(e)
            raise ValueError(f"requestPageFromTyc 解析数据失败:{e}")


    @classmethod
    async def _requestSpecifyFromTyc(cls, query_db: AsyncSession,
                                    userName: str,
                                    id: int):

        # 查询指定接口（接口id）的基本信息的请求URL
        # https://open.tianyancha.com/open-admin/interface/uni.json?id=1029
        requestSpecifyUrl = os.environ.get('TYC_GET_SPECIFY_INTERFACE_URL', 'https://open.tianyancha.com/open-admin/interface/uni.json?id=')
        if not requestSpecifyUrl:
            logger.error(f"requestSpecifyFromTyc userName:{userName}, request url[{requestSpecifyUrl}] is null")
            raise ValueError("没有配置天眼查接口URL")
        try:
            url = requestSpecifyUrl + str(id)
            logger.info(f"requestSpecifyUrl: {url}")
            # 查询指定父级下接口列表（天眼查）的请求URL
            result = requests.get(url)
        except Exception as e:
            logger.error(e)
            raise ValueError(f"requestSpecifyFromTyc 请求外部接口失败:{e}")
        
        if result.status_code != 200:
            logger.info(f"requestSpecifyFromTyc error end：{result.status_code}")
            raise ValueError(f"requestSpecifyFromTyc 请求外部接口错误:{result.status_code}")

        try:
            rescode = result.json().get('code')
            resdata = result.json().get('data')
            if rescode != 2000:
                msg = result.json().get('message')
                logger.error(f"requestSpecifyFromTyc end, error:{rescode}, {msg}")
                raise ValueError(f"requestSpecifyFromTyc 外部接口返回错误:{rescode}, {msg}")

            if resdata and len(resdata) != 0:
                
                # 保存接口信息
                tycParentInfo = TycParentInfo(**resdata)
                tycParentInfo.oid = resdata.get('id')
                tycParentInfo.last_sync_time = datetime.now()
                tycParentInfo.show_id = get_uuid()

                tycParentDetailInfo = TycParentDetailInfo(**resdata)
                tycParentDetailInfo.fid = resdata.get('id')
                if resdata.get('requestParam') == "(null)":
                    tycParentDetailInfo.request_param = None
                if resdata.get('returnParam') == "(null)":
                    tycParentDetailInfo.return_param = None
                if resdata.get('returnWrongExample') == "(null)":
                    tycParentDetailInfo.return_wrong_example = None
                if resdata.get('requestExample') == "(null)":
                    tycParentDetailInfo.request_example = None
                if resdata.get('returnCorrectExample') == "(null)":
                    tycParentDetailInfo.return_correct_example = None

                """清除 JSON 文本中的非法控制字符"""
                def clean_json_text(text: str) -> str:
                    # 正则匹配所有 ASCII 控制字符（除了允许的 \t\n\r）
                    control_chars = re.compile(r'[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]')
                    return control_chars.sub('', text)

                tycParentDetailInfo.request_param_json = json.loads(resdata.get('requestParam')) if resdata.get('requestParam') and resdata.get('requestParam') != "(null)" else {}
                tycParentDetailInfo.return_param_json = json.loads(resdata.get('returnParam')) if resdata.get('returnParam') and resdata.get('returnParam') != "(null)" else {}
                if resdata.get('returnWrongExample') and resdata.get('returnWrongExample') != "(null)":
                    # 先清洗响应文本，再解析 JSON
                    cleaned_text = clean_json_text(resdata.get('returnWrongExample'))
                    try:
                        # 用 json 模块手动解析清洗后的文本
                        tycParentDetailInfo.return_wrong_example_json = json.loads(cleaned_text)
                    except Exception as e:
                        logger.error(f"returnWrongExample json change exception {e}")
                        tycParentDetailInfo.return_wrong_example_json = {}
                else:
                    tycParentDetailInfo.return_wrong_example_json = {}

                if resdata.get('requestExample') and resdata.get('requestExample') != "(null)":
                    # 先清洗响应文本，再解析 JSON
                    cleaned_text = clean_json_text(resdata.get('requestExample'))
                    try:
                        # 用 json 模块手动解析清洗后的文本
                        tycParentDetailInfo.request_example_json = json.loads(cleaned_text)
                    except Exception as e:
                        logger.error(f"requestExample json change exception {e}")
                        tycParentDetailInfo.request_example_json = {}
                else:
                    tycParentDetailInfo.request_example_json = {}

                if resdata.get('returnCorrectExample') and resdata.get('returnCorrectExample') != "(null)":
                    # 先清洗响应文本，再解析 JSON
                    cleaned_text = clean_json_text(resdata.get('returnCorrectExample'))
                    try:
                        # 用 json 模块手动解析清洗后的文本
                        tycParentDetailInfo.return_correct_example_json = json.loads(cleaned_text)
                    except Exception as e:
                        logger.error(f"returnCorrectExample json change exception {e}")
                        tycParentDetailInfo.return_correct_example_json = {}
                else:
                    tycParentDetailInfo.return_correct_example_json = {}
                
                try:
                    await ThirdTycInterfaceBaseInfoDao.create_tyc(query_db, tycParentInfo, userName)
                    await ThirdTycInterfaceDetailInfoDao.create_tyc_detail(query_db, tycParentDetailInfo)

                    # json解析成字段属性
                    if resdata.get('id') == 426:# 返回字段特殊，需要单独处理
                        fieldList = list()
                        # 遍历所有顶层键，获取对应对象
                        for key in tycParentDetailInfo.return_param_json.keys():
                            fieldList.extend(await cls._extractAllFields(tycParentDetailInfo.return_param_json[key], resdata.get('id'), None, None, userName, key))
                    else:
                        fieldList = await cls._extractAllFields(tycParentDetailInfo.return_param_json, resdata.get('id'), None, None, userName, None)
                        if resdata.get('id') == 1117:# 返回字段特殊，需要单独处理
                            # 步骤1：构建「ID→对象」的映射字典
                            idObjMap = {obj.id: obj for obj in fieldList}
                            def getRootParentName(currentParentId: str) -> str:
                                """
                                递归查找根父级名称
                                """
                                parentObj = idObjMap.get(currentParentId)
                                if not parentObj:
                                    return ""
                                if parentObj.parent_id is None or parentObj.parent_id == "":
                                    return parentObj.name
                                return getRootParentName(parentObj.parent_id)
                            # 遍历修改
                            for obj in fieldList:
                                if obj.parent_id is not None and obj.parent_id != "":
                                    parentName = getRootParentName(obj.parent_id)
                                    splitParts = parentName.split("=")
                                    splits = splitParts[-1].split(")")
                                    obj.extend_info = splits[0] if splits else ""
                    # 批量保存属性字段
                    await ThirdTycReturnFieldInfoDao.create_tyc_field(query_db, fieldList)
                
                    await query_db.commit()
                except Exception as e:
                    await query_db.rollback()
                    raise e
            else:
                logger.error(f"requestSpecifyFromTyc end, resData:{resdata} is null")
        except Exception as e:
            logger.error(e)
            raise ValueError(f"requestSpecifyFromTyc 解析数据失败:{e}")

    @classmethod
    async def _extractAllFields(cls, data: Any, oid: int, parentId: str, parentKey: str, userName: str, extendInfo: str):
        """
        递归提取 JSON 结构中所有带 name 属性的字段名
        :param data: 解析后的 Python 字典/列表
        :return: 列表
        """
        fields = list()  # 创建空列表
        id = parentId
        full_key = parentKey
        # 如果是字典，遍历所有值
        if isinstance(data, dict):
            # 若当前字典包含 "name" 字段
            if "name" in data:
                if isinstance(data["name"], str):
                    name = data.get("name", "")
                    require= 1 if data.get("require", True) else 0
                    if name in ["result", "reason", "error_code", \
                                "result(entityType=2)", "result(entityType=3)", "result(entityType=4)", \
                                    "result(entityType=5)", "result(entityType=6)", "result(entityType=9)"] and parentId is None:
                        require = 0
                    # 拼接完整路径（可选，如不需要路径可删除这行，直接用 current_key）
                    full_key = f"{parentKey}.{name}" if parentKey else name    
                    tycFieldInfo = ThirdTycReturnFieldInfo(
                        id=get_uuid(),
                        oid=oid,
                        parent_id=parentId,
                        sample=cls._format_sample_value(data.get("sample", "")),
                        name=data.get("name", ""),
                        remark=data.get("remark", ""),
                        notice=data.get("notice", ""),
                        type=data.get("type", ""),
                        require=require,
                        full_key=full_key,
                        create_by=userName,
                        create_time=datetime.now(),
                        update_time=datetime.now(),
                        update_by=userName,
                        extend_info=extendInfo
                    )
                    fields.append(tycFieldInfo)
                    id = tycFieldInfo.id
            # 递归遍历字典的所有值（包括 "_"、"_child" 等嵌套结构）
            for key in data.keys():
                result = await cls._extractAllFields(data[key], oid, id, full_key, userName, extendInfo)
                fields.extend(result)

        # 如果是列表（如 items 是 Array 类型，可能包含多个子对象），遍历列表元素
        elif isinstance(data, list):
            for item in data:
                fields.extend(await cls._extractAllFields(item, oid, id, full_key, userName, extendInfo))
        return fields
    
    @classmethod
    def _format_sample_value(cls, value):
        """统一格式化 sample 字段值为字符串"""
        if value is None:
            return ""  # 或保留 None（如果数据库允许 sample 为 NULL）
        # 转为字符串（处理整数、布尔等类型）
        return str(value)
    
    @classmethod
    async def _requestSpecifyExtendFromTyc(cls, query_db: AsyncSession,
                                    fid: int):

        # 请求天眼查接口查询指定接口（接口id）的扩展信息
        # 查询指定接口（接口id）的扩展信息（天眼查）的请求URL
        # https://open.tianyancha.com/open-admin/open/interface/findDocById.json?fId=1077
        requestSpecifyExtendUrl = os.environ.get('TYC_GET_SPECIFY_INTERFACE_EX_URL', 'https://open.tianyancha.com/open-admin/open/interface/findDocById.json?fId=')
        if not requestSpecifyExtendUrl:
            logger.error(f"requestSpecifyExtendFromTyc request url[{requestSpecifyExtendUrl}] is null")
            raise ValueError("没有配置天眼查接口URL")
        try:
            url = requestSpecifyExtendUrl + str(fid)
            logger.info(f"requestSpecifyExtendUrl: {url}")
            # 查询指定父级下接口列表（天眼查）的请求URL
            result = requests.get(url)
            # logger.info(f"requestSpecifyExtendFromTyc 外部接口返回DATA: {result.text}")
        except Exception as e:
            logger.error(e)
            raise ValueError(f"requestSpecifyExtendFromTyc 请求外部接口失败:{e}")
        
        if result.status_code != 200:
            logger.info(f"requestSpecifyExtendFromTyc error end：{result.status_code}")
            raise ValueError(f"requestSpecifyExtendFromTyc 请求外部接口错误:{result.status_code}")

        try:
            rescode = result.json().get('code')
            resdata = result.json().get('data')
            if rescode != 2000:
                msg = result.json().get('message')
                logger.error(f"requestSpecifyExtendFromTyc end, error:{rescode}, {msg}")
                raise ValueError(f"requestSpecifyExtendFromTyc 外部接口返回错误:{rescode}, {msg}")

            if resdata and len(resdata) != 0:
                for item in resdata:
                    # 保存接口信息
                    tycExtendInfo = TycExtendInfo(**item)
                    tycExtendInfo.oid = item.get('id')
                    try:
                        await ThirdTycInterfaceExtendInfoDao.create_tyc_extend(query_db, tycExtendInfo)
                        await query_db.commit()
                    except Exception as e:
                        await query_db.rollback()
                        raise e
            else:
                logger.error(f"requestSpecifyExtendFromTyc end, resData:{resdata} is null")
        except Exception as e:
            logger.error(e)
            raise ValueError(f"requestSpecifyExtendFromTyc 解析数据失败:{e}")

    @classmethod
    async def _generate_full_key(cls, db: AsyncSession, data_list, user_name: str):
        if not data_list:
            return []
        # 1. 构建节点映射（id -> 节点字典）和父子关系映射（parent_id -> 子节点列表）
        node_map = {}  # {id: 节点字典}
        parent_child_map = {}  # {parent_id: [子节点列表]}
        
        for node in data_list:
            node_id = node.id
            parent_id = node.parent_id
            
            # 初始化节点，默认 full_key 为空
            node_map[node_id] = {
                "id": node_id,
                "parent_id": parent_id,
                "name": node.name,
                "full_key": None  # 待赋值
            }
            
            # 构建父子映射：parent_id 为 NULL 时用 'root' 标识根节点
            parent_key = parent_id if parent_id is not None else "root"
            if parent_key not in parent_child_map:
                parent_child_map[parent_key] = []
            parent_child_map[parent_key].append(node_id)
        
        # 2. 递归函数：生成节点的 full_key
        def recursive_set_full_key(node_id, parent_full_key):
            node = node_map[node_id]
            # 拼接 full_key：根节点无父节点，full_key 为自身 name；子节点为 父full_key.当前name
            if parent_full_key is None:
                node["full_key"] = node["name"]
            else:
                node["full_key"] = f"{parent_full_key}.{node['name']}"
            
            # 处理当前节点的子节点
            child_ids = parent_child_map.get(node_id, [])
            for child_id in child_ids:
                recursive_set_full_key(child_id, node["full_key"])
        
        # 3. 从根节点（parent_id = NULL）开始遍历
        root_node_ids = parent_child_map.get("root", [])
        for root_id in root_node_ids:
            recursive_set_full_key(root_id, parent_full_key=None)
        
        # 4. 返回包含 full_key 的节点列表（与原始数据结构对齐）
        result = []
        try:
            for node in data_list:
                node_id = node.id
                # 补充 full_key 到原始数据
                node.full_key = node_map[node_id]["full_key"]
                record = {
                    "id": node_id,
                    "full_key": node_map[node_id]["full_key"],
                    "update_by": user_name,
                    "update_time": datetime.now()
                }
                result.append(record)
                await ThirdTycReturnFieldInfoDao.batch_upd_tyc_field_full_key(db, record)
            await db.commit()
        except Exception as e:
            await db.rollback()
            raise e
        return result

    @classmethod
    async def update_field_full_key(cls, db: AsyncSession,
                                    model: ThirdInterfaceTycReq,
                                    user_name: str):
        logger.info(f"update_field_full_key user_name:{user_name}, model:{model}")
        if model.type == "all":
            pass
        else:
            if model.oid:
                tyc_field_list = await ThirdTycReturnFieldInfoDao.query_tyc_field_list(db, model.oid)
                await cls._generate_full_key(db, tyc_field_list, user_name)
        logger.info(f"update_field_full_key user_name:{user_name}, model:{model}")
