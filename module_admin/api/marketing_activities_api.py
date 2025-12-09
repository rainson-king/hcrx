from fastapi import APIRouter, Depends, Query, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession

from config.get_db import get_db
from module_admin.entity.vo.activities_vo import ActivitiesModel, DeleteActivitiesModel
from module_admin.entity.vo.common_vo import BasePageModel
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.activities_service import ActivitiesService
from module_admin.service.login_service import LoginService
from module_admin.util.notification_util import send_wechat_notification
from utils.response_util import ResponseUtil

activitiesApi = APIRouter(prefix='/app/activities')


@activitiesApi.get('/list', summary='活动列表')
async def query_activities_list(
        page_model: BasePageModel = Depends(BasePageModel.as_query),
        query_db: AsyncSession = Depends(get_db),
        _: CurrentUserModel = Depends(LoginService.get_current_user)
):
    """
    获取活动列表
    """

    result = await ActivitiesService.query_activities_list(query_db, page_model, is_page=True)

    return ResponseUtil.success(data=result)


@activitiesApi.post('/addActivities', summary='新增活动',
                    response_model=ActivitiesModel)
async def add_activities(
        activities_model: ActivitiesModel,
        background_tasks: BackgroundTasks,  # 添加这一行
        query_db: AsyncSession = Depends(get_db),
        _: CurrentUserModel = Depends(LoginService.get_current_user)
):
    """
    新增活动
    """
    result = await ActivitiesService.add_activities(query_db, activities_model)
    if result.is_success:
        background_tasks.add_task(send_wechat_notification, activities_model)
    return ResponseUtil.success(msg=result.message)


@activitiesApi.put('/editActivities', summary='修改活动', response_model=ActivitiesModel)
async def edit_activities(
        activities_model: ActivitiesModel,
        query_db: AsyncSession = Depends(get_db),
        activity_id: int = Query(..., description='活动ID'),
        _: CurrentUserModel = Depends(LoginService.get_current_user)
):
    """
    修改活动
    """
    result = await ActivitiesService.edit_activities(query_db, activities_model, activity_id)
    return ResponseUtil.success(msg=result.message)


@activitiesApi.delete('/{activity_ids}', summary='删除活动', response_model=DeleteActivitiesModel)
async def delete_activities(
        activity_ids: str,
        query_db: AsyncSession = Depends(get_db),
        _: CurrentUserModel = Depends(LoginService.get_current_user)
):
    """
    删除活动
    """
    delete_activity = DeleteActivitiesModel(activityIds=activity_ids)
    result = await ActivitiesService.delete_activities(query_db, delete_activity)
    return ResponseUtil.success(msg=result.message)


@activitiesApi.get('/{activity_name}', summary='根据输入名称查询活动', response_model=ActivitiesModel)
async def get_activities_by_name(
        activity_name: str,
        query_db: AsyncSession = Depends(get_db),
        _: CurrentUserModel = Depends(LoginService.get_current_user)
):
    """
    根据输入名称查询活动
    """
    result = await ActivitiesService.get_activities_by_name(query_db, activity_name)
    return ResponseUtil.success(data=result)


@activitiesApi.get('/notExpirePhones/{activity_id}', summary='未生效人员电话号列表')
async def get_activities_by_phone_and_not_expired(
        activity_id: int,
        query_db: AsyncSession = Depends(get_db),
        _: CurrentUserModel = Depends(LoginService.get_current_user)
):
    """
    查询当前活动未生效电话号
    """
    result = await ActivitiesService.get_activities_by_id_and_not_expired(query_db, activity_id)
    return ResponseUtil.success(data=result)


@activitiesApi.get('/daily-stats/yesterday', summary='按照粒度统计报告企服数据')
async def get_daily_stats_yesterday(
        query_db: AsyncSession = Depends(get_db),
        date: str = Query(None, description='统计日期'),
        granularity: str = Query('day', description='统计粒度'),
        user: CurrentUserModel = Depends(LoginService.get_current_user)
):
    """
    昨日活动统计
    """
    result = await ActivitiesService.get_daily_stats_yesterday(query_db, user.user, date, granularity)
    return ResponseUtil.success(data=result)


@activitiesApi.get('/daily-stats/all', summary='统计所有报告企服数据')
async def get_daily_stats_yesterday(
        query_db: AsyncSession = Depends(get_db),
        user: CurrentUserModel = Depends(LoginService.get_current_user)
):
    """
    昨日活动统计
    """
    result = await ActivitiesService.get_daily_stats_all(query_db, user.user)
    return ResponseUtil.success(data=result)
