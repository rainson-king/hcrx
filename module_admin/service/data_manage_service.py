from collections import deque
import json
from functools import lru_cache
from urllib.parse import parse_qs, quote
from typing import Any, Dict, List, Optional, Set, Tuple, TypeVar
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from config.constant import DataInterfaceConstant, DataToolInterfaceConstant
from config.env import TianYanChaConfig, WeiFengQiConfig
from module_admin.dao.dict_dao import DictDataDao
from module_admin.dao.third_interface_dao import ThirdTycInterfaceBaseInfoDao, ThirdTycInterfaceDetailInfoDao, \
    ThirdTycReturnFieldInfoDao, ThirdWfqInterfaceBaseInfoDao, ThirdWfqInterfaceDetailInfoDao, ThirdWfqReturnFieldInfoDao
from module_admin.entity.do.third_interface_do import ThirdTycReturnFieldInfo, ThirdWfqReturnFieldInfo
from module_admin.entity.vo.data_manage_vo import TycInterfaceFieldReqModel, TycInterfaceInfoReqModel, \
    TycInterfaceInfoResModel, TycInterfaceListReqModel, TycInterfaceListResModel, TycInterfaceReqModel, \
    TycReturnFieldResModel, WfqInterfaceFieldReqModel, WfqInterfaceInfoReqModel, WfqInterfaceInfoResModel, \
    WfqInterfaceListReqModel, WfqInterfaceListResModel, WfqInterfaceReqModel, WfqReturnFieldResModel, \
    TycInterfaceToolReqModel
from module_admin.entity.vo.user_vo import UserInfoModel
from module_app.entity.vo.app_common_vo import SysDictResModel, ValueLabelResModel
from module_tool.util.function_data_util import fetch_data, wfq_fetch_data, wfq_fetch_post
from utils.common_util import sqlalchemy_model_to_dict
from utils.log_util import logger
from utils.page_util import PageRespModel

T = TypeVar("T", bound=BaseModel)


