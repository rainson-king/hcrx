from sqlalchemy import select, update, delete, and_, Row, RowMapping
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from datetime import datetime
from typing import List, Optional, Sequence, Dict, Any, Coroutine
import logging

from module_app.entity.do.app_monitor import AppMonitor
from utils.common_util import get_uuid
from utils.log_util import logger


class AppMonitorDao:
    """
    应用监控表数据访问对象
    用于管理app_monitor表的CRUD操作
    """

    @classmethod
    async def get_by_id(cls, db: AsyncSession, id: str) -> Optional[AppMonitor]:
        """
        根据主键ID查询监控记录
        """
        try:
            result = await db.execute(
                select(AppMonitor).where(AppMonitor.id == id, AppMonitor.deleted == 0)
            )
            return result.scalars().first()
        except Exception as e:
            logger.error(f"查询监控记录失败 ID: {id}, 错误: {str(e)}")
            return None

    @classmethod
    async def get_by_user_id(cls, db: AsyncSession, user_id: str) ->  Optional[AppMonitor]:
        """
        根据用户ID查询所有监控记录
        """
        try:
            result = await db.execute(
                select(AppMonitor)
                .where(AppMonitor.user_id == user_id, AppMonitor.deleted == 0)
                .order_by(AppMonitor.create_time.desc())
            )
            return result.scalars().first()
        except Exception as e:
            logger.error(f"查询用户监控记录失败 UserID: {user_id}, 错误: {str(e)}")
            return None

    @classmethod
    async def get_by_session_id(cls, db: AsyncSession, session_id: str) -> Sequence[AppMonitor]:
        """
        根据会话ID查询监控记录
        """
        try:
            result = await db.execute(
                select(AppMonitor)
                .where(AppMonitor.session_id == session_id, AppMonitor.deleted == 0)
                .order_by(AppMonitor.create_time.desc())
            )
            return result.scalars().all()
        except Exception as e:
            logger.error(f"查询会话监控记录失败 SessionID: {session_id}, 错误: {str(e)}")
            return []

    @classmethod
    async def get_by_message_id(cls, db: AsyncSession, message_id: str) -> Optional[AppMonitor]:
        """
        根据消息ID查询监控记录
        """
        try:
            result = await db.execute(
                select(AppMonitor).where(AppMonitor.message_id == message_id, AppMonitor.deleted == 0)
            )
            return result.scalars().first()
        except Exception as e:
            logger.error(f"查询消息监控记录失败 MessageID: {message_id}, 错误: {str(e)}")
            return None

    @classmethod
    async def get_by_report_id(cls, db: AsyncSession, report_id: str) -> Optional[AppMonitor]:
        """
        根据报告ID查询监控记录
        """
        try:
            result = await db.execute(
                select(AppMonitor).where(AppMonitor.report_id == report_id, AppMonitor.deleted == 0)
            )
            return result.scalars().first()
        except Exception as e:
            logger.error(f"查询报告监控记录失败 ReportID: {report_id}, 错误: {str(e)}")
            return None

    @classmethod
    async def get_by_status(cls, db: AsyncSession, status: int) -> Sequence[AppMonitor]:
        """
        根据状态查询监控记录
        """
        try:
            result = await db.execute(
                select(AppMonitor)
                .where(AppMonitor.status == status, AppMonitor.deleted == 0)
                .order_by(AppMonitor.create_time.desc())
            )
            return result.scalars().all()
        except Exception as e:
            logger.error(f"查询状态监控记录失败 Status: {status}, 错误: {str(e)}")
            return []

    @classmethod
    async def get_by_progress_status(cls, db: AsyncSession, min_status: int = 0, max_status: int = 100) -> Sequence[
        AppMonitor]:
        """
        根据进度状态范围查询监控记录
        """
        try:
            result = await db.execute(
                select(AppMonitor)
                .where(
                    AppMonitor.progress_status >= min_status,
                    AppMonitor.progress_status <= max_status,
                    AppMonitor.deleted == 0
                )
                .order_by(AppMonitor.progress_status.asc())
            )
            return result.scalars().all()
        except Exception as e:
            logger.error(f"查询进度监控记录失败 Range: {min_status}-{max_status}, 错误: {str(e)}")
            return []

    @classmethod
    async def create(
            cls,
            db: AsyncSession,
            user_id: str,
            session_id: str,
            **kwargs
    ) -> Optional[AppMonitor]:
        """
        创建新的监控记录
        """
        try:
            # 设置默认值
            if 'create_time' not in kwargs or kwargs['create_time'] is None:
                kwargs['create_time'] = datetime.now()
            if 'update_time' not in kwargs or kwargs['update_time'] is None:
                kwargs['update_time'] = datetime.now()
            if 'status' not in kwargs:
                kwargs['status'] = 0  # 默认未生成
            if 'progress_status' not in kwargs:
                kwargs['progress_status'] = 0  # 默认进度0%
            if 'deleted' not in kwargs:
                kwargs['deleted'] = 0  # 默认未删除

            # 验证必要字段
            assert 'session_id' in kwargs or session_id, "会话ID不能为空"

            app_monitor = AppMonitor(
                id=kwargs.pop('id', get_uuid()),  # 使用您的UUID生成函数
                user_id=user_id,
                session_id=session_id,
                **kwargs
            )

            db.add(app_monitor)
            await db.flush()
            logger.info(f"成功创建监控记录 ID: {app_monitor.id}")
            return app_monitor
        except Exception as e:
            logger.error(f"创建监控记录失败: {str(e)}")
            await db.rollback()
            return None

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
            db: 数据库异步会话
            app_monitor: 要创建的AppMonitor实例
            **kwargs: 可选的覆盖参数

        Returns:
            创建成功的AppMonitor实例，失败返回None
        """
        try:
            # 设置或覆盖字段值
            for key, value in kwargs.items():
                if hasattr(app_monitor, key):
                    setattr(app_monitor, key, value)

            # 确保必要字段有值
            if not app_monitor.id:
                app_monitor.id = get_uuid()  # 使用您的UUID生成函数

            # 时间字段自动设置（如果未设置）
            current_time = datetime.now()
            if not app_monitor.create_time:
                app_monitor.create_time = current_time
            if not app_monitor.update_time:
                app_monitor.update_time = current_time

            # 状态字段默认值
            if app_monitor.status is None:
                app_monitor.status = 0
            if app_monitor.progress_status is None:
                app_monitor.progress_status = 0
            if app_monitor.deleted is None:
                app_monitor.deleted = 0

            db.add(app_monitor)
            await db.flush()
            await db.refresh(app_monitor)  # 刷新获取数据库生成的值

            logger.info(f"成功创建监控记录 ID: {app_monitor.id}")
            return app_monitor
        except Exception as e:
            logger.error(f"创建监控记录失败: {str(e)}", exc_info=True)
            await db.rollback()
            return None

    @classmethod
    async def bulk_create(
            cls,
            db: AsyncSession,
            app_monitors: List[AppMonitor]
    ) -> bool:
        """
        批量创建监控记录

        Args:
            db: 数据库异步会话
            app_monitors: AppMonitor实例列表

        Returns:
            bool: 批量创建成功返回True，失败返回False
        """
        try:
            current_time = datetime.now()

            for monitor in app_monitors:
                # 设置默认值
                if not monitor.id:
                    monitor.id = get_uuid()
                if not monitor.create_time:
                    monitor.create_time = current_time
                if not monitor.update_time:
                    monitor.update_time = current_time
                if monitor.status is None:
                    monitor.status = 0
                if monitor.progress_status is None:
                    monitor.progress_status = 0
                if monitor.deleted is None:
                    monitor.deleted = 0

            db.add_all(app_monitors)
            await db.flush()

            logger.info(f"成功批量创建 {len(app_monitors)} 条监控记录")
            return True

        except Exception as e:
            logger.error(f"批量创建监控记录失败: {str(e)}", exc_info=True)
            await db.rollback()
            return False

    @classmethod
    async def update(
            cls,
            db: AsyncSession,
            app_monitor: AppMonitor,
            update_fields: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        通用更新方法 - 更新现有监控记录

        Args:
            db: 数据库异步会话
            app_monitor: 要更新的AppMonitor实例（必须包含有效ID）
            update_fields: 可选，指定要更新的字段字典

        Returns:
            bool: 更新成功返回True，失败返回False
        """
        try:
            if not app_monitor.id:
                logger.error("更新失败：监控记录ID不能为空")
                return False

            # 方法1：部分更新指定字段
            if update_fields:
                # 确保更新时间戳被更新
                update_fields['update_time'] = datetime.now()

                result = await db.execute(
                    update(AppMonitor)
                    .where(AppMonitor.id == app_monitor.id)
                    .values(**update_fields)
                )
                affected_rows = result.rowcount

            # 方法2：更新整个实体
            else:
                # 先查询现有记录
                existing = await cls.get_by_id(db, app_monitor.id)
                if not existing:
                    logger.error(f"更新失败：未找到ID为 {app_monitor.id} 的记录")
                    return False

                # 自动更新update_time
                app_monitor.update_time = datetime.now()

                # 复制所有可更新字段（排除主键和创建时间）
                for key, value in app_monitor.__dict__.items():
                    if not key.startswith('_') and key not in ['id', 'create_time'] and hasattr(existing, key):
                        setattr(existing, key, value)

                affected_rows = 1

            await db.flush()

            if affected_rows > 0:
                logger.info(f"成功更新监控记录 ID: {app_monitor.id}")
                return True
            else:
                logger.warning(f"未更新任何记录，可能ID不存在: {app_monitor.id}")
                return False

        except Exception as e:
            logger.error(f"更新监控记录失败 ID: {app_monitor.id}, 错误: {str(e)}", exc_info=True)
            await db.rollback()
            return False

    @classmethod
    async def create_or_update(
            cls,
            db: AsyncSession,
            app_monitor: AppMonitor,
            update_fields: Optional[Dict[str, Any]] = None
    ) -> Optional[AppMonitor]:
        """
        创建或更新监控记录（UPSERT操作）

        Args:
            db: 数据库异步会话
            app_monitor: 要创建或更新的AppMonitor实例
            update_fields: 更新时使用的字段字典

        Returns:
            操作后的AppMonitor实例，失败返回None
        """
        try:
            # 检查记录是否已存在
            if app_monitor.id:
                existing = await cls.get_by_id(db, app_monitor.id)
                if existing:
                    # 记录存在，执行更新
                    success = await cls.update(db, app_monitor, update_fields)
                    if success:
                        # 返回更新后的记录
                        return await cls.get_by_id(db, app_monitor.id)
                    else:
                        return None

            # 记录不存在或没有ID，执行创建
            # 使用create_app_monitor方法，因为它接受AppMonitor对象
            return await cls.create_app_monitor(db, app_monitor)
        except Exception as e:
            logger.error(f"创建或更新监控记录失败: {str(e)}", exc_info=True)
            await db.rollback()
            return None

    @classmethod
    async def partial_update(
            cls,
            db: AsyncSession,
            monitor_id: str,
            **kwargs
    ) -> bool:
        """
        部分更新监控记录的指定字段

        Args:
            db: 数据库异步会话
            monitor_id: 要更新的记录ID
            **kwargs: 要更新的字段键值对

        Returns:
            bool: 更新成功返回True，失败返回False
        """
        try:
            if not monitor_id:
                logger.error("部分更新失败：监控记录ID不能为空")
                return False

            # 添加更新时间戳（除非调用方明确指定不更新）
            if 'update_time' not in kwargs:
                kwargs['update_time'] = datetime.now()

            result = await db.execute(
                update(AppMonitor)
                .where(AppMonitor.id == monitor_id)
                .values(**kwargs)
            )

            affected_rows = result.rowcount
            await db.flush()

            if affected_rows > 0:
                logger.info(f"成功部分更新监控记录 ID: {monitor_id}, 更新字段: {list(kwargs.keys())}")
                return True
            else:
                logger.warning(f"部分更新未影响任何记录，可能ID不存在: {monitor_id}")
                return False

        except Exception as e:
            logger.error(f"部分更新监控记录失败 ID: {monitor_id}, 错误: {str(e)}")
            await db.rollback()
            return False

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
        """
        try:
            result = await db.execute(
                update(AppMonitor)
                .where(AppMonitor.id == monitor_id)
                .values(
                    status=status,
                    update_time=datetime.now(),
                    update_by=update_by
                )
            )
            await db.flush()
            
            # 检查是否影响了记录
            if result.rowcount > 0:
                logger.info(f"成功更新监控记录状态 ID: {monitor_id}, Status: {status}")
                return True
            else:
                logger.warning(f"未更新任何记录，可能ID不存在: {monitor_id}")
                return False
        except Exception as e:
            logger.error(f"更新监控记录状态失败 ID: {monitor_id}, 错误: {str(e)}", exc_info=True)
            await db.rollback()
            return False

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
        """
        try:
            # 确保进度在0-100范围内
            progress_status = max(0, min(100, progress_status))

            result = await db.execute(
                update(AppMonitor)
                .where(AppMonitor.id == monitor_id)
                .values(
                    progress_status=progress_status,
                    update_time=datetime.now(),
                    update_by=update_by
                )
            )
            await db.flush()
            
            # 检查是否影响了记录
            if result.rowcount > 0:
                logger.info(f"成功更新监控记录进度 ID: {monitor_id}, Progress: {progress_status}%")
                return True
            else:
                logger.warning(f"未更新任何记录，可能ID不存在: {monitor_id}")
                return False
        except Exception as e:
            logger.error(f"更新监控记录进度失败 ID: {monitor_id}, 错误: {str(e)}", exc_info=True)
            await db.rollback()
            return False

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
        """
        try:
            result = await db.execute(
                update(AppMonitor)
                .where(AppMonitor.id == monitor_id)
                .values(
                    remark=remark,
                    update_time=datetime.now(),
                    update_by=update_by
                )
            )
            await db.flush()
            
            # 检查是否影响了记录
            if result.rowcount > 0:
                logger.info(f"成功更新监控记录备注 ID: {monitor_id}")
                return True
            else:
                logger.warning(f"未更新任何记录，可能ID不存在: {monitor_id}")
                return False
        except Exception as e:
            logger.error(f"更新监控记录备注失败 ID: {monitor_id}, 错误: {str(e)}", exc_info=True)
            await db.rollback()
            return False

    @classmethod
    async def logical_delete(cls, db: AsyncSession, monitor_id: str, update_by: str = None) -> bool:
        """
        逻辑删除监控记录
        """
        try:
            result = await db.execute(
                update(AppMonitor)
                .where(AppMonitor.id == monitor_id)
                .values(
                    deleted=1,  # 标记为已删除
                    update_time=datetime.now(),
                    update_by=update_by
                )
            )
            await db.flush()
            
            # 检查是否影响了记录
            if result.rowcount > 0:
                logger.info(f"成功逻辑删除监控记录 ID: {monitor_id}")
                return True
            else:
                logger.warning(f"未删除任何记录，可能ID不存在: {monitor_id}")
                return False
        except Exception as e:
            logger.error(f"逻辑删除监控记录失败 ID: {monitor_id}, 错误: {str(e)}", exc_info=True)
            await db.rollback()
            return False

    @classmethod
    async def physical_delete(cls, db: AsyncSession, monitor_id: str) -> bool:
        """
        物理删除监控记录
        """
        try:
            result = await db.execute(
                delete(AppMonitor).where(AppMonitor.id == monitor_id)
            )
            await db.flush()
            
            # 检查是否影响了记录
            if result.rowcount > 0:
                logger.info(f"成功物理删除监控记录 ID: {monitor_id}")
                return True
            else:
                logger.warning(f"未删除任何记录，可能ID不存在: {monitor_id}")
                return False
        except Exception as e:
            logger.error(f"物理删除监控记录失败 ID: {monitor_id}, 错误: {str(e)}", exc_info=True)
            await db.rollback()
            return False

    @classmethod
    async def get_active_reports(
            cls,
            db: AsyncSession,
            report_type: int = None,
            user_id: str = None
    ) -> Sequence[AppMonitor]:
        """
        获取活跃的报告记录（未删除且状态为生成中或未生成）
        """
        try:
            query = select(AppMonitor).where(AppMonitor.deleted == 0)

            if report_type is not None:
                query = query.where(AppMonitor.type == report_type)

            if user_id is not None:
                query = query.where(AppMonitor.user_id == user_id)

            # 只查询活跃状态（未生成或生成中）
            query = query.where(AppMonitor.status.in_([0, 1]))
            query = query.order_by(AppMonitor.create_time.desc())

            result = await db.execute(query)
            return result.scalars().all()
        except Exception as e:
            logger.error(f"查询活跃报告失败: {str(e)}")
            return []

    @classmethod
    async def get_completed_reports(
            cls,
            db: AsyncSession,
            days: int = 30
    ) -> Sequence[AppMonitor]:
        """
        获取最近N天内完成的报告记录
        """
        try:
            from datetime import timedelta
            cutoff_date = datetime.now() - timedelta(days=days)

            result = await db.execute(
                select(AppMonitor)
                .where(
                    AppMonitor.deleted == 0,
                    AppMonitor.status == 2,  # 已生成报告
                    AppMonitor.create_time >= cutoff_date
                )
                .order_by(AppMonitor.create_time.desc())
            )
            return result.scalars().all()
        except Exception as e:
            logger.error(f"查询完成报告失败: {str(e)}")
            return []

    @classmethod
    async def batch_update_progress(
            cls,
            db: AsyncSession,
            session_id: str,
            progress_status: int
    ) -> bool:
        """
        批量更新同一会话的所有报告进度
        """
        try:
            progress_status = max(0, min(100, progress_status))

            result = await db.execute(
                update(AppMonitor)
                .where(
                    AppMonitor.session_id == session_id,
                    AppMonitor.deleted == 0
                )
                .values(
                    progress_status=progress_status,
                    update_time=datetime.now()
                )
            )
            await db.flush()
            
            # 检查是否影响了记录
            if result.rowcount > 0:
                logger.info(f"批量更新会话进度成功 SessionID: {session_id}, Progress: {progress_status}%, 影响记录数: {result.rowcount}")
                return True
            else:
                logger.warning(f"批量更新未影响任何记录，可能会话ID不存在或记录已删除: {session_id}")
                return False
        except Exception as e:
            logger.error(f"批量更新会话进度失败 SessionID: {session_id}, 错误: {str(e)}", exc_info=True)
            await db.rollback()
            return False

    @classmethod
    async def get_report_statistics(cls, db: AsyncSession, user_id: str = None) -> dict:
        """
        获取报告统计信息
        """
        try:
            from sqlalchemy import func

            query = select(
                func.count(AppMonitor.id).label('total_reports'),
                func.count().filter(AppMonitor.status == 0).label('pending_reports'),
                func.count().filter(AppMonitor.status == 1).label('generating_reports'),
                func.count().filter(AppMonitor.status == 2).label('completed_reports'),
                func.count().filter(AppMonitor.status == -1).label('failed_reports'),
                func.avg(AppMonitor.progress_status).label('avg_progress')
            ).where(AppMonitor.deleted == 0)

            if user_id:
                query = query.where(AppMonitor.user_id == user_id)

            result = await db.execute(query)
            stats = result.first()

            return {
                'total_reports': stats.total_reports or 0,
                'pending_reports': stats.pending_reports or 0,
                'generating_reports': stats.generating_reports or 0,
                'completed_reports': stats.completed_reports or 0,
                'failed_reports': stats.failed_reports or 0,
                'avg_progress': round(stats.avg_progress or 0, 2)
            }
        except Exception as e:
            logger.error(f"获取报告统计失败: {str(e)}")
            return {}

    @classmethod
    async def update_by_id(cls, db: AsyncSession, id: str, update_data: AppMonitor) -> Optional[AppMonitor]:
        """
        根据ID查询并更新记录
        
        Args:
            db: 数据库异步会话
            id: 要更新的记录ID
            update_data: 包含更新数据的AppMonitor实体
            
        Returns:
            更新后的AppMonitor实例，失败返回None
        """
        try:
            # 先查询现有记录
            existing = await cls.get_by_id(db, id)
            if not existing:
                logger.error(f"更新失败：未找到ID为 {id} 的记录")
                return None
                
            # 复制更新数据的字段值（排除主键、创建时间和内部属性）
            for key, value in update_data.__dict__.items():
                if not key.startswith('_') and key not in ['id', 'create_time'] and hasattr(existing, key):
                    setattr(existing, key, value)
            
            # 自动更新update_time
            existing.update_time = datetime.now()
            
            await db.flush()
            await db.refresh(existing)  # 刷新获取最新数据
            
            logger.info(f"成功通过ID更新监控记录 ID: {id}")
            return existing
            
        except Exception as e:
            logger.error(f"通过ID更新监控记录失败 ID: {id}, 错误: {str(e)}")
            await db.rollback()
            return None
