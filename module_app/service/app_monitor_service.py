from typing import List, Optional, Dict, Any, Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from exceptions.exception import ServiceException
from module_app.dao.app_monitor_dao import AppMonitorDao
from module_app.entity.do.app_monitor import AppMonitor
from utils.log_util import logger


class AppMonitorService:

    @classmethod
    async def create(
            cls,
            db: AsyncSession,
            user_id: str,
            session_id: str,
            **kwargs
    ) -> Optional[AppMonitor]:
        """
        创建监控记录
        
        Args:
            db: 数据库会话
            user_id: 用户ID
            session_id: 会话ID
            **kwargs: 其他字段
            
        Returns:
            创建成功的监控记录
        """
        try:
            app_monitor = await AppMonitorDao.create(
                db,
                user_id=user_id,
                session_id=session_id,
                **kwargs
            )
            if app_monitor:
                await db.commit()
                return await AppMonitorDao.get_by_id(db, app_monitor.id)
            else:
                await db.rollback()
                return None
        except Exception as e:
            logger.exception(f"创建监控记录失败: user_id={user_id}, session_id={session_id}")
            await db.rollback()
            raise ServiceException(message=f"创建监控记录失败: {str(e)}")

    @classmethod
    async def create_app_monitor(
            cls,
            db: AsyncSession,
            app_monitor: AppMonitor,
            **kwargs
    ) -> Optional[AppMonitor]:
        """
        通用创建方法 - 插入新的监控记录
        
        Args:
            db: 数据库会话
            app_monitor: 监控记录对象
            **kwargs: 其他覆盖参数
            
        Returns:
            创建成功的监控记录
        """
        try:
            result = await AppMonitorDao.create_app_monitor(db, app_monitor, **kwargs)
            if result:
                # 保存ID用于后续查询
                record_id = result.id
                await db.commit()

                # 重新查询对象以获取最新状态
                return await AppMonitorDao.get_by_id(db, record_id)
            else:
                await db.rollback()
                return None
        except Exception as e:
            logger.exception(f"创建监控记录失败")
            await db.rollback()
            raise ServiceException(message=f"创建监控记录失败: {str(e)}")

    @classmethod
    async def bulk_create(
            cls,
            db: AsyncSession,
            app_monitors: List[AppMonitor]
    ) -> bool:
        """
        批量创建监控记录
        
        Args:
            db: 数据库会话
            app_monitors: 监控记录列表
            
        Returns:
            是否创建成功
        """
        try:
            result = await AppMonitorDao.bulk_create(db, app_monitors)
            if result:
                await db.commit()
                return True
            else:
                await db.rollback()
                return False
        except Exception as e:
            logger.exception(f"批量创建监控记录失败")
            await db.rollback()
            raise ServiceException(message=f"批量创建监控记录失败: {str(e)}")

    @classmethod
    async def get_by_id(cls, db: AsyncSession, id: str) -> Optional[AppMonitor]:
        """
        根据ID获取监控记录
        
        Args:
            db: 数据库会话
            id: 监控记录ID
            
        Returns:
            监控记录或None
        """
        return await AppMonitorDao.get_by_id(db, id)

    @classmethod
    async def get_by_user_id(cls, db: AsyncSession, user_id: str) -> Optional[AppMonitor]:
        """
        根据用户ID获取所有监控记录
        
        Args:
            db: 数据库会话
            user_id: 用户ID
            
        Returns:
            监控记录列表
        """
        return await AppMonitorDao.get_by_user_id(db, user_id)

    @classmethod
    async def get_by_session_id(cls, db: AsyncSession, session_id: str) -> List[AppMonitor]:
        """
        根据会话ID获取所有监控记录
        
        Args:
            db: 数据库会话
            session_id: 会话ID
            
        Returns:
            监控记录列表
        """
        return list(await AppMonitorDao.get_by_session_id(db, session_id))

    @classmethod
    async def get_by_message_id(cls, db: AsyncSession, message_id: str) -> Optional[AppMonitor]:
        """
        根据消息ID获取监控记录
        
        Args:
            db: 数据库会话
            message_id: 消息ID
            
        Returns:
            监控记录或None
        """
        return await AppMonitorDao.get_by_message_id(db, message_id)

    @classmethod
    async def get_by_report_id(cls, db: AsyncSession, report_id: str) -> Optional[AppMonitor]:
        """
        根据报告ID获取监控记录
        
        Args:
            db: 数据库会话
            report_id: 报告ID
            
        Returns:
            监控记录或None
        """
        return await AppMonitorDao.get_by_report_id(db, report_id)

    @classmethod
    async def get_by_status(cls, db: AsyncSession, status: int) -> List[AppMonitor]:
        """
        根据状态获取监控记录列表
        
        Args:
            db: 数据库会话
            status: 状态值
            
        Returns:
            监控记录列表
        """
        return list(await AppMonitorDao.get_by_status(db, status))

    @classmethod
    async def get_by_progress_status(cls, db: AsyncSession, min_status: int = 0, max_status: int = 100) -> Sequence[
        AppMonitor]:
        """
        根据进度状态范围获取监控记录列表
        
        Args:
            db: 数据库会话
            min_status: 最小进度
            max_status: 最大进度
            
        Returns:
            监控记录列表
        """
        return await AppMonitorDao.get_by_progress_status(db, min_status, max_status)

    @classmethod
    async def update(
            cls,
            db: AsyncSession,
            app_monitor: AppMonitor,
            update_fields: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        更新监控记录
        
        Args:
            db: 数据库会话
            app_monitor: 监控记录对象
            update_fields: 要更新的字段
            
        Returns:
            是否更新成功
        """
        try:
            result = await AppMonitorDao.update(db, app_monitor, update_fields)
            if result:
                await db.commit()
                return True
            else:
                await db.rollback()
                return False
        except Exception as e:
            logger.exception(f"更新监控记录失败: id={app_monitor.id}")
            await db.rollback()
            raise ServiceException(message=f"更新监控记录失败: {str(e)}")

    @classmethod
    async def create_or_update(
            cls,
            db: AsyncSession,
            app_monitor: AppMonitor,
            update_fields: Optional[Dict[str, Any]] = None
    ) -> Optional[AppMonitor]:
        """
        创建或更新监控记录
        
        Args:
            db: 数据库会话
            app_monitor: 监控记录对象
            update_fields: 更新字段
            
        Returns:
            操作后的监控记录
        """
        try:
            result = await AppMonitorDao.create_or_update(db, app_monitor, update_fields)
            if result:
                # 保存ID用于后续查询
                record_id = result.id
                await db.commit()

                # 重新查询对象以获取最新状态
                return await AppMonitorDao.get_by_id(db, record_id)
            else:
                await db.rollback()
                return None
        except Exception as e:
            logger.exception(f"创建或更新监控记录失败")
            await db.rollback()
            raise ServiceException(message=f"创建或更新监控记录失败: {str(e)}")

    @classmethod
    async def partial_update(
            cls,
            db: AsyncSession,
            monitor_id: str,
            **kwargs
    ) -> bool:
        """
        部分更新监控记录
        
        Args:
            db: 数据库会话
            monitor_id: 监控记录ID
            **kwargs: 更新字段
            
        Returns:
            是否更新成功
        """
        try:
            result = await AppMonitorDao.partial_update(db, monitor_id, **kwargs)
            if result:
                await db.commit()
                return True
            else:
                await db.rollback()
                return False
        except Exception as e:
            logger.exception(f"部分更新监控记录失败: id={monitor_id}")
            await db.rollback()
            raise ServiceException(message=f"部分更新监控记录失败: {str(e)}")

    @classmethod
    async def partial_update_and_get(
            cls,
            db: AsyncSession,
            monitor_id: str,
            **kwargs
    ) -> Optional[AppMonitor]:
        """
        部分更新监控记录并返回更新后的对象
        
        Args:
            db: 数据库会话
            monitor_id: 监控记录ID
            **kwargs: 更新字段
            
        Returns:
            更新后的监控记录，失败返回None
        """
        try:
            result = await AppMonitorDao.partial_update(db, monitor_id, **kwargs)
            if result:
                await db.commit()
                # 重新查询对象以获取最新状态
                return await AppMonitorDao.get_by_id(db, monitor_id)
            else:
                await db.rollback()
                return None
        except Exception as e:
            logger.exception(f"部分更新监控记录失败: id={monitor_id}")
            await db.rollback()
            raise ServiceException(message=f"部分更新监控记录失败: {str(e)}")

    @classmethod
    async def update_status(
            cls,
            db: AsyncSession,
            monitor_id: str,
            status: int,
            update_by: str = None
    ) -> bool:
        """
        更新报告状态
        
        Args:
            db: 数据库会话
            monitor_id: 监控记录ID
            status: 新状态
            update_by: 更新人
            
        Returns:
            是否更新成功
        """
        try:
            result = await AppMonitorDao.update_status(db, monitor_id, status, update_by)
            if result:
                await db.commit()
                return True
            else:
                await db.rollback()
                return False
        except Exception as e:
            logger.exception(f"更新监控记录状态失败: id={monitor_id}, status={status}")
            await db.rollback()
            raise ServiceException(message=f"更新监控记录状态失败: {str(e)}")

    @classmethod
    async def update_progress(
            cls,
            db: AsyncSession,
            monitor_id: str,
            progress_status: int,
            update_by: str = None
    ) -> bool:
        """
        更新生成进度
        
        Args:
            db: 数据库会话
            monitor_id: 监控记录ID
            progress_status: 进度值(0-100)
            update_by: 更新人
            
        Returns:
            是否更新成功
        """
        try:
            result = await AppMonitorDao.update_progress(db, monitor_id, progress_status, update_by)
            if result:
                await db.commit()
                return True
            else:
                await db.rollback()
                return False
        except Exception as e:
            logger.exception(f"更新监控记录进度失败: id={monitor_id}, progress={progress_status}")
            await db.rollback()
            raise ServiceException(message=f"更新监控记录进度失败: {str(e)}")

    @classmethod
    async def update_remark(
            cls,
            db: AsyncSession,
            monitor_id: str,
            remark: str,
            update_by: str = None
    ) -> bool:
        """
        更新备注信息
        
        Args:
            db: 数据库会话
            monitor_id: 监控记录ID
            remark: 备注内容
            update_by: 更新人
            
        Returns:
            是否更新成功
        """
        try:
            result = await AppMonitorDao.update_remark(db, monitor_id, remark, update_by)
            if result:
                await db.commit()
                return True
            else:
                await db.rollback()
                return False
        except Exception as e:
            logger.exception(f"更新监控记录备注失败: id={monitor_id}")
            await db.rollback()
            raise ServiceException(message=f"更新监控记录备注失败: {str(e)}")

    @classmethod
    async def update_remark_and_get(
            cls,
            db: AsyncSession,
            monitor_id: str,
            remark: str,
            update_by: str = None
    ) -> Optional[AppMonitor]:
        """
        更新备注信息并返回更新后的对象
        
        Args:
            db: 数据库会话
            monitor_id: 监控记录ID
            remark: 备注内容
            update_by: 更新人
            
        Returns:
            更新后的监控记录，失败返回None
        """
        try:
            result = await AppMonitorDao.update_remark(db, monitor_id, remark, update_by)
            if result:
                await db.commit()
                # 重新查询对象以获取最新状态
                return await AppMonitorDao.get_by_id(db, monitor_id)
            else:
                await db.rollback()
                return None
        except Exception as e:
            logger.exception(f"更新监控记录备注失败: id={monitor_id}")
            await db.rollback()
            raise ServiceException(message=f"更新监控记录备注失败: {str(e)}")

    @classmethod
    async def logical_delete(cls, db: AsyncSession, monitor_id: str, update_by: str = None) -> bool:
        """
        逻辑删除监控记录
        
        Args:
            db: 数据库会话
            monitor_id: 监控记录ID
            update_by: 更新人
            
        Returns:
            是否删除成功
        """
        try:
            result = await AppMonitorDao.logical_delete(db, monitor_id, update_by)
            if result:
                await db.commit()
                return True
            else:
                await db.rollback()
                return False
        except Exception as e:
            logger.exception(f"逻辑删除监控记录失败: id={monitor_id}")
            await db.rollback()
            raise ServiceException(message=f"逻辑删除监控记录失败: {str(e)}")

    @classmethod
    async def physical_delete(cls, db: AsyncSession, monitor_id: str) -> bool:
        """
        物理删除监控记录
        
        Args:
            db: 数据库会话
            monitor_id: 监控记录ID
            
        Returns:
            是否删除成功
        """
        try:
            result = await AppMonitorDao.physical_delete(db, monitor_id)
            if result:
                await db.commit()
                return True
            else:
                await db.rollback()
                return False
        except Exception as e:
            logger.exception(f"物理删除监控记录失败: id={monitor_id}")
            await db.rollback()
            raise ServiceException(message=f"物理删除监控记录失败: {str(e)}")

    @classmethod
    async def get_active_reports(
            cls,
            db: AsyncSession,
            report_type: int = None,
            user_id: str = None
    ) -> List[AppMonitor]:
        """
        获取活跃的报告记录（未删除且状态为生成中或未生成）
        
        Args:
            db: 数据库会话
            report_type: 报告类型（可选）
            user_id: 用户ID（可选）
            
        Returns:
            监控记录列表
        """
        return list(await AppMonitorDao.get_active_reports(db, report_type, user_id))

    @classmethod
    async def get_completed_reports(
            cls,
            db: AsyncSession,
            days: int = 30
    ) -> List[AppMonitor]:
        """
        获取最近N天内完成的报告记录
        
        Args:
            db: 数据库会话
            days: 天数
            
        Returns:
            监控记录列表
        """
        return list(await AppMonitorDao.get_completed_reports(db, days))

    @classmethod
    async def batch_update_progress(
            cls,
            db: AsyncSession,
            session_id: str,
            progress_status: int
    ) -> bool:
        """
        批量更新同一会话的所有报告进度
        
        Args:
            db: 数据库会话
            session_id: 会话ID
            progress_status: 进度值(0-100)
            
        Returns:
            是否更新成功
        """
        try:
            result = await AppMonitorDao.batch_update_progress(db, session_id, progress_status)
            if result:
                await db.commit()
                return True
            else:
                await db.rollback()
                return False
        except Exception as e:
            logger.exception(f"批量更新会话进度失败: session_id={session_id}, progress={progress_status}")
            await db.rollback()
            raise ServiceException(message=f"批量更新会话进度失败: {str(e)}")

    @classmethod
    async def get_report_statistics(cls, db: AsyncSession, user_id: str = None) -> Dict[str, Any]:
        """
        获取报告统计信息
        
        Args:
            db: 数据库会话
            user_id: 用户ID（可选）
            
        Returns:
            统计信息字典
        """
        return await AppMonitorDao.get_report_statistics(db, user_id)

    @classmethod
    async def update_by_id(cls, db: AsyncSession, id: str, update_data: AppMonitor) -> Optional[AppMonitor]:
        """
        根据ID更新监控记录
        
        Args:
            db: 数据库会话
            id: 监控记录ID
            update_data: 更新数据
            
        Returns:
            更新后的监控记录
        """
        try:
            result = await AppMonitorDao.update_by_id(db, id, update_data)
            if result:
                await db.commit()
                # DAO方法已经执行了refresh，所以result已经是最新状态
                return result
            else:
                await db.rollback()
                return None
        except Exception as e:
            logger.exception(f"更新监控记录失败: id={id}")
            await db.rollback()
            raise ServiceException(message=f"更新监控记录失败: {str(e)}")