class DataManageService:

    @classmethod
    async def queryTycErrorCodeList(cls, db: AsyncSession) -> List[SysDictResModel]:
        logger.info("queryTycErrorCodeList start")

        # 天眼查错误代码
        errorCodeList = await DictDataDao.query_dict_data_list(db, "tyc_error_code")
        if errorCodeList is None:
            logger.info("queryTycErrorCodeList end no error code info")
            return []
        result = [
            {"code": int(dict_data.dict_value), "value": dict_data.dict_label}
            for dict_data in errorCodeList
        ]

        logger.info("queryTycErrorCodeList end")
        return result

    @classmethod
    async def queryTycDictList(cls, db: AsyncSession, showId: str) -> List[ValueLabelResModel]:
        logger.info(f"queryTycDictList start showId:{showId}")
        tycInterfaceInfo = await ThirdTycInterfaceBaseInfoDao.query_tyc_interface_info(db, showId)
        if not tycInterfaceInfo:
            logger.error(f"queryTycDictList showId:{showId}, interface is not exists")
            raise ValueError("该接口不存在")
        if tycInterfaceInfo.oid == 426:
            type = "tyc_special_risk_type"
        elif tycInterfaceInfo.oid == 1117:
            type = "tyc_special_company_type"
        else:
            logger.info(f"queryTycDictList interface id:[{tycInterfaceInfo.oid}] is incorrect")
            return []

        # 查询字典表
        dictList = await DictDataDao.query_dict_data_list(db, type)
        if list is None:
            logger.info("queryTycDictList end no data")
            return []
        result = [
            {"value": int(dictData.dict_value), "label": dictData.dict_label}
            for dictData in dictList
        ]

        logger.info(f"queryTycDictList end type:{type}")
        return result

    @classmethod
    async def queryTycInterfaceList(cls, db: AsyncSession,
                                    model: TycInterfaceListReqModel) -> PageRespModel[TycInterfaceListResModel]:
        logger.info(f"queryTycInterfaceList start model:{model}")
        # 获得所有的接口大分类
        dictResult = await ThirdTycInterfaceBaseInfoDao.query_tyc_interface_type_list(db)

        list = await ThirdTycInterfaceBaseInfoDao.query_tyc_interface_list(db, model, dictResult)
        logger.info(f"queryTycInterfaceList end model:{model}")
        return list

    @classmethod
    async def queryTycInterfaceInfo(cls, db: AsyncSession,
                                    showId: str,
                                    selType: str) -> TycInterfaceInfoResModel:
        logger.info(f"queryTycInterfaceInfo start showId:{showId}, selType:{selType}")
        if not showId:
            raise ValueError("请求参数为空")

        tycInterfaceInfo = await ThirdTycInterfaceBaseInfoDao.query_tyc_interface_info(db, showId)
        if not tycInterfaceInfo:
            logger.error(f"queryTycInterfaceInfo showId:{showId}, interface is not exists")
            raise ValueError("该接口不存在")

        logger.info(f"tycInterfaceInfo.oid:{tycInterfaceInfo.oid}")
        tycdetailInfo = await ThirdTycInterfaceDetailInfoDao.query_tyc_interface_detail_info(db, tycInterfaceInfo.oid)
        if tycdetailInfo.fid == 1117:
            if not selType or selType == "0":
                selType = "2"  # 默认：2-香港公司
            name = f"result(entityType={selType})"
            fields = ["error_code", "reason", name]
            tycdetailInfo.return_param_json = {
                key: tycdetailInfo.return_param_json[key]
                for key in tycdetailInfo.return_param_json
                if key in set(fields)
            }
        elif tycdetailInfo.fid == 426:
            if not selType or selType == "0":
                selType = "1"  # 默认：1-严重违法_企业
            tycdetailInfo.return_param_json = tycdetailInfo.return_param_json.get(selType, {})

        # 将 JSON 字典转为查询字符串（key=name，value=sample）
        def _requestJsonParse(data: Any) -> Optional[str]:
            """
            将 JSON 字典转为查询字符串（key=name，value=sample）
            :param data: 解析后的 JSON 字典
            :return: 拼接后的查询字符串
            """
            # 遍历每个字段，提取 (name, sample) 对
            queryParts = []
            for fieldInfo in data.values():
                key = fieldInfo.get("name")
                value = fieldInfo.get("sample")
                if key and value is not None:
                    # 对 value 进行 URL 编码（处理特殊字符）
                    safeValue = quote(str(value), safe='')  # safe='' 表示所有特殊字符都编码
                    queryParts.append(f"{key}={safeValue}")

            # 用 & 连接所有 key=value 部分
            return "&".join(queryParts)

        queryParts = _requestJsonParse(tycdetailInfo.request_param_json)
        # 天眼查token3
        tokenThreeList = await DictDataDao.query_dict_data_list(db, "tyc_token_three_interface")
        result = []
        if tokenThreeList is None:
            logger.info("queryTycInterfaceInfo end no config tyc_token_three_interface info")
        else:
            result = {
                int(dictData.dict_value)
                for dictData in tokenThreeList
            }

        tycInterfaceDetailInfo = TycInterfaceInfoResModel.model_construct(
            **sqlalchemy_model_to_dict(tycdetailInfo, exclude_fields=["id"]),
            **sqlalchemy_model_to_dict(tycInterfaceInfo, exclude_fields=["furl"]),
            furl=f"{DataInterfaceConstant.TYC_REQUEST_URL}{tycInterfaceInfo.furl}",
            fsampleUrl=f"{DataInterfaceConstant.TYC_REQUEST_URL}{tycInterfaceInfo.furl}?{queryParts}",
            resContentType="JSON",
            token="token3" if tycInterfaceInfo.oid in result else "token2"
        )

        logger.info(f"queryTycInterfaceInfo end showId:{showId}, selType:{selType}")
        return tycInterfaceDetailInfo

    @classmethod
    async def getTycSpecialReturnFieldList(cls, db: AsyncSession, showId: str, selType: str) -> List[
        TycReturnFieldResModel]:
        logger.info(f"getTycSpecialReturnFieldList start showId:{showId}, selType:{selType}")

        tycInterfaceInfo = await ThirdTycInterfaceBaseInfoDao.query_tyc_interface_info(db, showId)
        if not tycInterfaceInfo:
            logger.error(f"getTycSpecialReturnFieldList showId:{showId}, interface is not exists")
            raise ValueError("该接口不存在")

        logger.info(f"getTycSpecialReturnFieldList.oid:{tycInterfaceInfo.oid}")
        if tycInterfaceInfo.oid == 426:
            if not selType or selType == "0":
                selType = "1"  # 默认：1-严重违法_企业
            tycFieldList = await ThirdTycReturnFieldInfoDao.query_tyc_special_field_list(db, tycInterfaceInfo.oid,
                                                                                         selType)
        elif tycInterfaceInfo.oid == 1117:
            tycFieldList = await ThirdTycReturnFieldInfoDao.query_tyc_field_list(db, tycInterfaceInfo.oid)
        else:
            logger.error("getTycSpecialReturnFieldList id：{} is not special interface")
            raise ValueError("该接口不是特殊接口")

        # 步骤1：按 parent_id 分组，key=parent_id，value=子字段列表（模型实例）
        def _groupByParentId(fieldList: List[ThirdTycReturnFieldInfo]) -> Dict[
            Optional[str], List[ThirdTycReturnFieldInfo]]:
            """
            按 parent_id 分组 ThirdTycReturnFieldInfo 列表
            :param field_list: 要分组的模型实例列表
            :return: 分组后的字典，key=parent_id（可能为 None），value=对应分组的实例列表
            """
            groupedDict = {}

            for field in fieldList:
                # 获取当前实例的 parent_id（可能为 None，需特殊处理）
                parentId = field.parent_id
                groupedDict.setdefault(parentId, []).append(field)
            return groupedDict

        groupedDict = _groupByParentId(tycFieldList)

        # 步骤2：递归给每个字段添加 children，并转为字典（避免直接修改模型实例）
        def _addChildren(field: ThirdTycReturnFieldInfo) -> Dict[str, Any]:
            # 模型实例转字典（只保留需要的字段，可按需调整）
            fieldDict = {
                "id": field.id,
                "sample": field.sample,
                "name": field.name,
                "remark": field.remark,
                "notice": field.notice,
                "type": field.type,
                "require": True if field.require else False,
                "status": True if field.status == 1 else False
            }
            # 获取当前字段的子字段列表（parent_id = 当前字段的 id）
            children = groupedDict.get(field.id, [])
            if children:
                # 递归处理子字段，添加到 children 键中
                fieldDict["children"] = [_addChildren(child) for child in children]
            return fieldDict

        # 特殊企业基本信息：1117（默认：2-香港公司）
        if tycInterfaceInfo.oid == 1117:
            if not selType or selType == "0":
                selType = "2"  # 默认：2-香港公司
            name = f"result(entityType={selType})"
            returnFieldDict = {
                "error_code", "reason", name
            }
            # 步骤3：筛选顶级字段（parent_id=None），构建最终嵌套结构
            topFields = groupedDict.get(None, [])  # parent_id 为 None 的是顶级字段
            nestedResult = [_addChildren(field) for field in topFields if field.name in returnFieldDict]

        # 天眼风险详情：426（默认：1-严重违法_企业）
        elif tycInterfaceInfo.oid == 426:
            # 步骤3：筛选顶级字段（parent_id=None），构建最终嵌套结构
            topFields = groupedDict.get(None, [])  # parent_id 为 None 的是顶级字段
            nestedResult = [_addChildren(field) for field in topFields]

        logger.info(f"getTycSpecialReturnFieldList end showId:{showId}, selType:{selType}")
        return nestedResult

    @classmethod
    async def updTycStatus(cls, db: AsyncSession,
                           model: TycInterfaceInfoReqModel,
                           userName: str):
        logger.info(f"updTycStatus start model:{model}, userName:{userName}")

        tycInterfaceInfo = await ThirdTycInterfaceBaseInfoDao.query_tyc_interface_info(db, model.show_id)
        if not tycInterfaceInfo:
            logger.error(f"updTycStatus showId:{model.show_id}, interface is not exists")
            raise ValueError("该接口不存在")

        tycBaseInfo = {
            "id": tycInterfaceInfo.id,
            "status": 0 if model.status else 1
        }

        try:
            await ThirdTycInterfaceBaseInfoDao.edit_tyc(db, tycBaseInfo, userName)
            await db.commit()
            logger.info(f"updTycStatus end model:{model}, userName:{userName}")
        except Exception as e:
            await db.rollback()
            logger.info(f"updTycStatus end exception:{e}")
            raise e

    @classmethod
    async def queryTycReturnFieldList(cls, db: AsyncSession, showId: str) -> List[TycReturnFieldResModel]:
        logger.info(f"queryTycReturnFieldList start showId:{showId}")
        tycInterfaceInfo = await ThirdTycInterfaceBaseInfoDao.query_tyc_interface_info(db, showId)
        if not tycInterfaceInfo:
            logger.error(f"queryTycReturnFieldList showId:{showId}, interface is not exists")
            raise ValueError("该接口不存在")

        logger.info(f"tycInterfaceInfo.oid:{tycInterfaceInfo.oid}")

        tycFieldList = await ThirdTycReturnFieldInfoDao.query_tyc_field_list(db, tycInterfaceInfo.oid)

        # 步骤1：按 parent_id 分组，key=parent_id，value=子字段列表（模型实例）
        def _groupByParentId(fieldList: List[ThirdTycReturnFieldInfo]) -> Dict[
            Optional[str], List[ThirdTycReturnFieldInfo]]:
            """
            按 parent_id 分组 ThirdTycReturnFieldInfo 列表
            :param field_list: 要分组的模型实例列表
            :return: 分组后的字典，key=parent_id（可能为 None），value=对应分组的实例列表
            """
            groupedDict = {}

            for field in fieldList:
                # 获取当前实例的 parent_id（可能为 None，需特殊处理）
                parentId = field.parent_id
                groupedDict.setdefault(parentId, []).append(field)
            return groupedDict

        groupedDict = _groupByParentId(tycFieldList)

        # 步骤2：递归给每个字段添加 children，并转为字典（避免直接修改模型实例）
        def _addChildren(field: ThirdTycReturnFieldInfo) -> Dict[str, Any]:
            # 模型实例转字典（只保留需要的字段，可按需调整）
            fieldDict = {
                "id": field.id,
                "sample": field.sample,
                "name": field.name,
                "remark": field.remark,
                "notice": field.notice,
                "type": field.type,
                "require": True if field.require else False,
                "status": True if field.status == 1 else False
            }
            # 获取当前字段的子字段列表（parent_id = 当前字段的 id）
            children = groupedDict.get(field.id, [])
            if children:
                # 递归处理子字段，添加到 children 键中
                fieldDict["children"] = [_addChildren(child) for child in children]
            return fieldDict

        # 步骤3：筛选顶级字段（parent_id=None），构建最终嵌套结构
        topFields = groupedDict.get(None, [])  # parent_id 为 None 的是顶级字段
        nestedResult = [_addChildren(field) for field in topFields]
        logger.info(f"queryTycReturnFieldList end showId:{showId}")
        return nestedResult

    @classmethod
    async def updTycFieldStatus(cls, db: AsyncSession,
                                model: TycInterfaceFieldReqModel,
                                userName: str):
        logger.info(f"updTycFieldStatus start model:{model}, userName:{userName}")
        model.selType = str(model.selType) if model.selType else ""
        tycInterfaceInfo = await ThirdTycInterfaceBaseInfoDao.query_tyc_interface_info(db, model.show_id)
        if not tycInterfaceInfo:
            logger.error(f"updTycFieldStatus showId:{model.show_id}, interface is not exists")
            raise ValueError("该接口不存在")
        if tycInterfaceInfo.oid in [1117, 426]:
            if not model.selType:
                logger.error(f"updTycFieldStatus showId:{model.show_id}, interface 1117 or 426, model.selType is null")
                raise ValueError("接口【特殊企业基本信息】和【天眼风险详情】时, 类型不能为空")

            # 特殊接口处理（1117，426）
            await cls._specialInterfaceHandle(db, model, userName, tycInterfaceInfo.oid)
            return

        # 所有字段都是启用
        tycAllFieldInfos = await ThirdTycReturnFieldInfoDao.query_tyc_field_list(db, tycInterfaceInfo.oid)
        if not model.ids or len(model.ids) == 0:
            upd_tyc_field_id_list, upd_status = await cls._allFieldHandle(tycAllFieldInfos)
            upd_tyc_field_id_list_two = list()
        else:
            upd_tyc_field_id_list, upd_status, upd_tyc_field_id_list_two, upd_status_two = await cls._tycAllFieldHandleWithIds(
                db, model.ids, tycAllFieldInfos)
        try:
            total = len(upd_tyc_field_id_list) + len(upd_tyc_field_id_list_two)
            if total == 0:
                logger.info("updTycFieldStatus end no update data")
                return
            if len(upd_tyc_field_id_list) > 0:
                await ThirdTycReturnFieldInfoDao.batch_upd_tyc_field_status(db, upd_tyc_field_id_list, userName,
                                                                            upd_status)
            if len(upd_tyc_field_id_list_two) > 0:
                await ThirdTycReturnFieldInfoDao.batch_upd_tyc_field_status(db, upd_tyc_field_id_list_two, userName,
                                                                            upd_status_two)

            await db.commit()
            logger.info(f"updTycFieldStatus end model:{model}, userName:{userName}")
        except Exception as e:
            await db.rollback()
            logger.info(f"updTycFieldStatus end exception:{e}")
            raise e

    @classmethod
    async def _allFieldHandle(cls, allFieldInfos: List[T]):
        upd_field_id_list = list()
        requireFalseFields = set()
        for fieldInfo in allFieldInfos:
            if fieldInfo.status == 1:
                if fieldInfo.require:
                    upd_field_id_list.append(fieldInfo.id)
                else:
                    requireFalseFields.add(fieldInfo.id)
        if requireFalseFields:
            logger.info(f"_allFieldHandle model.ids is null, requireFalseFields: {requireFalseFields}, can not update")
        return upd_field_id_list, 0

    @classmethod
    async def _tycAllFieldHandleWithIds(cls, db: AsyncSession, ids: List[str],
                                        tycAllFieldInfos: List[ThirdTycReturnFieldInfo]):
        tycFieldInfos = await ThirdTycReturnFieldInfoDao.query_tyc_field_Info(db, ids)
        if not tycFieldInfos:
            logger.error(f"_tycAllFieldHandleWithIds ids:{ids}, field is not exists")
            raise ValueError("该字段属性不存在")

        fieldDict = {
            item.id
            for item in tycFieldInfos
        }
        return await cls._allFieldHandleWithIds(tycAllFieldInfos, fieldDict)

    @classmethod
    async def _allFieldHandleWithIds(cls, allFieldInfos: List[T], selFieldDict: dict):
        """
        按 allFieldInfos 和 selFieldDict 对比获得所有更新字段列表
        :param allFieldInfos: 所有字段列表
        :param selFieldDict: 所有选中字段字典
        :return: 更新列表
        """

        updFieldInfoList = list()
        updFieldInfoList_two = list()
        requireFalseFields = set()
        for fieldInfo in allFieldInfos:
            if fieldInfo.id in selFieldDict:  # 勾选的字段（停用1）
                if fieldInfo.status != 1:
                    if fieldInfo.require:
                        updFieldInfoList.append(fieldInfo.id)
                    else:
                        requireFalseFields.add(fieldInfo.id)
            else:  # 未勾选的字段（启用0）
                if fieldInfo.status == 1:
                    if fieldInfo.require:
                        updFieldInfoList_two.append(fieldInfo.id)
                    else:
                        requireFalseFields.add(fieldInfo.id)
        if requireFalseFields:
            logger.info(f"_allFieldHandleWithIds requireFalseFields: {requireFalseFields}, can not update")
        return updFieldInfoList, 1, updFieldInfoList_two, 0

    @classmethod
    async def _specialInterfaceHandle(cls, db: AsyncSession,
                                      model: TycInterfaceFieldReqModel,
                                      userName: str,
                                      oid: int):
        logger.info(f"_specialInterfaceHandle start model:{model}, userName:{userName}, oid:{oid}")
        selType = str(model.selType)
        if oid == 1117:
            if not selType or selType == "0":
                selType = "2"  # 默认：2-香港公司
        elif oid == 426:
            if not selType or selType == "0":
                selType = "1"  # 默认：1-严重违法_企业

        # 所有字段都是启用
        tycAllFieldInfos = await ThirdTycReturnFieldInfoDao.query_tyc_special_field_list(db, oid, selType)
        if not model.ids or len(model.ids) == 0:
            upd_tyc_field_id_list, upd_status = await cls._allFieldHandle(tycAllFieldInfos)
            upd_tyc_field_id_list_two = list()
        else:
            upd_tyc_field_id_list, upd_status, upd_tyc_field_id_list_two, upd_status_two = await cls._tycAllFieldHandleWithIds(
                db, model.ids, tycAllFieldInfos)
        try:
            total = len(upd_tyc_field_id_list) + len(upd_tyc_field_id_list_two)
            if total == 0:
                logger.info("_specialInterfaceHandle end no update data")
                return

            if len(upd_tyc_field_id_list) > 0:
                await ThirdTycReturnFieldInfoDao.batch_upd_tyc_field_status(db, upd_tyc_field_id_list, userName,
                                                                            upd_status)
            if len(upd_tyc_field_id_list_two) > 0:
                await ThirdTycReturnFieldInfoDao.batch_upd_tyc_field_status(db, upd_tyc_field_id_list_two, userName,
                                                                            upd_status_two)

            await db.commit()
            logger.info(f"_specialInterfaceHandle end model:{model}, userName:{userName}, oid:{oid}")
        except Exception as e:
            await db.rollback()
            logger.info(f"_specialInterfaceHandle end exception:{e}")
            raise e

    @classmethod
    async def tycInterfaceReq(cls, db: AsyncSession,
                              model: TycInterfaceReqModel,
                              userInfo: UserInfoModel):
        logger.info(f"tycInterfaceReq start model:{model}, userName:{userInfo.user_name}")

        tycInterfaceInfo = await ThirdTycInterfaceBaseInfoDao.query_tyc_interface_info(db, model.showId)
        if not tycInterfaceInfo:
            logger.error(f"tycInterfaceReq showId:{model.showId}, interface is not exists")
            raise ValueError("该接口不存在")

        reqUrl = f"{DataInterfaceConstant.TYC_REQUEST_URL}{tycInterfaceInfo.furl}?{model.params}"

        # 天眼查token3
        tokenThreeList = await DictDataDao.query_dict_data_list(db, "tyc_token_three_interface")
        result = []
        token = TianYanChaConfig.TIANYAN_TOKEN
        useToken = "token2"
        if tokenThreeList is None:
            logger.info("tycInterfaceReq end no config tyc_token_three_interface info")
        else:
            result = {
                int(dictData.dict_value)
                for dictData in tokenThreeList
            }
            if tycInterfaceInfo.oid in result:
                token = TianYanChaConfig.TIANYAN_JUHE_TOKEN
                useToken = "token3"
        companyCode = "管理后台接口调用"
        logger.info(f"tycInterfaceReq 三方接口请求地址：【{reqUrl}】, companyCode：{companyCode}, \
                    user_id:{userInfo.user_id}, useToken:{useToken}")
        try:
            data = fetch_data(reqUrl, token, companyCode, str(userInfo.user_id))
        except Exception as e:
            raise ValueError(e)

        resData = data.get('result', {}) or {}
        logger.info(f"tycInterfaceReq end model:{model}, userName:{userInfo.user_name}")
        return resData

    @classmethod
    # @async_lru.alru_cache(maxsize=1000, typed=True)
    async def tycInterfaceReq_tool(cls, db: AsyncSession,
                                   model: TycInterfaceToolReqModel,
                                   user_id: str) -> list:
        logger.info(f"[tycInterfaceReq_tool] start model:{model}, userID:{user_id}")

        if not model.company_name and not model.company_code:
            raise ValueError("请提供公司名称或公司代码")
        if model.category not in ReportToolQueryService.TYC_INTERFACE_CONFIG.keys():
            raise ValueError("查询类别不存在！请选择【企业基本信息\企业股权结构图\经营风险数据\司法风险\企业资产信息\企业标信息\新闻舆情】")

        param_builder, year_count, keylist = ReportToolQueryService.TYC_INTERFACE_CONFIG[model.category]
        # 获取接口信息
        tyc_info_list = await ThirdTycInterfaceBaseInfoDao.query_tyc_interface_list_oids(db, keylist)
        tyc_info_dict = {item.oid: item.furl for item in tyc_info_list}
        if not tyc_info_dict:
            logger.error(f"[tycInterfaceReq_tool] category:{model.category}, interface is not exists")
            raise ValueError("该接口不存在")

        logger.debug("开始访问接口")
        resData_result = []
        for oid in keylist:
            logger.debug(f"[tycInterfaceReq_tool] start model:{model}, userID:{user_id}, oid:{oid}")
            furl = tyc_info_dict.get(oid)
            # 拼接请求地址
            reqUrl = f"{DataInterfaceConstant.TYC_REQUEST_URL}{furl}?{param_builder(model)}"
            # 天眼查token3
            tokenThreeList = await DictDataDao.query_dict_data_list(db, "tyc_token_three_interface")

            token = TianYanChaConfig.TIANYAN_TOKEN
            useToken = "token2"
            if tokenThreeList is None:
                logger.info("[tycInterfaceReq_tool] end no config tyc_token_three_interface info")
            else:
                result = {
                    int(dictData.dict_value)
                    for dictData in tokenThreeList
                }
                if oid in result:
                    token = TianYanChaConfig.TIANYAN_JUHE_TOKEN
                    useToken = "token3"

            companyquery = model.company_code if model.company_code else model.company_name
            logger.info(
                f"[tycInterfaceReq_tool] 三方接口请求地址：【{reqUrl}】, companyquery：{companyquery},userID:{user_id}, useToken:{useToken}")
            try:
                # 请求数据（原始数据）
                data = fetch_data(reqUrl, token, companyquery, user_id)
            except Exception as e:
                raise ValueError(e)

            if not data.get('result', {}):
                continue

            resData_result.append(data.get('result', {}))
            logger.info(f"[tycInterfaceReq_tool] end model:{model}, userID:{user_id}")
        logger.debug("开始访问接口结束")
        return resData_result

    @classmethod
    async def queryWfqInterfaceList(cls, db: AsyncSession,
                                    model: WfqInterfaceListReqModel) -> PageRespModel[WfqInterfaceListResModel]:
        logger.info(f"queryWfqInterfaceList start model:{model}")
        # 微风企特殊接口
        specialList = await DictDataDao.query_dict_data_list(db, "wfq_special_interface")
        if specialList is None:
            logger.info("queryWfqInterfaceList end no error code info")
            specialResult = []
        else:
            specialResult = [
                dict_data.dict_value
                for dict_data in specialList
            ]

        list = await ThirdWfqInterfaceBaseInfoDao.query_wfq_interface_list(db, model, specialResult)
        logger.info(f"queryWfqInterfaceList end model:{model}")
        return list

    @classmethod
    async def queryWfqInterfaceInfo(cls, db: AsyncSession,
                                    showId: str) -> WfqInterfaceInfoResModel:
        logger.info(f"queryWfqInterfaceInfo start showId:{showId}")
        if not showId:
            raise ValueError("请求参数为空")

        wfqInterfaceInfo = await ThirdWfqInterfaceBaseInfoDao.query_wfq_interface_info(db, showId)
        if not wfqInterfaceInfo:
            logger.error(f"queryWfqInterfaceInfo showId:{showId}, interface is not exists")
            raise ValueError("该接口不存在")

        logger.info(f"queryWfqInterfaceInfo wfqInterfaceInfo.api_code:{wfqInterfaceInfo.api_code}")
        wfqDetailInfo = await ThirdWfqInterfaceDetailInfoDao.query_wfq_interface_detail_info(db,
                                                                                             wfqInterfaceInfo.api_code)

        # 构建字段父子级嵌套结构
        wfqFieldList = await ThirdWfqReturnFieldInfoDao.query_wfq_field_list(db, wfqInterfaceInfo.api_code)
        returnParamJson = await cls._wfqReturnFieldChange(wfqFieldList)

        tycInterfaceDetailInfo = WfqInterfaceInfoResModel.model_construct(
            **sqlalchemy_model_to_dict(wfqInterfaceInfo, exclude_fields=["id", "api_code"]),
            **sqlalchemy_model_to_dict(wfqDetailInfo, exclude_fields=["return_param_json"]),
            return_param_json=returnParamJson if returnParamJson else {},
            resContentType="JSON"
        )

        logger.info(f"queryWfqInterfaceInfo end showId:{showId}")
        return tycInterfaceDetailInfo

    @classmethod
    async def updWfqStatus(cls, db: AsyncSession,
                           model: WfqInterfaceInfoReqModel,
                           userName: str):
        logger.info(f"updWfqStatus start model:{model}, userName:{userName}")

        wfqInterfaceInfo = await ThirdWfqInterfaceBaseInfoDao.query_wfq_interface_info(db, model.show_id)
        if not wfqInterfaceInfo:
            logger.error(f"updWfqStatus showId:{model.show_id}, interface is not exists")
            raise ValueError("该接口不存在")

        wfqBaseInfo = {
            "id": wfqInterfaceInfo.id,
            "status": 0 if model.status else 1
        }

        try:
            await ThirdWfqInterfaceBaseInfoDao.edit_wfq(db, wfqBaseInfo, userName)
            await db.commit()
            logger.info(f"updWfqStatus end model:{model}, userName:{userName}")
        except Exception as e:
            await db.rollback()
            logger.info(f"updWfqStatus end exception:{e}")
            raise e

    @classmethod
    async def queryWfqReturnFieldList(cls, db: AsyncSession, showId: str, specialSign: str) -> List[
        WfqReturnFieldResModel]:
        logger.info(f"queryWfqReturnFieldList start showId:{showId}, specialSign:{specialSign}")
        wfqInterfaceInfo = await ThirdWfqInterfaceBaseInfoDao.query_wfq_interface_info(db, showId)
        if not wfqInterfaceInfo:
            logger.error(f"updWfqStatus showId:{showId}, interface is not exists")
            raise ValueError("该接口不存在")
        logger.info(f"queryWfqReturnFieldList wfqInterfaceInfo.api_code:{wfqInterfaceInfo.api_code}")
        if not specialSign or specialSign not in ["true", "false"]:
            raise ValueError("请求参数不正确")
        if specialSign == "true":
            wfqFieldList = list()
            wfqRootFieldList = await ThirdWfqReturnFieldInfoDao.query_wfq_root_field_list(db, wfqInterfaceInfo.api_code)
            if wfqRootFieldList:
                wfqFieldList.extend(wfqRootFieldList)
                ids = [item.id for item in wfqRootFieldList]
                wfqSubFieldList = await ThirdWfqReturnFieldInfoDao.query_wfq_field_list_byIds(db,
                                                                                              wfqInterfaceInfo.api_code,
                                                                                              ids)
                if wfqSubFieldList:
                    wfqFieldList.extend(wfqSubFieldList)
        else:
            wfqFieldList = await ThirdWfqReturnFieldInfoDao.query_wfq_field_list(db, wfqInterfaceInfo.api_code)

        # 构建字段父子级嵌套结构
        result = await cls._wfqReturnFieldChange(wfqFieldList)
        logger.info(f"queryWfqReturnFieldList end showId:{showId}, specialSign:{specialSign}")
        return result

    @classmethod
    async def _wfqReturnFieldChange(cls, wfqFieldList: List[ThirdWfqReturnFieldInfo]) -> List[WfqReturnFieldResModel]:
        # 步骤1：按 parent_id 分组，key=parent_id，value=子字段列表（模型实例）
        def _groupByParentId(fieldList: List[ThirdWfqReturnFieldInfo]) -> Dict[
            Optional[str], List[ThirdWfqReturnFieldInfo]]:
            """
            按 parent_id 分组 ThirdWfqReturnFieldInfo 列表
            :param field_list: 要分组的模型实例列表
            :return: 分组后的字典，key=parent_id（可能为 None），value=对应分组的实例列表
            """
            groupedDict = {}

            for field in fieldList:
                # 获取当前实例的 parent_id（可能为 None，需特殊处理）
                parentId = field.parent_id
                groupedDict.setdefault(parentId, []).append(field)
            return groupedDict

        groupedDict = _groupByParentId(wfqFieldList)

        # 步骤2：递归给每个字段添加 children，并转为字典（避免直接修改模型实例）
        def _addChildren(field: ThirdWfqReturnFieldInfo) -> Dict[str, Any]:
            # 模型实例转字典（只保留需要的字段，可按需调整）
            fieldDict = {
                "id": field.id,
                "ename": field.ename,
                "name": field.name,
                "remark": field.remark,
                "description": field.description,
                "type": field.type,
                "length": field.length,
                "require": True if field.require else False,
                "status": True if field.status == 1 else False
            }
            # 获取当前字段的子字段列表（parent_id = 当前字段的 id）
            children = groupedDict.get(field.id, [])
            if children:
                # 递归处理子字段，添加到 children 键中
                fieldDict["children"] = [_addChildren(child) for child in children]
            return fieldDict

        # 步骤3：筛选顶级字段（parent_id=None），构建最终嵌套结构
        topFields = groupedDict.get(None, [])  # parent_id 为 None 的是顶级字段
        nestedResult = [_addChildren(field) for field in topFields]
        return nestedResult

    @classmethod
    async def updWfqFieldStatus(cls, db: AsyncSession,
                                model: WfqInterfaceFieldReqModel,
                                userName: str):
        logger.info(f"updWfqFieldStatus start model:{model}, userName:{userName}")
        wfqInterfaceInfo = await ThirdWfqInterfaceBaseInfoDao.query_wfq_interface_info(db, model.show_id)
        if not wfqInterfaceInfo:
            logger.error(f"updWfqFieldStatus showId:{model.show_id}, interface is not exists")
            raise ValueError("该接口不存在")
        logger.info(f"updWfqFieldStatus wfqInterfaceInfo.api_code:{wfqInterfaceInfo.api_code}")

        # 微风企特殊接口
        specialList = await DictDataDao.query_dict_data_list(db, "wfq_special_interface")
        if specialList is None:
            logger.info("updWfqFieldStatus end no error code info")
            specialResult = []
        else:
            specialResult = [
                dict_data.dict_value
                for dict_data in specialList
            ]

        if model.specialSign and wfqInterfaceInfo.api_code in specialResult:
            # 特殊接口处理
            await cls._wfqSpecialInterfaceHandle(db, model, userName, wfqInterfaceInfo.api_code)
            return

        wfqAllFieldInfos = await ThirdWfqReturnFieldInfoDao.query_wfq_field_list(db, wfqInterfaceInfo.api_code)
        if not model.ids or len(model.ids) == 0:
            # 所有字段都是启用
            upd_wfq_field_id_list, upd_status = await cls._allFieldHandle(wfqAllFieldInfos)
        else:
            wfqFieldInfos = await ThirdWfqReturnFieldInfoDao.query_wfq_field_Info(db, model.ids)
            if not wfqFieldInfos:
                logger.error(f"updWfqFieldStatus ids:{model.ids}, field is not exists")
                raise ValueError("该字段属性不存在")
            fieldDict = {
                item.id
                for item in wfqFieldInfos
            }
            upd_wfq_field_id_list, upd_status, upd_wfq_field_id_list_two, upd_status_two = await cls._allFieldHandleWithIds(
                wfqAllFieldInfos, fieldDict)
        await cls._wfq_upd_field_status_handle(db, userName, upd_wfq_field_id_list, upd_status)
        if len(upd_wfq_field_id_list_two) > 0:
            await cls._wfq_upd_field_status_handle(db, userName, upd_wfq_field_id_list_two, upd_status_two)
        logger.info(f"updWfqFieldStatus end model:{model}, userName:{userName}")

    @classmethod
    async def _wfq_upd_field_status_handle(cls, db: AsyncSession,
                                           user_name: str,
                                           upd_wfq_field_ids: List[str],
                                           upd_status: int):
        try:
            total = len(upd_wfq_field_ids)
            if total == 0:
                logger.info("_wfq_upd_field_status_handle end no update data")
                return

            await ThirdWfqReturnFieldInfoDao.batch_upd_wfq_field_status(db, upd_wfq_field_ids, user_name, upd_status)
            await db.commit()
            logger.info(f"_wfq_upd_field_status_handle end , user_name:{user_name}")
        except Exception as e:
            await db.rollback()
            logger.info(f"_wfq_upd_field_status_handle end exception:{e}")
            raise e

    @classmethod
    async def _wfqSpecialInterfaceHandle(cls, db: AsyncSession,
                                         model: WfqInterfaceFieldReqModel,
                                         user_name: str,
                                         api_code: str):
        logger.info(f"_wfqSpecialInterfaceHandle start model: {model}, user_name: {user_name}, api_code: {api_code}")

        # 1. 预加载该接口所有字段（仅查询1次，避免重复IO）
        wfq_qll_field_infos = await ThirdWfqReturnFieldInfoDao.query_wfq_field_list(db, api_code)
        if not wfq_qll_field_infos:
            logger.error(f"_wfqSpecialInterfaceHandle 未查询到接口对应的任何字段, api_code: {api_code}")
            raise ValueError("未查询到接口对应的任何字段")

        # 全量模式：返回所有字段ID
        if not model.ids or len(model.ids) == 0:
            # 所有字段都是启用
            upd_wfq_field_info_list, upd_status, upd_wfq_field_info_list_two, upd_status_two = await cls._build_update_field_list(
                wfq_qll_field_infos, None, True)
        else:
            # 2. 处理目标字段ID集合（含指定ID及其所有子级）
            target_field_ids = await cls._get_target_field_ids(wfq_qll_field_infos, model.ids)
            if not target_field_ids:
                logger.error(
                    f"_wfqSpecialInterfaceHandle 未找到有效字段（含子级）, input_ids: {model.ids}, api_code: {api_code}")
                raise ValueError("指定的字段或其子级不存在")

            # 3. 构建更新数据 + 执行更新（提取独立方法，降低耦合）
            upd_wfq_field_info_list, upd_status, upd_wfq_field_info_list_two, upd_status_two = await cls._build_update_field_list(
                wfq_qll_field_infos, target_field_ids, False)
        await cls._wfq_upd_field_status_handle(db, user_name, upd_wfq_field_info_list, upd_status)
        if len(upd_wfq_field_info_list_two) > 0:
            await cls._wfq_upd_field_status_handle(db, user_name, upd_wfq_field_info_list_two, upd_status_two)

        logger.info(f"_wfqSpecialInterfaceHandle end model: {model}, user_name: {user_name}, api_code: {api_code}")

    @classmethod
    async def _get_target_field_ids(cls,
                                    all_fields: List[ThirdWfqReturnFieldInfo],
                                    input_ids: Optional[List[int]]) -> Set[int]:
        """
        计算目标字段ID集合：含输入ID及其所有子级ID（递归/迭代获取）

        :param all_fields: 该接口所有字段列表
        :param input_ids: 输入的字段ID列表（可为空）
        :return: 目标字段ID集合（去重）
        """

        # 过滤输入中的无效ID（避免无效循环）
        all_field_ids = {field.id for field in all_fields}
        valid_input_ids = set(input_ids) & all_field_ids

        # 构建父-子映射（优化查询效率：O(n) 预处理，避免多次遍历）
        parent_child_map = {}
        for field in all_fields:
            if field.parent_id not in parent_child_map:
                parent_child_map[field.parent_id] = []
            parent_child_map[field.parent_id].append(field.id)

        # 迭代获取所有子级ID（用deque优化队列操作，比list.pop(0)快10倍+）
        target_ids = set()
        queue = deque(valid_input_ids)
        while queue:
            current_id = queue.popleft()
            target_ids.add(current_id)
            # 将当前ID的子级加入队列（无则跳过）
            queue.extend(parent_child_map.get(current_id, []))

        return target_ids

    @classmethod
    async def _build_update_field_list(cls, all_fields: List[T], valid_field_ids: List[str], is_all: bool):
        """
        按 all_fields 和 valid_field_ids 获得所有更新字段列表
        :param all_fields: 所有字段列表
        :param valid_field_ids: 所有选中字段id列表
        :param is_all: 是否所有字段都没有选中（true：是；false：否）
        :return: 更新列表
        """

        upd_field_id_list = list()
        upd_field_id_list_two = list()
        require_false_fields = set()

        if is_all:
            upd_status = 0
            for field_info in all_fields:
                if field_info.status == 1:
                    if field_info.require:
                        upd_field_id_list.append(field_info.id)
                    else:
                        require_false_fields.add(field_info.id)
        else:
            for field_info in all_fields:
                if field_info in valid_field_ids:
                    upd_status = 1
                    if field_info.status != 1:
                        if field_info.require:
                            upd_field_id_list.append(field_info.id)
                        else:
                            require_false_fields.add(field_info.id)
                else:
                    if field_info.status == 1:
                        if field_info.require:
                            upd_field_id_list_two.append(field_info.id)
                        else:
                            require_false_fields.add(field_info.id)
        if require_false_fields:
            logger.info(f"_build_update_field_list require_false_fields: {require_false_fields}, can not update")
        return upd_field_id_list, upd_status, upd_field_id_list_two, 0

    @classmethod
    async def wfqInterfaceReq(cls, db: AsyncSession,
                              model: WfqInterfaceReqModel,
                              userInfo: UserInfoModel):
        logger.info(f"wfqInterfaceReq start model:{model}, userName:{userInfo.user_name}")

        wfqInterfaceInfo = await ThirdWfqInterfaceBaseInfoDao.query_wfq_interface_info(db, model.showId)
        if not wfqInterfaceInfo:
            logger.error(f"wfqInterfaceReq showId:{model.showId}, interface is not exists")
            raise ValueError("该接口不存在")

        companyCode = "管理后台接口调用"
        if wfqInterfaceInfo.req_method == "GET":
            params = await cls.replaceQueryParams(
                model.params,
                interfaceCode=WeiFengQiConfig.WEIFENGQI_REPORT_INTERFACE_CODE,
                secretKey=WeiFengQiConfig.WEIFENGQI_REPORT_SECRET_KEY
            )
            reqUrl = f"{wfqInterfaceInfo.url}?{params}"
            logger.info(f"wfqInterfaceReq GET 三方接口请求地址：【{reqUrl}】, companyCode：{companyCode}, \
                        user_id:{userInfo.user_id}, wfqInterfaceInfo.api_code:{wfqInterfaceInfo.api_code}")
            try:
                data = wfq_fetch_data(reqUrl, companyCode, str(userInfo.user_id))
            except Exception as e:
                raise ValueError(e)
        else:
            params = json.loads(model.params)
            print("type", type(params))
            params["interfaceCode"] = WeiFengQiConfig.WEIFENGQI_REPORT_INTERFACE_CODE
            params["secretKey"] = WeiFengQiConfig.WEIFENGQI_REPORT_SECRET_KEY
            ids = ""
            reqUrl = wfqInterfaceInfo.url
            logger.info(
                f"wfqInterfaceReq POST 三方接口请求地址：【{reqUrl}】, params:{model.params}, companyCode：{companyCode}, \
                        user_id:{userInfo.user_id}, wfqInterfaceInfo.api_code:{wfqInterfaceInfo.api_code}")

            try:
                data = wfq_fetch_post(reqUrl, params, ids, companyCode, str(userInfo.user_id))
            except Exception as e:
                raise ValueError(e)
        # 检查第三方接口返回的业务状态码
        code = data.get('code')
        if code != 200:
            resData = data
        else:
            resData = data.get('data', {}) or {}
        logger.info(f"wfqInterfaceReq end model:{model}, userName:{userInfo.user_name}")
        return resData

    @classmethod
    async def replaceQueryParams(cls, rawStr: str, **newParams) -> str:
        """
        替换查询字符串中的指定键值对
        :param rawStr: 原始查询字符串（如 "a=1&b=2"）
        :param newParams: 要替换的键值对（如 interfaceCode="new", secretKey="new"）
        :return: 替换后的字符串
        """
        # 解析为字典（单个值）
        parsedDict = {k: v[0] for k, v in parse_qs(rawStr).items()}

        # 更新传入的新值
        parsedDict.update(newParams)
        # 拼接返回（保留原始格式，不编码中文）
        return "&".join([f"{k}={v}" for k, v in parsedDict.items()])


