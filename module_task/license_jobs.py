from config.get_db import get_db

from module_app.service.app_license_service import AppLicenseService


async def auto_expire(*args, **kwargs):
    async for db in get_db():
        await AppLicenseService.auto_expire_license(db)


