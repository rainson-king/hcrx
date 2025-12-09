from sqlalchemy.ext.asyncio import AsyncSession

from module_app.entity.vo.app_company_vo import AppReportCreateModel, AppReportModel
from module_app.entity.vo.app_user_vo import AppUserModel
from module_app.service.app_company_service import AppCompanyService
from utils.common_util import AssertUtil


class AppReportService:
    '''
    报告服务
    '''
    @classmethod
    async def save_business_report(self, query_db: AsyncSession,
                                   user: AppUserModel,
                                   model: AppReportCreateModel) -> AppReportModel:
        '''
        保存报告
        逻辑类似接口（/app/company/createReport）
        '''
        AssertUtil.true_service(model.type is not None, "报告类型不能为空")
        if model.type == 0:
            AssertUtil.true_service(user.report_count > 0, "用户可用报告数量不足")
        if model.type == 1:
            AssertUtil.true_service(user.business_report_count > 0, "用户可用报告数量不足")
        if model.type in [2, 3, 4, 5, 6, 7, 8, 9]:
            AssertUtil.true_service(user.other_report_count > 0, "用户可用报告数量不足")
        return await AppCompanyService.create_report(query_db, model, user_id=user.id)

    @classmethod
    async def update_business_report(self, db: AsyncSession,
                                     session_id: str,
                                     user: AppUserModel,
                                     reportdata: dict
                                     ) -> bool:

        return True
