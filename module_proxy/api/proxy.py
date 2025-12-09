import httpx
from fastapi import APIRouter, UploadFile
from starlette.datastructures import Headers, QueryParams

proxyApi = APIRouter(prefix='/v1')

from fastapi import Request, Response
from config.env import KnowledgeBaseConfig


async def forward_request(url: str, method: str, headers: Headers, body: bytes = None, params: QueryParams = None,files:UploadFile=None):
    timeout = httpx.Timeout(timeout=KnowledgeBaseConfig.KNOWLEDGE_BASE_TIMEOUT)
    new_header = headers.mutablecopy()
    new_header.update({"Authorization": f"Bearer {KnowledgeBaseConfig.KNOWLEDGE_BASE_TOKEN}"})
    async with httpx.AsyncClient(timeout=timeout) as client:
        if method == "GET":
            response = await client.request(
                method=method, url=KnowledgeBaseConfig.KNOWLEDGE_BASE_URL + url,
                headers=new_header, params=params
            )
        if method == "POST":
            response = await client.request(
                method=method, url=KnowledgeBaseConfig.KNOWLEDGE_BASE_URL + url,
                headers=new_header, data=body, params=params, files=files
            )
        if method =='DELETE':
            response= await client.request(
                method=method, url=KnowledgeBaseConfig.KNOWLEDGE_BASE_URL + url,
                headers=new_header, data=body, params=params, files=files
            )
        return response


@proxyApi.get("/knowledgebase/{path:path}")
async def proxy_get(path: str, request: Request):
    """
    get请求转发，已知的请求：
    获取参数配置：
        接口地址：
        http://localhost:4435/api/config
    :param path: 请求路径
    :param request: 请求参数、头信息等
    :return: 响应信息
    """

    # 请求接口，并返回响应信息
    response = await forward_request(path, "GET", request.headers, body=None, params=request.query_params)
    return Response(
        content=response.content,
        status_code=response.status_code,
        headers={k: v for k, v in response.headers.items()},
    )


@proxyApi.post("/knowledgebase/{path:path}")
async def proxy_post(path: str, request: Request):
    """
    post请求转发
    :param path:
    :param request:
    :return:
    """

    # 请求接口，并返回响应信息
    response = await forward_request(
        path, "POST", request.headers, await request.body(), params=request.query_params)
    return Response(
        content=response.content,
        status_code=response.status_code,
        headers={k: v for k, v in response.headers.items()},
    )


@proxyApi.delete("/knowledgebase/{path:path}")
async def proxy_post(path: str, request: Request, file: UploadFile = None):
    """
    post请求转发
    :param path:
    :param request:
    :param file:
    :return:
    """

    # 请求接口，并返回响应信息
    response = await forward_request(
        path, "DELETE", request.headers, await request.body(), params=request.query_params,
                                     files=file)
    return Response(
        content=response.content,
        status_code=response.status_code,
        headers={k: v for k, v in response.headers.items()},
    )