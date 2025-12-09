import aiofiles
from fastapi import APIRouter, BackgroundTasks, Depends, Form, Query, Request, UploadFile, Path, Body
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.responses import JSONResponse
from starlette.responses import Response

from config.get_db import get_db
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.common_service import CommonService
from module_admin.service.login_service import LoginService
from module_app.entity.vo.app_file_vo import AppFileQueryModel
from module_app.entity.vo.app_user_vo import AppUserModel
from module_app.service.app_file_service import AppFileService
from module_app.service.app_user_service import AppUserService
from utils.common_util import download_file_from_url, AssertUtil, get_uuid, delete_local_file
from utils.common_util import convert_doc_to_docx
from utils.log_util import logger
from utils.response_util import ResponseUtil
import tempfile
import os
commonApi = APIRouter(prefix='/common')


@commonApi.post('/upload', summary="上传文件")
async def common_upload(
        file: UploadFile = UploadFile(...),
        query_db: AsyncSession = Depends(get_db),
        user: CurrentUserModel = Depends(LoginService.get_current_user)
):
    upload_result = await AppFileService.upload(
        query_db=query_db,
        file_name=file.filename,
        content=await file.read(),
        user_id=user.user.user_name,
        is_app=False
    )

    logger.info('上传成功')

    return ResponseUtil.success(data=upload_result)

@commonApi.post('/upload/specifyPath', summary="上传文件（指定路径）")
async def common_upload_specify_path(
        file: UploadFile = UploadFile(...),
        file_type: str = Form(..., alias="fileType",description="文件类型"),
        query_db: AsyncSession = Depends(get_db),
        user: AppUserModel = Depends(AppUserService.get_current_app_user)
):
    print(f"接收到的 file: {file!r}")  # 打印参数值，!r 显示原始类型
    if file is None or (not file.filename and (file.size is None or file.size == 0 )):
        raise ValueError("没有上传文件")

    if not file_type or (isinstance(file_type, str) and not file_type.strip()):
        raise ValueError("文件类型不能为空")
    
    upload_result = await AppFileService.upload_specify_path(
        query_db=query_db,
        file_name=file.filename,
        content=await file.read(),
        user_id=user.id,
        file_type=file_type,
        is_app=False
    )

    logger.info('上传成功（指定路径）')

    return ResponseUtil.success(data=upload_result)

@commonApi.get('/file/query', summary="查询文件")
async def query_file_model(
        query_db: AsyncSession = Depends(get_db),
        model: AppFileQueryModel = Depends(AppFileQueryModel.as_query),
        is_page: bool = Query(True, description="是否分页"),
):
    query_result = await AppFileService.query_model(query_db, model, is_page)
    return ResponseUtil.success(data=query_result)


@commonApi.get('/file/compare/{file1}/{file2}', summary="查询文件")
async def get_file_compare(
        query_db: AsyncSession = Depends(get_db),
        file1: str = Path(..., description='文件ID'),
        file2: str = Path(..., description='文件ID')
):
    return ResponseUtil.success(
        data={
            "file1": await AppFileService.get_by_id(query_db, file1),
            "file2": await AppFileService.get_by_id(query_db, file2)
        }
    )


@commonApi.post('/file/edit/{file_id}', summary="编辑文件")
async def edit_file(
        file_id: str = Path(..., description='文件ID'),
        model: dict = Body(..., description='文件内容'),
        query_db: AsyncSession = Depends(get_db),
        user: CurrentUserModel = Depends(LoginService.get_current_user_by_query_token)
):
    if "status" in model and model['status'] == 2:
        parent_file = await AppFileService.get_by_id(query_db, file_id)
        AssertUtil.true_service(parent_file, "文件不存在")
        file_url = model['url']
        """
        主流程：下载 → 上传 → 删除
        """
        # 创建临时目录
        with tempfile.TemporaryDirectory() as tmpdir:
            filename = get_uuid()
            local_file_path = os.path.join(tmpdir, filename)

            logger.info(f"开始下载文件: {file_url} → {local_file_path}")
            if not await download_file_from_url(file_url, local_file_path):
                logger.error("下载失败")

            await AppFileService.upload(
                query_db=query_db,
                file_name=parent_file.file_name,
                content=open(local_file_path, 'rb').read(),
                user_id=str(user.user.user_id),
                is_app=False
            )
            logger.info(f"文件上传成功")
            await delete_local_file(local_file_path)

    logger.info(f"文件变更通知:{file_id},model:{model},user:{user.user.user_id}")
    return JSONResponse(content={"error": 0})
'''
文件变更通知:
8f65374e0e1711f0b852acde48001122,
{'key': 'c41bb13dfcfa35ba00a6', 'status': 2, 'url': 'https://of.dev.22ies.com:33064/cache/files/data/c41bb13dfcfa35ba00a6_7017/output.docx/output.docx?md5=NSX-OylBYZZU8r6cU9rMmA&expires=1748247038&shardkey=c41bb13dfcfa35ba00a6&filename=output.docx', 'changesurl': 'https://of.dev.22ies.com:33064/cache/files/data/c41bb13dfcfa35ba00a6_7017/changes.zip/changes.zip?md5=03qysOCEHNwyr5P2YpW_iA&expires=1748247038&shardkey=c41bb13dfcfa35ba00a6&filename=changes.zip', 'history': {'serverVersion': '8.3.3', 'changes': [{'documentSha256': 'bdbc1a84e8e0e3188c9f7f3318f0c1b2378d1437ed7e85430cde9c74450f1813', 'created': '2025-05-26 07:55:13', 'user': {'id': '1', 'name': 'admin'}}]}, 'users': ['1'], 'actions': [{'type': 0, 'userid': '1'}], 'lastsave': '2025-05-26T07:55:13.000Z', 'notmodified': False, 'filetype': 'docx'}
'''

@commonApi.get('/file/get/{file_id}', summary="获取单个文件")
async def get_file_model(
        query_db: AsyncSession = Depends(get_db),
        file_id: str = Path(..., description='文件ID')
):
    return ResponseUtil.success(data=await AppFileService.get_by_id(query_db=query_db, file_id=file_id))


@commonApi.get('/download')
async def common_download(
        request: Request,
        background_tasks: BackgroundTasks,
        file_name: str = Query(alias='fileName'),
        delete: bool = Query(),
):
    download_result = await CommonService.download_services(background_tasks, file_name, delete)
    logger.info(download_result.message)

    return ResponseUtil.streaming(data=download_result.result)


@commonApi.get('/download/resource')
async def common_download_resource(request: Request, resource: str = Query()):
    download_resource_result = await CommonService.download_resource_services(resource)
    logger.info(download_resource_result.message)
    return ResponseUtil.streaming(data=download_resource_result.result)


@commonApi.post('/convert/doc-to-docx', summary="转换 DOC 到 DOCX")
async def convert_doc_2_docx(
        file: UploadFile = UploadFile(...)
):
    import os
    import tempfile
    input_path = os.path.join(tempfile.gettempdir(), file.filename)
    output_path = os.path.splitext(input_path)[0] + ".docx"
    async with aiofiles.open(input_path, "wb") as f:
        await f.write(file.file.read())
        convert_doc_to_docx(input_path, output_path)
        with open(output_path, "rb") as f:
            docx_bytes = f.read()
        headers = {
            "Content-Disposition": "attachment; filename=converted.docx"
        }
        os.remove(output_path)
        return Response(
            content=docx_bytes,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers=headers,
        )
