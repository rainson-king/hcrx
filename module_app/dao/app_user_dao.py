from datetime import datetime, time, timedelta
from typing import Union, List, Tuple, Any, Sequence

from sqlalchemy import select, update, func, Row, RowMapping, Integer, String, cast
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.user_do import SysUser, SysCustomer
from module_admin.entity.vo.common_vo import BasePageModel
from module_admin.entity.vo.user_vo import CurrentUserModel, UserInfoModel
from module_admin.dao.dict_dao import DictDataDao
from module_app.entity.do.app_session_do import AppChatSession
from module_app.entity.do.app_user_do import AppUserCallbackLog, AppUserInviteOrderExtend, AppUserWechat, AppUser, AppUserOrigin, AppUserInvite, AppUserExtend, AppUserEnter
from module_app.entity.vo.app_user_vo import AppUserInviteQueryModel, AppUserQueryModel, InviteModel
from utils.common_util import get_uuid
from utils.page_util import PageUtil


class AppUserDao:
    @classmethod
    async def get_by_open_id(cls, db: AsyncSession, open_id: str) -> AppUserWechat:
        """
        根据微信 open_id 查询用户信息

        :param db: 异步数据库会话对象
        :type db: AsyncSession
        :param open_id: 微信用户的 open_id
        :type open_id: str
        :return: 匹配的 AppUserWechat 对象，如果未找到则返回 None
        :rtype: AppUserWechat or None
        """
        return (
            await db.execute(
                select(AppUserWechat).where(AppUserWechat.wechat_open_id == open_id)
            )
        ).scalars().first()

    @classmethod
    async def get_user_by_id(cls, db: AsyncSession, user_id: str) -> AppUser:
        """
        根据user_id查询用户信息
        :param user_id: 用户id
        :param db: orm对象
        :return:
        """
        return (await db.execute(select(AppUser).where(AppUser.id == user_id))).scalars().first()

    @classmethod
    async def get_user_by_phone_and_check_reactivation(cls, db: AsyncSession, phone: str) -> AppUser | None:
        """
        根据 user_id 查询用户，并判断是否存在 status=0 和 status=1 的多条记录
        如果存在，则返回 None（表示曾注销又重新注册）
        否则返回当前有效的用户信息
        """
        result = await db.execute(
            select(AppUser).where(AppUser.phonenumber == phone)
        )
        users = result.scalars().all()

        if not users:
            return None

        # 提取所有 status 值
        statuses = set(user.status for user in users)

        # 检查是否存在任何注销记录（status=0）
        if any(user.status == 0 for user in users):
            return None  # 只要存在注销记录就返回None

        # 否则返回当前有效的用户（status=1）
        return next((user for user in users if user.status == 1), None)

    @classmethod
    async def get_wechat_by_user_id(cls, db: AsyncSession, user_id: str) -> AppUserWechat:
        """
        根据user_id查询用户信息
        :param user_id: 用户id
        :param db: orm对象
        :return:
        """
        return (await db.execute(select(AppUserWechat).where(AppUserWechat.user_id == user_id))).scalars().first()

    @classmethod
    async def edit_user_wechat(cls, db: AsyncSession, user_wechat: dict) -> None:

        if 'id' not in user_wechat:
            raise ValueError("user_wechat must contain 'id'")
        if 'update_time' not in user_wechat:
            user_wechat['update_time'] = datetime.now()
        await db.execute(update(AppUserWechat), [user_wechat])

    @classmethod
    async def get_by_phone(cls, db: AsyncSession, phone: str) -> AppUser:
        """
        根据手机号查询用户信息
        :param phone: 手机号
        :param db: orm对象
        :return:
        """
        assert phone, 'phone is require'
        return (
            await db.execute(
                select(AppUser).where(
                    AppUser.phonenumber == phone,
                    AppUser.status == 1
                )
            )
        ).scalars().first()

    @classmethod
    async def add_user(
            cls,
            db: AsyncSession,
            phone: str,
            username: str,
            avatar: str,
            create_time: datetime = None,
            update_time: datetime = None,
            vip_expire_time: datetime = None,
            remark: str = None,
            status: int = 1,
            report_count: int = 1,
            business_report_count: int = 1,
            other_report_count: int = 1,
            source: int = 0
    ) -> AppUser:
        """
        添加新用户

        :param db: 异步数据库会话对象
        :param phone: 用户手机号
        :param username: 用户名
        :param avatar: 用户头像 URL
        :param create_time: 创建时间，默认为当前时间
        :param update_time: 更新时间，默认为当前时间
        :param vip_expire_time: VIP 过期时间，默认为当前时间后 30 天
        :param remark: 备注信息，默认为 None
        :param status: 用户状态，默认为 '0'
        :param report_count: 1 用户可用报告次数
        :param business_report_count: 用户可用工商报告次数
        :param other_report_count: 用户可用8大报告次数
        :return: 新创建的 AppUser 对象
        :rtype: AppUser
        """
        if create_time is None:
            create_time = datetime.now()
        if update_time is None:
            update_time = datetime.now()
        if vip_expire_time is None:
            vip_expire_time = datetime.now() + timedelta(days=30)
        app_user = AppUser(
            id=get_uuid(),
            user_name=username,
            phonenumber=phone,
            avatar=avatar,
            create_time=create_time,
            update_time=update_time,
            vip_expire_time=vip_expire_time,
            remark=remark,
            status=status,
            report_count=report_count,
            business_report_count=business_report_count,
            other_report_count=other_report_count,
            source=source
        )
        db.add(app_user)
        await db.flush()

        return app_user

    @classmethod
    async def add_user_wechat(
            cls,
            db: AsyncSession,
            open_id: str,
            create_time: datetime = None,
            update_time: datetime = None,
            app_id: str = "",
            union_id: str = "",
            user_id: str = None,
    ) -> AppUserWechat:
        """
        添加微信用户信息

        :param db: 异步数据库会话对象
        :param user_id: 用户 ID
        :param open_id: 微信用户的 open_id
        :param create_time: 创建时间，默认为当前时间
        :param update_time: 更新时间，默认为当前时间
        :param app_id: 微信应用 ID，默认为 None
        :param union_id: 微信 union_id，默认为 None
        :return: 新创建的 AppUserWechat 对象
        """
        if create_time is None:
            create_time = datetime.now()
        if update_time is None:
            update_time = datetime.now()
        user_wechat = AppUserWechat(
            id=get_uuid(),
            wechat_open_id=open_id,
            create_time=create_time,
            update_time=update_time,
            wechat_app_id=app_id,
            wechat_union_id=union_id,
            user_id=user_id
        )
        db.add(user_wechat)
        await db.flush()

        return user_wechat

    @classmethod
    async def query(cls, db: AsyncSession, model: AppUserQueryModel, current_user: UserInfoModel, is_page: bool = False):
        assert model, 'query is required'
        # 基础查询条件
        conditions = [
            func.lower(AppUser.phonenumber).contains(func.lower(model.phonenumber)) if model.phonenumber else True,
            AppUser.vip_user == model.vip_user if model.vip_user is not None else True,
            AppUser.source == model.source if model.source is not None else True,
            AppUser.user_type == model.user_type if model.user_type is not None else True,
            AppUser.status == model.status if model.status is not None else True,
            AppUser.user_callback_state == model.user_callback_state if model.user_callback_state is not None else True
        ]
        
        if model.begin_time is not None and model.end_time is not None:
            conditions.append(
                AppUser.create_time.between(
                    datetime.combine(datetime.strptime(model.begin_time, '%Y-%m-%d'), time(00, 00, 00)),
                    datetime.combine(datetime.strptime(model.end_time, '%Y-%m-%d'), time(23, 59, 59)),
                )
            )

        # 初始化查询
        query = select(AppUser).where(*conditions)

        if current_user:
            # 获得可查看的角色列表
            dictDataList = await DictDataDao.query_dict_data_list(db, "show_role_list")
            roleList = [
                dictData.dict_value
                for dictData in dictDataList
            ]
            if not roleList:
                roleList = ["1"]

            if current_user.role_ids in roleList:
                # 管理员查询保持不变
                print("管理员查询保持不变")
                pass
            else:
                # 非管理员用户（如客服）的查询
                query = (
                    select(AppUser)
                    .join(
                        AppChatSession,
                        AppChatSession.user_id == AppUser.id
                    )
                    .where(
                        *conditions,
                        AppChatSession.type == 'BANK',
                        AppChatSession.info['cs_id'].as_string() == str(current_user.user_id)
                    ).group_by(AppUser.id)
                )

        # 统一排序和分页处理
        query = query.order_by(AppUser.create_time.desc())

        result = await PageUtil.paginate(db, query, model.page_num, model.page_size, is_page)
        if result:
            for item in result.rows:
                try:
                    extendInfo = await db.execute(select(AppUserInviteOrderExtend).where(
                        AppUserInviteOrderExtend.user_id == item["id"]
                    ).order_by(
                        AppUserInviteOrderExtend.create_time.desc()
                    ).limit(1))
                    groupInfo = extendInfo.scalar()
                    item["groupName"] = groupInfo.invite_group_name if groupInfo and groupInfo.invite_group_name else ""
                    
                    user_callback_info = await db.execute(
                        select(AppUserCallbackLog).where(
                            AppUserCallbackLog.user_id == item["id"],
                            AppUserCallbackLog.deleted == 0
                        ).order_by(
                            AppUserCallbackLog.create_time.desc()
                        ).limit(1)
                    )
                    userCallbackInfo = user_callback_info.scalar()
                    item["visitDate"] = userCallbackInfo.create_time if userCallbackInfo else ""
                    item["visitRemark"] = userCallbackInfo.callback_remark if userCallbackInfo and userCallbackInfo.callback_remark else ""
                except Exception as e:
                    print("获得团队信息失败", item, "异常信息：", e)
        return result

    @classmethod
    async def query_invite_user_list(cls, db: AsyncSession, 
                                     model: AppUserInviteQueryModel,
                                     start_time_dt: datetime,
                                     end_time_dt: datetime,
                                     is_page: bool = True):
        assert model, 'query is required'
        # 基础查询条件
        conditions = [
            AppUser.source == 2,
            AppUser.create_time.between(
                start_time_dt, end_time_dt
            ),
            func.lower(AppUser.phonenumber).contains(func.lower(model.phonenumber)) if model.phonenumber else True
        ]
        
        if model.begin_time is not None and model.end_time is not None:
            conditions.append(
                AppUser.create_time.between(
                    datetime.combine(datetime.strptime(model.begin_time, '%Y-%m-%d'), time(00, 00, 00)),
                    datetime.combine(datetime.strptime(model.end_time, '%Y-%m-%d'), time(23, 59, 59)),
                )
            )

        # 初始化查询
        query = select(AppUser).where(*conditions).order_by(AppUser.create_time.desc())
        
        return await PageUtil.paginate(db, query, model.page_num, model.page_size, is_page)

    @classmethod
    async def query_invite_user_ids_list(cls, db: AsyncSession, 
                                         model: AppUserInviteQueryModel,
                                         start_time_dt: datetime,
                                         end_time_dt: datetime):
        assert model, 'query is required'
        # 基础查询条件
        conditions = [
            AppUser.source == 2,
            AppUser.create_time.between(
                start_time_dt, end_time_dt
            ),
            func.lower(AppUser.phonenumber).contains(func.lower(model.phonenumber)) if model.phonenumber else True
        ]
        
        if model.begin_time is not None and model.end_time is not None:
            conditions.append(
                AppUser.create_time.between(
                    datetime.combine(datetime.strptime(model.begin_time, '%Y-%m-%d'), time(00, 00, 00)),
                    datetime.combine(datetime.strptime(model.end_time, '%Y-%m-%d'), time(23, 59, 59)),
                )
            )

        # 初始化查询
        query = select(AppUser.id).where(*conditions).order_by(AppUser.create_time.desc())
        result = await db.execute(query)
        return result.scalars().all()

    @classmethod
    async def add_user_origin(
            cls,
            db: AsyncSession,
            new_user: AppUser,
            create_time: datetime = None
    ) -> Union[None, AppUserOrigin]:
        phone_history = await cls.get_origin_by_phone(db, new_user.phonenumber)
        if phone_history:
            return None
        user_origin = AppUserOrigin(
            origin_user_id=new_user.id,
            phonenumber=new_user.phonenumber,
            create_time=create_time or datetime.now(),
        )
        db.add(user_origin)
        await db.flush()

    @classmethod
    async def get_origin_by_phone(cls, query_db: AsyncSession, phonenumber: str) -> Union[None, AppUserOrigin]:
        assert phonenumber, 'phonenumber is required'
        return (
            await query_db.execute(
                select(AppUserOrigin).where(
                    AppUserOrigin.phonenumber == phonenumber
                ).offset(0).limit(1)
            )
        ).scalars().first()

    @classmethod
    async def add_user_invite(
            cls,
            db: AsyncSession,
            invite_user: AppUser,
            new_user: AppUser,
            reward_report_count: int = 0,
            create_time: datetime = None
    ):
        invite_user = AppUserInvite(
            id=get_uuid(),
            invite_user_id=invite_user.id,
            invite_phonenumber=invite_user.phonenumber,
            user_id=new_user.id,
            phonenumber=new_user.phonenumber,
            reward_report_count=reward_report_count,
            create_time=create_time or datetime.now()
        )
        db.add(invite_user)
        await db.flush()

    @classmethod
    async def get_invite_by(cls, query_db: AsyncSession, user_id: str) -> Union[None, AppUserInvite]:
        return (
            await query_db.execute(
                select(AppUserInvite).where(
                    AppUserInvite.user_id == user_id
                ).offset(0).limit(1)
            )
        ).scalars().first()

    @classmethod
    async def query_invite(cls, db: AsyncSession, model: BasePageModel, user_id: str, is_page: bool = False):
        assert model, 'query is required'
        query = select(
            AppUserInvite, AppUser).join(
            AppUser, AppUserInvite.invite_user_id == AppUser.id
        ).where(
            AppUserInvite.invite_user_id == user_id
        ).order_by(AppUserInvite.create_time.desc())

        def callback(result: List[Tuple[AppUserInvite, AppUser]]):
            ss = [InviteModel.model_construct(**x[0].__dict__, avatar=x[1].avatar) for x in result]
            for x in ss:
                x.phonenumber = x.phonenumber[:3] + "****" + x.phonenumber[-4:]
            return ss

        return await PageUtil.paginate(db, query, model.page_num, model.page_size, is_page, row_callback=callback)

    @classmethod
    async def count_reward_report_count(cls, db: AsyncSession, user_id: str):
        return (
            await db.execute(
                select(
                    func.count(AppUserInvite.reward_report_count)
                ).where(
                    AppUserInvite.invite_user_id == user_id
                )
            )
        ).scalars().first()

    @classmethod
    async def edit(cls, db: AsyncSession, user: dict) -> None:
        """
        编辑用户数据库操作

        :param db: orm对象
        :param user: 需要更新的用户字典
        :return: 编辑校验结果
        """
        if 'id' not in user:
            raise ValueError("user must contain 'id'")
        if 'update_time' not in user:
            user['update_time'] = datetime.now()
        await db.execute(update(AppUser), [user])

    @classmethod
    async def get_user_extend_by_user_id(cls, db: AsyncSession, user_id: str) -> AppUserExtend:
        result = await db.execute(
            select(AppUserExtend).where(AppUserExtend.user_id == user_id)
        )
        return result.scalars().first()

    @classmethod
    async def update_user_extend(cls, db: AsyncSession, user_id: str, **kwargs):
        extend = await cls.get_user_extend_by_user_id(db, user_id)
        if not extend:
            return await cls.add_user_extend(db, user_id, **kwargs)
        for key, value in kwargs.items():
            setattr(extend, key, value)
        return extend

    @classmethod
    async def add_user_extend(
            cls,
            db: AsyncSession,
            user_id: str,
            **kwargs
    ) -> AppUserExtend:
        """
        添加用户扩展信息
        :param db: 异步数据库会话
        :param user_id: 用户ID
        :param kwargs: 参数
        :return: 新建的 AppUserExtend 对象
        """

        extend = AppUserExtend(
            user_id=user_id,
            **kwargs
        )
        db.add(extend)
        await db.flush()
        return extend

    @classmethod
    async def create_user_extend(cls, db: AsyncSession,
                                 user_id: str, ):
        extend = AppUserExtend(
            user_id=user_id,
        )
        db.add(extend)
        await db.flush()
        return extend

    @classmethod
    async def get_by_union_id(cls, db: AsyncSession,  union_id:str):
        return (
            await db.execute(
                select(AppUserWechat).where(AppUserWechat.wechat_union_id == union_id)
            )
        ).scalars().first()


    @classmethod
    async def get_user_enter_by_id(cls, db: AsyncSession, user_id: str):
        """
        根据用户id获取入驻信息
        :param db: 数据库句柄
        :param user_id: 用户id
        :return: 用户入驻信息
        """
        return (
            await db.execute(
                select(AppUserEnter).where(AppUserEnter.user_id == user_id)
            )
        ).scalars().first()

    @classmethod
    async def update_user_enter(cls, db: AsyncSession, enter_dict:dict):
        """
        更新用户入驻信息
        :param db: 数据库
        :param enter_dict: 更新字典
        :return: None
        """
        if 'user_id' not in enter_dict:
            raise ValueError("user must contain 'user_id'")

        user_id = enter_dict['user_id']
        enter_sign = enter_dict.get("enter_sign", 1)
        user_enter = await cls.get_user_enter_by_id(db, user_id)

        if not user_enter:
            await cls.add_user_enter(db, user_id, enter_sign=enter_sign, reminder_time=datetime.now())
        else:
            await db.execute(update(AppUserEnter), [enter_dict])


    @classmethod
    async def add_user_enter(cls, db: AsyncSession, user_id: str, **kwargs):
        """
        新建用户入驻信息
        :param db: 数据库
        :param user_id: 用户id
        :param kwargs: 其他参数
        :return: AppUserEnter
        """
        extend = AppUserEnter(
            user_id=user_id,
            **kwargs
        )
        db.add(extend)
        await db.flush()
        return extend


    @classmethod
    async def get_user_list_by_create_time(cls, db: AsyncSession, create_time=None):
        """
        根据创建时间查询用户
        :param db: 数据库句柄
        :param create_time: 创建时间 如果为空是为全量查询
        :return: 用户列表
        """

        if create_time is None:
            user_list = await db.execute(
                select(AppUser)
            )
        else:
            user_list = await db.execute(
                    select(AppUser).where(AppUser.create_time >= create_time)
                )

        return user_list.scalars().all()


    # 用户身份
    @classmethod
    async def query_user_role(cls, query_db: AsyncSession, phonenumber: str):
        stmt = select(SysUser.user_id).where(
            SysUser.phonenumber == phonenumber,
            SysUser.status == '0'
        )
        result = await query_db.execute(stmt)
        user_obj = result.scalar()

        if user_obj is None:
            return 0, 0
        else:
            return 1, user_obj

    # 修改用户类型
    @classmethod
    async def update_user_type(cls, query_db: AsyncSession, user_id, user_type=1):
        stmt = update(AppUser).where(AppUser.id == user_id).values(user_type=user_type)
        await query_db.execute(stmt)

    @classmethod
    async def query_callback_record(cls, db: AsyncSession, userId: str):

        user_callback_list = await db.execute(
            select(AppUserCallbackLog).where(
                AppUserCallbackLog.user_id == userId,
                AppUserCallbackLog.deleted == 0
            ).order_by(
                AppUserCallbackLog.create_time.desc()
            )
        )

        return user_callback_list.scalars().all()

    @classmethod
    async def saveCallbackRecord(cls, db: AsyncSession, callbackInfo: dict) -> None:
        info = AppUserCallbackLog(
            **callbackInfo
        )
        db.add(info)
        await db.flush()

    @classmethod
    async def save_user_invite_order_extend(cls, query_db: AsyncSession, info: AppUserInviteOrderExtend):
        query_db.add(info)
        await query_db.flush()
