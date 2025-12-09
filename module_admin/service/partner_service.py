import os
from venv import logger

from fastapi import BackgroundTasks
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from exceptions.exception import ServiceException
from module_admin.dao.partner_dao import PartnerDao
from module_admin.entity.do.partner_do import SysPartner, SysPartnerUser, SysPartnerProduct
from module_admin.entity.vo.common_vo import CrudResponseModel
from module_admin.entity.vo.dept_vo import DeptModel
from module_admin.entity.vo.partner_vo import PartnerCreateModel, PartnerUpdateModel, PartnerUserCreateModel, \
    PartnerModel, PartnerUserQueryModel, PartnerUserUpdateModel, PartnerUserModel, PartnerProductCreateModel, \
    PartnerProductQueryModel, PartnerProductModel, PartnerProductUpdateModel, PartnerQueryModel, \
    PartnerNodeModel, PartnerCountModel, EnterCreateModel
from module_admin.entity.vo.user_vo import EditUserModel, AddUserModel
from module_admin.service.dept_service import DeptService
from module_admin.service.sms_service import SmsService
from module_admin.service.user_service import UserService
from module_app.service.app_user_service import AppUserService
from module_admin.util.notification_util import send_wechat_notification_partner
from module_app.dao.app_user_dao import AppUserDao
from utils.common_util import AssertUtil, get_config_from_redis, get_uuid, validate_phone_number, get_redis_config
from utils.page_util import PageRespModel
from utils.pwd_util import PwdUtil


