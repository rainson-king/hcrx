import asyncio
import os
from datetime import datetime

import oss2
from fastapi import BackgroundTasks, Request, UploadFile

from config.env import UploadConfig
from exceptions.exception import ServiceException
from module_admin.entity.vo.common_vo import CrudResponseModel, UploadResponseModel
from utils.log_util import logger
from utils.upload_util import UploadUtil


class CommonService:
    """
    通用模块服务层
    """

    @classmethod
    async def upload_service(cls, request: Request, file: UploadFile) -> CrudResponseModel:
        """
        通用上传service

        :param request: Request对象
        :param file: 上传文件对象
        :return: 上传结果
        """
        if not UploadUtil.check_file_extension(file):
            raise ServiceException(message='文件类型不合法')
        else:
            relative_path = f'upload/{datetime.now().strftime("%Y")}/{datetime.now().strftime("%m")}/{datetime.now().strftime("%d")}'
            dir_path = os.path.join(UploadConfig.UPLOAD_PATH, relative_path)
            try:
                os.makedirs(dir_path)
            except FileExistsError:
                pass
            filename = f'{file.filename.rsplit(".", 1)[0]}_{datetime.now().strftime("%Y%m%d%H%M%S")}{UploadConfig.UPLOAD_MACHINE}{UploadUtil.generate_random_number()}.{file.filename.rsplit(".")[-1]}'
            filepath = os.path.join(dir_path, filename)
            with open(filepath, 'wb') as f:
                # 流式写出大型文件，这里的10代表10MB
                for chunk in iter(lambda: file.file.read(1024 * 1024 * 10), b''):
                    f.write(chunk)

            return CrudResponseModel(
                is_success=True,
                result=UploadResponseModel(
                    fileName=f'{UploadConfig.UPLOAD_PREFIX}/{relative_path}/{filename}',
                    newFileName=filename,
                    originalFilename=file.filename,
                    url=f'{request.base_url}{UploadConfig.UPLOAD_PREFIX[1:]}/{relative_path}/{filename}',
                ),
                message='上传成功',
            )

    @staticmethod
    async def upload_oss(path: str, file_content: bytes):
        # 从环境变量中读取阿里云 OSS 的配置信息
        access_key_id = os.getenv('OSS_ACCESS_KEY_ID')
        access_key_secret = os.getenv('OSS_ACCESS_KEY_SECRET')
        bucket_name = os.getenv('OSS_BUCKET_NAME')
        endpoint = os.getenv('OSS_ENDPOINT')

        # 创建 Bucket 实例
        auth = oss2.Auth(access_key_id, access_key_secret)
        bucket = oss2.Bucket(auth, endpoint, bucket_name)
        # 将文件上传到 OSS
        try:
            bucket.put_object(path, file_content)
            logger.info(f"文件 {path} 上传成功")
        except Exception as e:
            logger.error(f"文件上传失败: {e}")
            raise e

    @staticmethod
    async def upload_oss_back_url(path: str, file_content: bytes) -> str:
        # 从环境变量中读取阿里云 OSS 的配置信息
        access_key_id = os.getenv('OSS_ACCESS_KEY_ID')
        access_key_secret = os.getenv('OSS_ACCESS_KEY_SECRET')
        bucket_name = os.getenv('OSS_BUCKET_NAME')
        endpoint = os.getenv('OSS_ENDPOINT')

        # 创建 Bucket 实例
        auth = oss2.Auth(access_key_id, access_key_secret)
        bucket = oss2.Bucket(auth, endpoint, bucket_name)

        # 创建自定义域名
        own_domain = os.getenv('OWNER_DOMAIN')
        # 将文件上传到 OSS
        try:
            headers = {
                'Content-Disposition': 'inline',  # 关键设置，允许在线预览
                'Content-Type': 'application/pdf',  # 确保PDF文件类型正确
                "x-oss-force-download": "false"
            }
            bucket.put_object(path, file_content, headers=headers)

            logger.info(f"文件 {path} 上传成功")
            # 生成文件的URL
            file_url = f"https://{own_domain}/{path}"
            return file_url
        except Exception as e:
            logger.error(f"文件上传失败: {e}")
            raise e

    @staticmethod
    async def download_oss(file_path: str) -> bytes:
        """
        从阿里云 OSS 下载文件内容为 bytes

        :param file_path: 文件在 OSS 中的路径
        :return: 文件内容 (bytes)
        """
        # 初始化 OSS 认证和 Bucket 对象

        access_key_id = os.getenv('OSS_ACCESS_KEY_ID')
        access_key_secret = os.getenv('OSS_ACCESS_KEY_SECRET')
        bucket_name = os.getenv('OSS_BUCKET_NAME')
        endpoint = os.getenv('OSS_ENDPOINT')
        # 创建 Bucket 实例
        auth = oss2.Auth(access_key_id, access_key_secret)
        bucket = oss2.Bucket(auth, endpoint, bucket_name)
        try:
            return bucket.get_object(file_path).read()
        except oss2.exceptions.NoSuchKey:
            raise FileNotFoundError(f"OSS 文件不存在，file_path: {file_path}")
        except Exception as e:
            logger.error(f"OSS 下载失败，file_path: {file_path}, error: {str(e)}")
            raise e

    @classmethod
    async def download_services(cls, background_tasks: BackgroundTasks, file_name, delete: bool):
        """
        下载下载目录文件service

        :param background_tasks: 后台任务对象
        :param file_name: 下载的文件名称
        :param delete: 是否在下载完成后删除文件
        :return: 上传结果
        """
        filepath = os.path.join(UploadConfig.DOWNLOAD_PATH, file_name)
        if '..' in file_name:
            raise ServiceException(message='文件名称不合法')
        elif not UploadUtil.check_file_exists(filepath):
            raise ServiceException(message='文件不存在')
        else:
            if delete:
                background_tasks.add_task(UploadUtil.delete_file, filepath)
            return CrudResponseModel(is_success=True, result=UploadUtil.generate_file(filepath), message='下载成功')

    @classmethod
    async def download_resource_services(cls, resource: str):
        """
        下载上传目录文件service

        :param resource: 下载的文件名称
        :return: 上传结果
        """
        filepath = os.path.join(resource.replace(UploadConfig.UPLOAD_PREFIX, UploadConfig.UPLOAD_PATH))
        filename = resource.rsplit('/', 1)[-1]
        if (
                '..' in filename
                or not UploadUtil.check_file_timestamp(filename)
                or not UploadUtil.check_file_machine(filename)
                or not UploadUtil.check_file_random_code(filename)
        ):
            raise ServiceException(message='文件名称不合法')
        elif not UploadUtil.check_file_exists(filepath):
            raise ServiceException(message='文件不存在')
        else:
            return CrudResponseModel(is_success=True, result=UploadUtil.generate_file(filepath), message='下载成功')