class ReportToolQueryService:
    @staticmethod
    def _build_keyword_query(model, default_page_size=20, default_page_num=1):
        """
        构建基于关键字的查询字符串（内部函数）

        Args:
            model: 包含公司名称的模型对象
            default_page_size: 默认每页大小
            default_page_num: 默认页码

        Returns:
            格式化的查询字符串，如 "keyword=示例公司&pageSize=20&pageNum=1"
        """
        if  model.company_code:
            return f"pageSize={default_page_size}&pageNum={default_page_num}&keyword={model.company_code}"
        return f"pageSize={default_page_size}&pageNum={default_page_num}&keyword={model.company_name}"

    # 提取接口元信息映射
    # 格式：{接口常量: (参数构造函数, 解析函数, 年份请求数)}
    TYC_INTERFACE_CONFIG: Dict[str, tuple] = {
        # keyword	true	String	搜索关键字（公司名称、公司id、注册号或社会统一信用代码）
        DataToolInterfaceConstant.TYC_COMPANY_BASE_INFO: (
            lambda model: ReportToolQueryService._build_keyword_query(model),
            0,  # 不需要多年份请求
            [1116]
        ),
        # keyword	true	String	搜索关键字（公司名称、公司id、注册号或社会统一信用代码）
        DataToolInterfaceConstant.TYC_COMPANY_EQUITYRATIO: (
            lambda model: ReportToolQueryService._build_keyword_query(model),
            0,
            [453]
        ),
        # keyword	true	String	搜索关键字（公司名称、公司id、注册号或社会统一信用代码）
        DataToolInterfaceConstant.TYC_COMPANY_ABNORMAL: (
            lambda model: ReportToolQueryService._build_keyword_query(model),
            0,
            [848, 846, 1124]
        ),
        # keyword	true	String	搜索关键字（公司名称、公司id、注册号或社会统一信用代码）
        DataToolInterfaceConstant.TYC_COMPANY_JUDICIAL: (
            lambda model: ReportToolQueryService._build_keyword_query(model),
            0,
            [1002, 1114, 839]
        ),
        # keyword	true	String	搜索关键字（公司名称、公司id、注册号或社会统一信用代码）
        DataToolInterfaceConstant.TYC_COMPANY_STOCK: (
            lambda model: ReportToolQueryService._build_keyword_query(model),
            0,
            [972, 971]
        ),
        # keyword	true	String	搜索关键字（公司名称、公司id、注册号或社会统一信用代码）
        DataToolInterfaceConstant.TYC_COMPANY_BIDS: (
            lambda model: ReportToolQueryService._build_keyword_query(model),
            0,
            [887]
        ),
        # 公司id（name和id其一为必填即可）
        DataToolInterfaceConstant.TYC_COMPANY_NEWS: (
            lambda model: ReportToolQueryService._build_keyword_query(model),
            0,
            [943]
        ),
    }