class PartnerService:
    @classmethod
    async def create_partner(
            cls, redis: Redis,
            query_db: AsyncSession,
            model: PartnerCreateModel,
            operator: str
    ) -> PartnerModel:
        parent_id = await get_config_from_redis(redis, "sys.partner.parent_dept_id")
        AssertUtil.true_service(parent_id, "请先配置 sys.partner.parent_dept_id :服务商根节点")
        parent_id = int(parent_id)
        dept_model = DeptModel.model_construct(
            dept_name=model.dept_name,
            parent_id=parent_id,
            status=model.status,
            create_by=operator,
            update_by=operator
        )
        AssertUtil.true_service(
            await DeptService.check_dept_name_unique_services(query_db, dept_model),
            "服务商已存在"
        )
        result: CrudResponseModel = await DeptService.add_dept_services(query_db, dept_model, do_commit=False)
        partner_id = get_uuid()
        await PartnerDao.create_partner(
            query_db,
            id=partner_id,
            **model.model_dump(exclude_none=True, exclude={'dept_name', 'status'}),
            dept_id=result.result,
            update_by=operator,
            create_by=operator
        )
        await query_db.commit()
        return await cls.get_model_by_id(query_db, partner_id)

    @classmethod
    async def query_partner(
            cls, query_db: AsyncSession, model: PartnerQueryModel, is_page=True
    ) -> PageRespModel[PartnerModel] | list[PartnerModel]:
        return await PartnerDao.query_partner(query_db, model, is_page=is_page)

    @classmethod
    async def query_count_partner(
            cls, query_db: AsyncSession, model: PartnerQueryModel, is_page=True
    ) -> PageRespModel[PartnerCountModel] | list[PartnerCountModel]:
        return await PartnerDao.query_count_partner(query_db, model, is_page=is_page)

    @classmethod
    async def update_partner(
            cls,
            query_db: AsyncSession,
            partner_id: str,
            model: PartnerUpdateModel,
            operator: str
    ) -> PartnerModel:
        partner = await cls.get_by_id(query_db, partner_id)
        AssertUtil.true_service(partner, "服务商不存在")
        if model.status is not None:
            dept = await DeptService.dept_detail_services(query_db, partner.dept_id)
            await DeptService.edit_dept_services(
                query_db,
                DeptModel.model_construct(
                    dept_name=dept.dept_name,
                    status=model.status,
                    dept_id=partner.dept_id,
                    update_by=operator
                ),
                False
            )
        if model.type is not None or model.main_img is not None:
            await PartnerDao.update_partner(
                query_db,
                id=partner_id,
                type=model.type,
                main_img=model.main_img,
                update_by=operator
            )
        await query_db.commit()
        return await cls.get_model_by_id(query_db, partner_id)

    @classmethod
    async def get_by_id(cls, db: AsyncSession, partner_id: str) -> SysPartner | None:
        return await PartnerDao.get_by_id(db, partner_id)

    @classmethod
    async def get_model_by_id(cls, db: AsyncSession, partner_id: str) -> PartnerModel | None:
        return await PartnerDao.get_model_by_id(db, partner_id)

    @classmethod
    async def create_partner_user(
            cls,
            background_tasks: BackgroundTasks,
            db: AsyncSession,
            model: PartnerUserCreateModel,
            operator: str
    ) -> PartnerUserModel:
        AssertUtil.true_service(validate_phone_number(model.phonenumber), "手机号格式不正确")
        AssertUtil.true_service(model.partner_id, "合作商不能为空")
        partner = await cls.get_model_by_id(db, partner_id=model.partner_id)
        role_id = await get_redis_config("sys.partner.parent_user_role_id")
        AssertUtil.true_service(role_id, "请先配置 sys.partner.parent_user_role_id:服务商用户角色")

        # 查询手机号是否在app_user中存在
        user_obj = await AppUserService.get_by_phone(db, model.phonenumber)
        AssertUtil.true_service(user_obj, "手机号未在小程序中注册，请先注册后再进行添加。")

        role_id = int(role_id)
        result = await UserService.add_user_services(
            db,
            AddUserModel.model_construct(
                **model.model_dump(exclude_none=True, exclude={'partner_id'}),
                user_name=model.phonenumber,
                dept_id=partner.dept_id,
                password=PwdUtil.generate_random_password(8),
                create_by=operator,
                update_by=operator,
                role_ids=[role_id]
            ),
            False
        )
        partner_user_id = get_uuid()
        await PartnerDao.create_partner_user(
            db,
            id=partner_user_id,
            user_id=result.result,
            create_by=operator,
            update_by=operator,
            **model.model_dump(exclude_none=True, exclude={'nick_name', 'avatar', 'status', 'phonenumber'})
        )

        # 更新用户的类型
        user_obj.user_type = 1

        await db.commit()
        try:
            await SmsService.send_reg_success_notify(
                phone_number=model.phonenumber,
                username=model.nick_name,
                service=partner.dept_name
            )
        except:
            logger.exception("发送短信失败")
        background_tasks.add_task(
            send_wechat_notification_partner,
            await PartnerService.get_model_by_patner_id(db, partner.id)
        )
        return await cls.get_partner_user_model_by_id(db, partner_user_id)

    @classmethod
    async def get_partner_user_model_by_id(cls, query_db, partner_user_id) -> PartnerUserModel:
        return await PartnerDao.get_partner_user_model_by_id(query_db, partner_user_id)

    @classmethod
    async def query_partner_user(cls, query_db: AsyncSession, model: PartnerUserQueryModel, is_page=True):
        return await PartnerDao.query_partner_user(query_db, model, is_page=is_page)

    @classmethod
    async def update_partner_user(
            cls,
            query_db: AsyncSession,
            model: PartnerUserUpdateModel,
            partner_user_id: str,
            operator: str
    ):
        p_user = await cls.get_partner_user_by_id(query_db, partner_user_id)
        AssertUtil.true_service(p_user, "服务商人员不存在")
        if model.status is not None or model.nick_name is not None or model.avatar is not None:
            await UserService.edit_user_services(
                query_db,
                EditUserModel.model_construct(
                    user_id=p_user.user_id,
                    status=model.status,
                    nick_name=model.nick_name,
                    type='status',
                    update_by=operator,
                    avatar=model.avatar
                ),
                False
            )

            sysUserInfo = await UserService.get_user_basic_by_id(query_db, p_user.user_id)
            if sysUserInfo:
                if model.status == '1':
                    userType = 0
                else:
                    userType = 1
                if sysUserInfo.relation_app_user_id:
                    await AppUserService.update_app_user_type(query_db, sysUserInfo.relation_app_user_id, None, userType)
                else:
                    await AppUserService.update_app_user_type(query_db, None, sysUserInfo.phonenumber, userType)
            else:
                logger.info(f"服务商人员信息：{sysUserInfo.__dict__}")

        dic = model.model_dump(exclude_none=True, exclude={'status', 'nick_name', 'avatar'})
        if dic:
            await PartnerDao.update_partner_user(
                query_db,
                **dic,
                id=partner_user_id,
                update_by=operator
            )
        await query_db.commit()
        return await cls.get_partner_user_model_by_id(query_db, partner_user_id)

    @classmethod
    async def get_partner_user_by_id(cls, query_db: AsyncSession, partner_user_id: str) -> SysPartnerUser | None:
        return await PartnerDao.get_partner_user_by_id(query_db, partner_user_id)

    @classmethod
    async def get_user_by_user_id(cls, query_db: AsyncSession, user_id: int) -> PartnerUserModel | None:
        return await PartnerDao.get_user_by_user_id(query_db, user_id)

    @classmethod
    async def get_app_user_by_user_id(cls, query_db: AsyncSession, user_id: str) -> PartnerUserModel | None:
        """
        获取普通用户信息，兼容企服师
        :param query_db: 查询句柄
        :param user_id: 用户appid
        :return: 兼容后的合作商人员结构
        """

        # 根据user_id获取基本信息
        user_obj = await AppUserDao.get_user_by_id(query_db, user_id)
        phonenumber = user_obj.phonenumber
        if len(phonenumber) == 11:
            phonenumber = phonenumber[:3] + "****" + phonenumber[7:]
        res_data = PartnerUserModel.model_construct(**{
            "nick_name": phonenumber or "",
            "status": "0",
            "avatar": user_obj.avatar or "",
            "employ_year": "",
            "customer_served": "",
            "bank_province": "",
            "bank_city": "",
            "bank_city_address": "",
            "job_title": "",
            "partner_id": "",
            "phonenumber": phonenumber or "",
            "id": "",
            "user_id": user_id,
            "dept_name": "",
        })

        return res_data



    @classmethod
    async def query_product(
            cls,
            query_db: AsyncSession,
            model: PartnerProductQueryModel,
            is_page: bool = True
    ) -> list[PartnerProductModel] | PageRespModel[PartnerProductModel] | None:
        return await PartnerDao.query_product(query_db, model, is_page)

    @classmethod
    async def check_product_name_unique(cls, db: AsyncSession, model: PartnerProductQueryModel):
        AssertUtil.true_service(model.name, "产品名称不能为空")
        products: list[PartnerProductModel] = await cls.query_product(
            db,
            PartnerProductQueryModel(partner_id=model.partner_id, name=model.name),
            False
        )
        if products:
            for product in products:
                if product.id != model.id:
                    return False
        return True

    @classmethod
    async def create_partner_product(
            cls,
            query_db: AsyncSession,
            model: PartnerProductCreateModel,
            operator: str
    ) -> PartnerProductModel | None:
        AssertUtil.true_service(model.partner_id, "服务商ID不能为空")
        partner = await cls.get_by_id(query_db, model.partner_id)
        AssertUtil.true_service(partner, "服务商不存在")
        AssertUtil.true_service(
            await cls.check_product_name_unique(
                query_db,
                PartnerProductQueryModel.model_construct(
                    id=None,
                    name=model.name,
                    partner_id=model.partner_id
                )
            ),
            "产品名称重复")
        partner_product_id = get_uuid()
        await PartnerDao.create_partner_product(
            query_db,
            **model.model_dump(exclude_unset=True, exclude={'tags'}),
            tags=[x.model_dump(exclude_unset=True) for x in model.tags] if model.tags else [],
            id=partner_product_id,
            dept_id=partner.dept_id,
            create_by=operator,
            update_by=operator
        )
        await query_db.commit()
        return await cls.get_product_model_by_id(query_db, partner_product_id)

    @classmethod
    async def get_product_by_id(cls, query_db: AsyncSession, partner_product_id: str) -> SysPartnerProduct | None:
        return await PartnerDao.get_product_by_id(query_db, partner_product_id)

    @classmethod
    async def get_product_model_by_id(cls, db: AsyncSession, partner_product_id: str) -> PartnerProductModel | None:
        return await PartnerDao.get_product_model_by_id(db, partner_product_id)

    @classmethod
    async def update_partner_product(
            cls, db: AsyncSession,
            partner_product_id: str,
            model: PartnerProductUpdateModel,
            operator: str
    ) -> PartnerProductModel:
        p_user = await cls.get_product_by_id(db, partner_product_id)
        AssertUtil.true_service(p_user, "服务商产品不存在")
        AssertUtil.true_service(
            await cls.check_product_name_unique(
                db,
                PartnerProductQueryModel.model_construct(
                    id=partner_product_id,
                    name=model.name,
                    partner_id=p_user.partner_id
                )
            ),
            "产品名称已存在")
        await PartnerDao.update_partner_product(
            db, partner_product_id,
            **model.model_dump(exclude_unset=True, exclude={'tags'}),
            tags=[x.model_dump(exclude_unset=True) for x in model.tags] if model.tags else [],
            update_by=operator
        )
        await db.commit()
        return await cls.get_product_model_by_id(db, partner_product_id)

    @classmethod
    async def get_partner_list(cls, db: AsyncSession, model: PartnerQueryModel):
        partners = await cls.query_partner(db, model, False)
        if not partners:
            return []
        products = await cls.query_product(
            db,
            PartnerProductQueryModel(
                partner_ids=[x.id for x in partners], status='0'),
            False
        )
        users = await cls.query_partner_user(
            db,
            PartnerUserQueryModel.model_construct(product_ids=[x.id for x in products], status='0'),
            False
        )
        return [
            PartnerNodeModel.model_construct(
                **x.model_dump(exclude_none=True),
                product_info=[y for y in products if y.partner_id == x.id],
                users=[z for z in users if z.partner_id == x.id]
            ) for x in partners
        ]

    @classmethod
    async def get_model_by_patner_id(cls, query_db: AsyncSession, partner_id: str):
        partnerUser = await PartnerDao.get_partner_id_by_partner(query_db, partner_id)
        if partnerUser:
            return partnerUser

    @classmethod
    async def create_patner_after_check(
            cls,
            query_db: AsyncSession,
            redis: Redis,
            background_tasks: BackgroundTasks,
            params:EnterCreateModel
    ):
        # 检查参数是否正确
        # 检验关键字段
        companyName = params.companyName
        if not companyName:
            params.companyName = ""
        groupType = params.groupType
        if not groupType or str(groupType) not in ["1", "2"]:
            raise ServiceException(message="groupType取值错误")
        systemBusinessName = params.systemBusinessName
        if not systemBusinessName:
            raise ServiceException(message="目前仅允许创建 法务/融资 合作商")
        name = params.name
        mobile = params.mobile
        if not mobile or not name:
            raise ServiceException(message="缺少关键参数name/mobile")

        duty = params.duty
        if not duty:
            raise ServiceException(message="缺少关键参数 职位")

        avatar = params.avatar
        if not avatar:
            raise ServiceException(message="缺少关键参数 头像")

        serviceCount = params.serviceCount
        if serviceCount is None or str(serviceCount).isdigit() is False:
            raise ServiceException(message="缺少关键参数 服务人数")

        serviceLife = params.serviceLife
        if serviceLife is None or str(serviceLife).isdigit() is False:
            raise ServiceException(message="缺少关键参数 服务年限")

        # 服务商
        # 先查找是否存在
        companyName = params.companyName
        groupType = params.groupType
        systemBusinessName = params.systemBusinessName
        name = params.name
        mobile = params.mobile
        relation_user_id = params.relation_user_id

        if systemBusinessName == "融资" and groupType == 1:
            companyName = os.getenv("HCRX_JR_NAME", "华城瑞讯")
            partner_type = "HCRX"
            partner = await PartnerDao.get_partner_by_name(query_db, companyName, partner_type)
        elif systemBusinessName == "融资" and groupType == 2:
            partner_type = "BANK"
            partner = await PartnerDao.get_partner_by_name(query_db, companyName, partner_type)
        elif systemBusinessName == "法务" and groupType == 1:
            companyName = os.getenv("HCRX_FW_NAME", "华城瑞讯-法务")
            partner_type = "HCRX"
            partner = await PartnerDao.get_partner_by_name(query_db, companyName, partner_type)
        elif systemBusinessName == "法务" and groupType == 2:
            partner_type = "LAW_FIRM"
            partner = await PartnerDao.get_partner_by_name(query_db, companyName, partner_type)
        else:
            raise ServiceException(message="目前仅允许创建 法务/融资 合作商")

        # 没找到，就创建
        if not partner:
            operator = "审核后系统自动创建"
            model = PartnerCreateModel.model_construct(
                type=partner_type,
                status='0',
                main_img=None,
                dept_name=companyName,
                bank_name=companyName if partner_type == "BANK" else None
            )
            partner_obj = await cls.create_partner(redis, query_db, model, operator)
        else:
            partner_obj = await cls.get_model_by_id(query_db, partner_id=partner.id)

        dep_id = partner_obj.dept_id
        partner_id = partner_obj.id

        # 创建用户
        # 查找是否存在此用户
        partner_user = await PartnerDao.get_partner_user_by_name(query_db, name)
        if not partner_user:
            # 创建用户
            operator = "审核后系统自动创建"
            model = PartnerUserCreateModel.model_construct(
                nick_name=name,
                status='0',
                avatar=avatar,
                employ_year=str(serviceLife),
                customer_served=str(serviceCount),
                bank_province=None,
                bank_city=None,
                bank_city_address=None,
                job_title=duty,
                partner_id=partner_id,
                phonenumber=mobile,
            )
            user_obj = await cls.create_partner_user(background_tasks, query_db, model, operator)
            if user_obj:
                msg = [True, f"创建成功，id：{user_obj.user_id}"]
            else:
                msg = [False, f"创建失败"]
        else:
            user_obj = await PartnerDao.get_partner_user_model_by_id(query_db, partner_user.id)
            msg = [False, f"用户已存在，id：{user_obj.user_id}"]

        # 关联
        try:
            if msg[0]:
                await PartnerDao.update_sys_users(query_db, user_id=user_obj.user_id, relation_app_user_id=relation_user_id)
        except Exception as e:
            logger.error(f"添加关联用户失败：{e}")

        # 更新appuser
        try:
            if msg[0] and relation_user_id:
                await AppUserDao.update_user_type(query_db, user_id=relation_user_id)
        except Exception as e:
            logger.error(f"更新用户类型失败：{e}")

        await query_db.commit()

        return msg


