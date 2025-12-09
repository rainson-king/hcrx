import asyncio
import httpx
from typing import Optional, Dict, Any

from config.get_db import get_db
from module_app.entity.vo.app_user_vo import AppUserModel
from module_app.service.app_user_service import AppUserService
from module_tool.api.app_data_tool_api import get_un_authorization_business_info


class BusinessDataToolAPI:
    """
    通过HTTP调用 /app/appDataToolApi/businessFullCompanyInfo 路由的工具类
    """

    def __init__(self, base_url: str = "http://localhost:8000", auth_token: Optional[str] = None):
        self.base_url = base_url
        self.auth_token = auth_token

    async def get_business_full_company_info(self,
                                             companyCode: str,
                                             companyName: Optional[str] = None,
                                             financingReport: Optional[int] = None) -> Dict[str, Any]:
        """
        调用 /app/appDataToolApi/businessFullCompanyInfo 路由获取工商报告模版信息

        Args:
            companyCode: 公司统一信用代码
            companyName: 公司名称（可选）
            financingReport: 融资报告类型（可选）

        Returns:
            包含工商报告数据的字典
        """
        url = f"{self.base_url}/app/appDataToolApi/businessFullCompanyInfo"

        # 构建查询参数
        params = {
            "companyCode": companyCode
        }

        if companyName:
            params["companyName"] = companyName

        if financingReport is not None:
            params["financingReport"] = financingReport

        # 构建请求头
        headers = {}
        if self.auth_token:
            headers["Authorization"] = f"Bearer {self.auth_token}"

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(url, params=params, headers=headers)

                if response.status_code == 200:
                    return response.json()
                else:
                    return {
                        "success": False,
                        "error": f"API调用失败，状态码: {response.status_code}",
                        "detail": response.text
                    }

        except httpx.ConnectError:
            return {
                "success": False,
                "error": "无法连接到服务器，请检查服务器是否运行"
            }
        except httpx.TimeoutException:
            return {
                "success": False,
                "error": "请求超时，请稍后重试"
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"请求发生错误: {str(e)}"
            }


# 便捷函数
async def call_business_full_company_info(companyCode: str,
                                          companyName: Optional[str] = None,
                                          financingReport: Optional[int] = None,
                                          base_url: str = "http://localhost:8000",
                                          auth_token: Optional[str] = None) -> Dict[str, Any]:
    """
    便捷函数：调用工商报告模版信息接口
    """
    tool = BusinessDataToolAPI(base_url=base_url, auth_token=auth_token)
    return await tool.get_business_full_company_info(companyCode, companyName, financingReport)


# 使用示例
if __name__ == "__main__":
    async def call_route_function(self, companyCode: str,
                                  companyName: str = None,
                                  financingReport: int = None):
        """
        直接调用路由函数（需要手动处理依赖）
        """
        # 手动获取依赖
        async for db in get_db():
            # current_user = await AppUserService.get_current_app_user()
            # 创建一个模拟的用户对象
            current_user = AppUserModel(
                id="1",  # 使用实际的用户ID
                # 其他必要的用户属性
            )
            # 调用路由函数
            result = await get_un_authorization_business_info(
                companyCode=companyCode,
                companyName=companyName,
                financingReport=financingReport,
                current_user=current_user,
                query_db=db
            )
            return result


    asyncio.run(call_route_function("91131024MA7M0GX625","廊坊微勾科技有限公司","1"))
