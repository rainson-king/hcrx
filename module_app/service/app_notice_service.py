from datetime import datetime
import os
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.dao.dict_dao import DictDataDao
from module_app.dao.app_notice_dao import AppNoticeDao
from module_app.entity.vo.app_notice_vo import AppNoticeCheckResModel, AppNoticeEditReqModel, AppNoticeHistroyLogModel, AppNoticeInfoReqModel, AppNoticeInfoResModel, AppNoticeListReqModel, AppNoticeReqModel, AppNoticeResModel
from module_app.entity.vo.app_user_vo import AppUserModel
from module_app.service.app_common_service import AppRedisService
from module_app.service.app_user_service import AppUserService
from utils.log_util import logger

class AppNoticeService:

    APP_NOTICE_VERSION_REDIS_KEY = "app_notice:version:"

    @classmethod
    async def check_app_notice(cls, db: AsyncSession, model: AppNoticeReqModel):
        from server import redis_instance as redis
        logger.info(f"check_app_notice model: {model}")
        appId = await cls._getAppId(db, model.noticeMini)

        # 根据临时设备id查询数据
        key = f"{cls.APP_NOTICE_VERSION_REDIS_KEY}_{appId}_{model.userDeviceId}"
        logger.info(f"key:{key}")
        result = await redis.get(key)
        res = AppNoticeCheckResModel()
        res.isPopUp = not (result == "1")

        if res.isPopUp:
            # 获得最新的通知公告信息(企小叮)
            count = await AppNoticeDao.query_user_app_notice_exist(db, model.noticeMini)
            if count <= 0:
                logger.info(f"check_app_notice deviceId: {model.userDeviceId}, has not valid notice info")
                res.isPopUp = False

        return res

    @classmethod
    async def _getAppId(cls, db: AsyncSession, noticeMini: int):

        try:
            # 获得小程序列表
            dictDataList = await DictDataDao.query_dict_data_list(db, "mini_app_id")
            # 1企小叮小程序 2地推小程序 3营销小程序
            dictResult = [
                {"code": int(dictData.dict_value), "value": dictData.dict_label}
                for dictData in dictDataList
            ]
            appId = dictResult[noticeMini - 1]["value"]
            if not appId:
                logger.info("_getAppId 获取小程序ID为空")
                raise ValueError("获取小程序id为空")
        except Exception as e:
            logger.error(f"_getAppId get app id failure {e}")
            raise ValueError("获取小程序id失败")

        return appId

    @classmethod
    async def _getAppUserId(cls):
        try:
            user: AppUserModel = await AppUserService.get_current_app_user()
            return user.id
        except Exception as e:
            logger.error(f"_getAppUserId get user info failure {e}")
            return None
    
    @classmethod
    async def query_app_notice_info(cls, db: AsyncSession, model: AppNoticeReqModel):
        logger.info(f"query_app_notice_info start model: {model}")
        userDeviceId = model.userDeviceId
        from server import redis_instance as redis

        # 获得背景图URL
        dictDataList = await DictDataDao.query_dict_data_list(db, "app_notice_backgroud")
        # 1:版本更新;2:系统公告
        dictResult = [
            {"code": int(dictData.dict_value), "value": dictData.dict_label}
            for dictData in dictDataList
        ]

        # 获得最新的通知公告信息
        newNoticeInfo = await AppNoticeDao.query_app_notice_info(db, model.noticeMini)
        if not newNoticeInfo:
            logger.info(f"query_app_notice_info userDeviceId: {userDeviceId}, noticeMini:{model.noticeMini}, has not valid notice info")
            return None

        result = AppNoticeResModel.model_construct(
            **newNoticeInfo.__dict__
        )
        
        result.notice_url = dictResult[newNoticeInfo.notice_type - 1]["value"]
        appId = await cls._getAppId(db, model.noticeMini)
        key = f"{cls.APP_NOTICE_VERSION_REDIS_KEY}_{appId}_{userDeviceId}"
        await redis.set(key, 1)
        try:
            appNoticeLog = AppNoticeHistroyLogModel()
            appNoticeLog.user_id = userDeviceId
            appNoticeLog.notice_id = newNoticeInfo.id
            await AppNoticeDao.save_notice_histroy_log(db, appNoticeLog)
            await db.commit()
        except Exception as e:
            await db.rollback()
            raise e
        logger.info(f"query_app_notice_info end model: {model}")
        return result


    # 以下为管理后台相关接口逻辑

    @classmethod
    async def save_app_notice(cls, db: AsyncSession, 
                              model: AppNoticeEditReqModel,
                              userName: str):
        logger.info(f"save_app_notice start userName: {userName}, model:{model}")

        # 查询标题是否存在
        count = await AppNoticeDao.app_notice_info_exist_by_title(db, model.notice_title, model.id)
        if count > 0:
            raise ValueError("该标题已经存在，请修改")
        
        if model.notice_type == 1:
            if not model.notice_version:
                raise ValueError("版本更新时，版本号不能为空")
        if not model.notice_version:
            model.notice_version = ""
        try:
            if model.id:
                # 根据id查询通知公告信息
                notice = await AppNoticeDao.get_app_notice_info_by_id(db, model.id)
                if not notice:
                    logger.error(f"save_app_notice id:{model.id}, notice info is null")
                    raise ValueError("需要修改的通知公告不存在")
                app_notice = model.model_dump(exclude_unset=True)
                app_notice["status"] = int(model.status)
                app_notice["update_by"] = userName
                # 编辑通知公告信息
                await AppNoticeDao.edit_notice(db, app_notice)
            else:
                # 添加新的通知公告信息
                await AppNoticeDao.create_notice(db, model, userName)
            await db.commit()

            if model.id is None:
                appId = await cls._getAppId(db, model.notice_mini)
                key = f"{cls.APP_NOTICE_VERSION_REDIS_KEY}_{appId}_*"
                logger.info(f"batch_delete_redis keys:{key}")
                delCount = await AppRedisService.batch_delete_redis(key)
                logger.info(f"batch_delete_redis del count:{delCount}")
        except Exception as e:
            await db.rollback()
            raise e

        logger.info(f"save_app_notice end userName: {userName}")

    @classmethod
    async def query_app_notice_list(cls, db: AsyncSession, 
                                    model: AppNoticeListReqModel):
        logger.info(f"query_app_notice_list start model:{model}")
        appNoticeList = await AppNoticeDao.query_app_notice_list(db, model)
        logger.info(f"query_app_notice_list end model:{model}")
        return appNoticeList

    @classmethod
    async def get_app_notice_info(cls, db: AsyncSession, 
                                  model: AppNoticeInfoReqModel):
        logger.info(f"get_app_notice_info start model: {model}")

        # 获得最新的通知公告信息(企小叮)
        noticeInfo = await AppNoticeDao.get_app_notice_info_by_id(db, model.id)
        if not noticeInfo:
            logger.info(f"get_app_notice_info model: {model}, has not valid notice info")
            return None

        result = AppNoticeInfoResModel.model_construct(
            **noticeInfo.__dict__
        )
        
        if result.notice_type == 1:
            result.notice_type_value = "版本更新"
        else:
            result.notice_type_value = "系统公告"
        if result.notice_mini == 1:
            result.notice_mini_value = "企小叮小程序"
        elif result.notice_mini == 2:
            result.notice_mini_value = "地推小程序"
        else:
            result.notice_mini_value = "营销小程序"
        if result.status == 0:
            result.status = "0"
            result.status_value = "正常"
        else:
            result.status = "1"
            result.status_value = "停用"
        # 手动格式化 datetime 为字符串（如 "YYYY-MM-DD HH:MM:SS"）
        formatted_time = result.create_time.strftime("%Y-%m-%d %H:%M:%S")
        result.create_time = formatted_time

        logger.info(f"get_app_notice_info end model: {model}")
        return result

    @classmethod
    async def del_app_notice(cls, db: AsyncSession, 
                             model: AppNoticeInfoReqModel,
                             userName: str):
        logger.info(f"del_app_notice start userName: {userName}, model:{model}")
        appNotice = {
            "id": model.id,
            "deleted": 1,
            "update_by": userName,
            "update_time": datetime.now()
        }
        try:
            await AppNoticeDao.del_notice(db, appNotice)
            await db.commit()
        except Exception as e:
            await db.rollback()
            raise e
        logger.info(f"del_app_notice end userName: {userName}")
