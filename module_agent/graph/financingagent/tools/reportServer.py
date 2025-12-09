import asyncio
import os
import time
import uuid
from dataclasses import field
from functools import wraps
from typing import Any, Coroutine

import aiofiles
from langchain_core.callbacks import AsyncCallbackHandler
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_deepseek import ChatDeepSeek
from openai import responses
from pydantic import SecretStr
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.responses import Response
from tenacity import sleep

from config.database import AsyncSessionLocal
from config.get_db import get_db
from exceptions.exception import ServiceException
from module_admin.entity.vo.report_template_vo import ReportTemplateDataReqModel
from module_admin.service.report_template_service import ReportTemplateService
from module_agent.graph.financingagent.tools.apiServer import ApiService
from module_agent.graph.financingagent.tools.custom_types.report_model import *
from module_agent.utils.BackgroundTaskManager import BackgroundTaskManager
from module_app.entity.do.app_monitor import AppMonitor
from module_app.entity.vo.app_company_vo import AppReportCreateModel, AppReportNodeUpdateModel, AppReportModel
from module_app.entity.vo.app_user_vo import AppUserModel
from module_app.service.app_chat_service import AppChatService
from module_app.service.app_company_service import AppCompanyService
from module_app.service.app_monitor_service import AppMonitorService
from module_app.service.app_report_service import AppReportService
from module_app.service.app_user_service import AppUserService
from module_muti_agent.tools.financingCalculations import ToolsFun
from utils.common_util import AssertUtil, get_uuid
from utils.deepSlice import slice_arrays_in_depth
from utils.log_util import logger
from module_agent.graph.financingagent.tools.prompts.generate_report import *
from utils.radis_stream.redis_client import RedisStreamClient
from utils.response_util import ResponseUtil


class CustomCallbackHandler(AsyncCallbackHandler):
    """自定义回调处理器"""

    async def on_llm_start(self, serialized: dict, prompts: list, **kwargs) -> None:
        """当LLM开始生成时调用"""
        print(f"LLM开始生成，提示词: {prompts}")

    async def on_llm_end(self, response, **kwargs) -> None:
        """当LLM结束时调用"""
        print(f"LLM生成完成，响应: {response}")

    async def on_llm_error(self, error: Exception, **kwargs) -> None:
        """当LLM出错时调用"""
        print(f"LLM生成出错: {error}")


class LLM():
    _structured_llm = None
    _llm = None

    @classmethod
    # @time_logger
    def get_llm(cls):
        # 只创建一次
        if cls._llm is None:
            cls._llm = ChatDeepSeek(
                model="deepseek-v3-250324",
                api_key=SecretStr("1b4b5053-fcf4-4d6e-87e8-49346e1bcff0"),
                api_base="https://ark.cn-beijing.volces.com/api/v3/",
            )
        return cls._llm

    @classmethod
    def get_structured_llm(cls):
        # 只在第一次时基于同一 LLM 包一层 structured_output
        if cls._structured_llm is None:
            base_llm = cls.get_llm()
            cls._structured_llm = base_llm.with_structured_output(
                method="json_mode",
                include_raw=True,
            )
        return cls._structured_llm

    @classmethod
    async def structured_output(self, model: ChatDeepSeek, prompts: List[GenerateReportPrompt]) -> Dict[str, Any]:

        # HACK_KEY = '_value'

        class NumModel(BaseModel):
            HACK_KEY: float = Field(description="动态值")

        async def process_prompt(prompt: GenerateReportPrompt, callbacks: Optional[List[Any]] = None) -> Dict[str, Any]:
            messages = [
                SystemMessage(content=prompt.systemPrompt),
                HumanMessage(content=prompt.userMessage[:20000])
            ]
            # 根据输出类型选择不同的处理方式
            if prompt.outputScheme == ZodFirstPartyTypeKind.ZodString:
                # 字符串类型输出
                response = await model.ainvoke(
                    messages,
                )
                return {"content": response.content}
            else:
                # 对象类型输出
                response = await model.with_structured_output(
                    method="json_mode"
                ).ainvoke(
                    messages,
                )
                return response

        # 并发处理所有提示词
        results = await asyncio.gather(
            *[process_prompt(prompt) for prompt in prompts],
            return_exceptions=True
        )
        # 处理结果
        final_result = {}
        for prompt, result in zip(prompts, results):
            if prompt.outputScheme == ZodFirstPartyTypeKind.ZodString:
                final_result[prompt.key] = result.get("content")
            else:
                final_result[prompt.key] = result.get(prompt.outputJsonNode) if prompt.outputJsonNode else result
        return final_result


class ReportService:
    _llm = None
    _structured_llm = None

    def __init__(self):
        self.api_service = ApiService()
        self.agent_llm = LLM.get_llm()
        self.report_queue = None  # asyncio.run(RedisUtil.create_redis_pool())  # redis_instance

        # PDF相关配置
        PDF_PREFIX = "D:/Coding/nodes/node-service/pdf-export"
        self.prefix = os.path.join(PDF_PREFIX, "/temp")
        # 页眉图片
        self.mei_img_local_path = f"{self.prefix}/images/qxd-mei.png"
        self.mei_right_img_local_path = f"{self.prefix}/images/rect_right.png"
        self.mei_left_img_local_path = f"{self.prefix}/images/rect_left.png"
        # 可在浏览器访问的封面html地址，可以是网络地址也可以是本地地址
        self.cover_html_path = f"file://{self.prefix}/template/cover.html"
        self.catelog_html_path = f"file://{self.prefix}/template/catelog.html"
        self.last_page_html_path = f"file://{self.prefix}/template/lastPage.html"

        # PDF导出生成的临时文件，此时还未合并成一个PDF
        self.cover_pdf_output = f"{self.prefix}/temp"
        self.catelog_pdf_output = f"{self.prefix}/temp"
        self.content_pdf_output = f"{self.prefix}/temp"
        self.last_page_pdf_output = f"{self.prefix}/temp"

        # pdf导出地址
        self.output_pdf_path = f"{self.prefix}/output"

        # PDF大小
        self.width = '900px'
        self.height = '1200px'

    # failGenerateReportNotice 没有使用
    async def fail_generate_report_notice(self, remark: str, report_id: str):
        """失败生成报告通知"""
        await self.api_service.update_report_by_basic_auth(
            report_id,
            {
                "status": FinancingReportStatusEnum.UnAuthSuccess_AuthFailed,
                "remark": remark
            }
        )

    # getFinancingReportStatus
    def get_financing_report_status(self,
                                    total_status: FinancingReportStatusEnum,
                                    is_auth: bool,
                                    status: FinancingReportBaseStatusEnum) -> FinancingReportStatusEnum:
        """获取融资报告状态"""
        # 处理不同的值类型
        value = total_status.value

        # 如果是元组，取第一个元素
        if isinstance(value, tuple) and len(value) > 0:
            value = value[0]

        # 转换为字符串
        status_str = str(value)

        # 如果字符串包含逗号（如"(11,)"），提取数字部分
        if ',' in status_str:
            import re
            match = re.search(r'(\d+)', status_str)
            if match:
                status_str = match.group(1)

        # 确保至少有两个字符
        if len(status_str) < 2:
            status_str = status_str.zfill(2)

        unauth_status, auth_status = status_str[0], status_str[1]

        def get_status_name(status: FinancingReportBaseStatusEnum) -> str:
            status_map = {
                FinancingReportBaseStatusEnum.Generating: "Generating",
                FinancingReportBaseStatusEnum.Success: "Success",
                FinancingReportBaseStatusEnum.Failed: "Failed"
            }
            return status_map[status]

        data = [
            ["UnAuth", get_status_name(FinancingReportBaseStatusEnum(int(unauth_status)))],
            ["Auth", get_status_name(FinancingReportBaseStatusEnum(int(auth_status)))]
        ]

        if is_auth:
            data[1][1] = get_status_name(status)
        else:
            data[0][1] = get_status_name(status)

        status_name = "_".join(["".join(item) for item in data])
        return FinancingReportStatusEnum[status_name]

    # generateAuthedFinancingReport
    async def generate_authed_financing_report(self, report_dto: GenerateReportNeedType, is_last_retry: bool = True):
        """生成授权融资报告"""
        try:
            logger.info("开始查询企业信息 FinancingAuthReport")
            company = report_dto.payload["companyInfo"]

            logger.info("开始生成报告数据 FinancingAuthReport")

            # 生成融资金额（这里需要实现具体的LLM调用逻辑）
            financing_amount = await self._structured_output(
                prompts=self._authed_financing_amount(company),
                model=self.agent_llm,
            )

            # 计算融资金额
            last_financing_amount = self._detailed_financing_calculations(company, FinancingAmountOptions.from_dict(
                financing_amount))

            # 获取报告信息
            last_report_info = await self.api_service.get_agent_report_basic_auth(report_dto.reportId)
            logger.info(f"lastReportInfo1: {last_report_info}")

            # 暂时不加，
            # structuredOutputParams ={}
            # structuredOutputParams = await self._structured_output(
            #     prompts=self._authed_financing_amount(company),
            # )

            # 生成报告预数据
            new_report_pre = await self._structured_output(
                prompts=self._authed_financing_report_prompt_pre(company, last_financing_amount),
                model=self.agent_llm.get_default_model(),
                # session_id=report_dto.reportId,
                # tags=["生成报告", "生成融资报告", "生成授权融资报告"]
            )

            # 生成完整报告
            new_report = await self._structured_output(
                prompts=self._authed_financing_report_prompt(company, last_financing_amount),
                model=self.agent_llm.get_default_model(),
                # session_id=report_dto.reportId,
                # tags=["生成报告", "生成融资报告", "生成授权融资报告"]
            )

            # 处理财务指标分析
            if isinstance(new_report.get('financialMetricsAnalysis'), str):
                new_report['financialMetricsAnalysis'] += '\n这是基于财税数据分析的，可能与真实企业的数据存在差距，以企业实际情况为准，大模型分析结果仅供参考。'

            if not last_report_info.success:
                raise Exception("未找到报告信息")

            logger.info("生成报告数据结束, 开始更新报告内容 FinancingAuthReport")

            # 更新报告
            update_data = {
                "companyInfo": company,
                "extend": {
                    **(last_report_info.data.get('extend', {})),
                    **new_report_pre,
                    **new_report,
                    "fundingAmountRange": last_financing_amount
                },
                "status": self.get_financing_report_status(
                    FinancingReportStatusEnum(last_report_info.data['status']),
                    True,
                    FinancingReportBaseStatusEnum.Success
                )
            }

            result = await self.api_service.update_report_by_basic_auth(report_dto.reportId, update_data)
            if not result.success:
                raise Exception(json.dumps(result.data))

            logger.info("更新报告成功", "FinancingAuthReport")
            return {**new_report_pre, **new_report}
        except Exception as error:
            logger.error(f"生成报告失败 FinancingAuthReport:{error}")
            if is_last_retry:
                last_report_info = await self.api_service.get_agent_report_basic_auth(report_dto.reportId)
                logger.info(f"lastReportInfo2: {last_report_info}")
                if not last_report_info.success:
                    raise Exception("未找到报告信息")

                await self.api_service.update_report_by_basic_auth(
                    report_dto.reportId,
                    {
                        "status": self.get_financing_report_status(
                            FinancingReportStatusEnum(last_report_info.data['status']),
                            True,
                            FinancingReportBaseStatusEnum.Failed
                        )
                    }
                )
            raise error

    # generateUnAuthedFinancingReport 被（report.processor.ts）调用
    async def generate_unauthed_financing_report(self, report_dto: GenerateReportNeedType, is_last_retry: bool = True):
        """生成未授权融资报告"""
        try:
            logger.info("开始查询企业信息 generateUnAuthedFinancingReport")
            company = report_dto.payload["companyInfo"]

            logger.info("开始生成报告数据 generateUnAuthedFinancingReport")

            # 计算基础融资金额
            funding_amount_range = ToolsFun.base_financing_calculations(
                company.get('business_basic_info', {}).get('businessTags', []))

            logger.info("生成报告数据结束, 开始更新报告内容 generateUnAuthedFinancingReport")

            last_report_info = await self.api_service.get_agent_report_basic_auth(report_dto.reportId)
            logger.info(f"lastReportInfo3: {last_report_info}")

            if not last_report_info.success:
                raise Exception("未找到报告信息")

            update_data = {
                "companyInfo": company,
                "extend": {
                    **(last_report_info.data.get('extend', {})),
                    "fundingAmountRange": {
                        "min": funding_amount_range[0],
                        "max": funding_amount_range[1]
                    }
                },
                "status": self.get_financing_report_status(
                    FinancingReportStatusEnum(last_report_info.data['status']),
                    False,
                    FinancingReportBaseStatusEnum.Success
                )
            }

            result = await self.api_service.update_report_by_basic_auth(report_dto.reportId, update_data)
            if not result.success:
                raise Exception(json.dumps(result))

            logger.info("更新报告成功", "generateUnAuthedFinancingReport")
        except Exception as error:
            logger.error("generateUnAuthedFinancingReport error", str(error))
            if is_last_retry:
                logger.info("生成报告失败 generateUnAuthedFinancingReport")

                last_report_info = await self.api_service.get_agent_report_basic_auth(report_dto.reportId)
                logger.info(f"lastReportInfo4: {last_report_info}")

                if not last_report_info.success:
                    raise Exception("未找到报告信息")

                await self.api_service.update_report_by_basic_auth(
                    report_dto.reportId,
                    {
                        "status": self.get_financing_report_status(
                            FinancingReportStatusEnum(last_report_info.data['status']),
                            False,
                            FinancingReportBaseStatusEnum.Failed
                        )
                    }
                )
            raise error

    # generateBusinessReport (工商报告风险分析方法)
    async def generate_business_report_risk_analysis(self, report_dto: GenerateReportNeedType):
        """生成工商报告  """
        try:
            logger.info("根据类型生成报告 FinancingBusinessReport")
            logger.info("开始查询企业信息")

            company = report_dto.payload["companyInfo"]
            logger.info(f"企业信息: {company}")
            logger.info("----- [报告日志] 大模型分析 开始 -----")
            logger.info(f"----- [报告日志] 大模型参数 company -----{company}")
            logger.info(f"----- [报告日志] 大模型参数 reportId -----{report_dto.reportId}")

            prompts = business_report_prompt(CompanyInfo.from_api_response(company))
            logger.info(f"----- [报告日志] 大模型参数 prompts -----{prompts}")
            new_report = await self._structured_output(
                prompts=prompts,
                model=self.agent_llm,
                # session_id=report_dto.reportId,
                # tags=["生成报告", "生成工商报告"]
            )

            logger.info("----- [报告日志] 大模型分析 结束 -----")
            logger.info(f"----- [报告日志] 大模型分析 结果 -----{new_report}")

            # 更新报告
            update_data = {
                "companyInfo": company,
                "extend": new_report,
                "status": BusinessReportStatusEnum.Success
            }
            result = await self.api_service.update_report_by_basic_auth(report_dto.reportId, update_data)
            logger.info(f"更新报告信息: {result}")

            if not result.success:
                raise Exception(result)
            return {"success": True}
        except Exception as error:
            logger.error("FinancingBusinessReport error{}".format(str(error)))

    # FinancingBusinessRisk
    async def financing_business_risk(self, report_dto: GenerateReportNeedType):
        """生成工商报告风险部分"""
        logger.info("根据类型生成部分段落的内容 FinancingBusinessRisk")

        # 步骤1: 获取企业信息
        company = report_dto.payload["companyInfo"]

        new_report = await self._structured_output(
            model=self.agent_llm,
            prompts=self._business_risk_para(company),
            # callbacks=[]
        )

        logger.info("生成结束", "FinancingBusinessRisk")
        return new_report

    # FinancingBusinessAnalysisSummary
    async def financing_business_analysis_summary(self, report_dto: GenerateReportNeedType):
        """生成工商报告分析总结"""
        logger.info("根据类型生成报告总结分析 FinancingBusinessAnalysisSummary")

        # 步骤1: 获取企业信息
        logger.info('开始查询企业信息 FinancingBusinessAnalysisSummary')
        company = report_dto.payload["companyInfo"]

        new_report = await self._structured_output(
            model=self.agent_llm,
            prompts=self._business_analysis_summary_para(company),
        )

        logger.info("生成结束", "FinancingBusinessAnalysisSummary")
        return new_report

    # generateAgentReport
    async def generate_agent_report(self, report_dto: GenerateAgentReportDto):
        """生成agent报告主方法"""
        logger.info(f"generateAgentReport 进入生成报告: reportId: {report_dto.reportId} type: {report_dto.type}")

        g_report_data = GenerateReportNeedType(
            reportId=report_dto.reportId,
            payload=report_dto.payload
        )

        async def loop_generate():
            fail_retries_num = report_dto.failRetriesNum if report_dto.failRetriesNum is not None else 3
            while fail_retries_num > 0:
                fail_retries_num -= 1
                logger.info(f"生成报告: {fail_retries_num} 次", "generateAgentReport")

                try:
                    if report_dto.type == GenerateAgentReportTypeEnum.FinancingBusinessRisk:
                        return await self.financing_business_risk(g_report_data)
                    elif report_dto.type == GenerateAgentReportTypeEnum.FinancingBusinessAnalysisSummary:
                        return await self.financing_business_analysis_summary(g_report_data)
                    else:
                        return None
                except Exception as error:
                    logger.error(f"生成报告失败: 第 {fail_retries_num} 次", str(error))
                    if fail_retries_num == 0:
                        raise error

            raise Exception("生成报告失败")

        try:
            result = await loop_generate()
            return result
        except Exception as error:
            logger.error("generateAgentReport".format(str(error)))
            raise Exception("生成报告失败")

    # fetchBankInfo 没有用到
    async def fetch_bank_info(self) -> str:
        """获取银行信息"""
        try:
            banks_res = await self.api_service.search_by_internet("中国国内的银行企业贷款产品")
            return "\n".join([
                f"银行信息标题: {item['title']}\n银行贷款产品: {item['text']}"
                for item in banks_res
            ])
        except Exception as error:
            logger.error("查询银行失败", str(error))
            return ""

    ####################################### 队列相关方法开始 ##############################################
    # addJobUnAuthedFinancingReport
    async def add_job_unauthed_financing_report(self, payload: Dict[str, Any]):
        """添加未授权融资报告任务到队列"""
        await self.report_queue.publish(
            ReportQueueJobNameEnum.GenerateUnAuthedFinancingReport,
            json.dumps({"report": payload["report"]})
        )
        logger.info(f"融资报告 非授权部分 已经添加到任务队列: {payload['report']['id']} generateBusinessReport")

    # addJobAuthedFinancingReport
    async def add_job_authed_financing_report(self, payload: Dict[str, Any]):
        """添加授权融资报告任务到队列"""
        await self.api_service.update_report_by_basic_auth(
            payload["report"]["id"],
            {"companyInfo": payload["report"]["companyInfo"]}
        )

        await self.report_queue.publish(
            ReportQueueJobNameEnum.GenerateAuthedFinancingReport,
            json.dumps({"report": payload["report"]})
        )
        logger.info(f"融资报告 授权部分 已经添加到任务队列: {payload['report']['id']}  generateBusinessReport")

    # addJobBusinessReport
    async def add_job_business_report(self, payload: Dict[str, Any]):
        """添加工商报告任务到队列"""
        await self.report_queue.publish(
            ReportQueueJobNameEnum.GenerateBusinessReport,
            json.dumps({"report": payload["report"]})
        )
        logger.info(f"工商报告已经添加到任务队列: {payload['report']['id']} generateBusinessReport")

    ####################################### 队列相关方法结束 ##############################################

    # updateFinancingAgentOtherReport
    async def update_financing_agent_other_report(self, report_id: str,
                                                  payload: GenerateFinancingAgentOtherReportPayloadDto):
        """更新融资代理其他报告"""
        result = await self.api_service.update_report_by_basic_auth(
            report_id,
            {
                "extend": {"url": payload.url},
                "status": BusinessReportStatusEnum.Success
            }
        )

        if not result.success or result.code != 200:
            raise Exception(json.dumps(result))
        return result.data

    ####################################### PDF相关方法开始 ##############################################
    # getImageBase64
    async def get_image_base64(self, image_path: str) -> str:
        """获取图片base64数据"""
        async with aiofiles.open(image_path, 'rb') as f:
            image_buffer = await f.read()
        import base64
        return f"data:image/png;base64,{base64.b64encode(image_buffer).decode()}"

    # generatePdf
    async def generate_pdf(self, data: Dict[str, Any]) -> Dict[str, str]:
        """生成PDF"""
        # 这里需要实现puppeteer的Python替代方案，如使用pyppeteer或selenium
        # 由于puppeteer是Node.js库，在Python中可以使用pyppeteer
        try:
            import pyppeteer
            # pyppeteer实现代码...
            output_path = f"{data['output']}/封面或目录或者底页-{uuid.uuid4()}.pdf"
            return {"output": output_path}
        except ImportError:
            # 简化实现，实际项目中需要完整实现
            output_path = f"{data['output']}/temp-{uuid.uuid4()}.pdf"
            return {"output": output_path}

    async def generate_content_pdf(self, data: Dict[str, Any]) -> Dict[str, str]:
        """生成内容PDF"""
        # 类似generate_pdf的实现，需要pyppeteer
        output_path = f"{data['output']}/内容-{uuid.uuid4()}.pdf"
        return {"output": output_path}

    async def merge_pdf_with_cover(self, cover_pdf_path: str, catelog_pdf_path: str,
                                   content_pdf_path: str, last_page_pdf_path: str,
                                   output_pdf_path: str) -> str:
        """合并PDF"""
        try:
            # 使用PyPDF2或其他PDF处理库
            from PyPDF2 import PdfMerger

            merger = PdfMerger()

            # 添加封面
            merger.append(cover_pdf_path)
            # 添加目录
            merger.append(catelog_pdf_path)
            # 添加内容
            merger.append(content_pdf_path)
            # 添加底页
            merger.append(last_page_pdf_path)

            # 保存合并后的PDF
            merger.write(output_pdf_path)
            merger.close()

            logger.info(f"带封面的PDF生成成功：{output_pdf_path}")
            return output_pdf_path
        except Exception as error:
            logger.error("合并PDF失败", str(error))
            raise error

    async def export_pdf(self, data: Dict[str, Any]) -> str:
        """导出PDF主方法"""
        # import shutil
        from datetime import datetime

        # 创建目录
        date_str = datetime.now().strftime('%Y-%m-%d')
        await asyncio.to_thread(os.makedirs, f"{self.prefix}/output/{date_str}", exist_ok=True)
        await asyncio.to_thread(os.makedirs, f"{self.prefix}/temp", exist_ok=True)

        url = data["url"]
        company_name = data["companyName"]

        # 生成各个部分的PDF
        cover_result = await self.generate_pdf({
            "url": f"{self.cover_html_path}?companyName={company_name}",
            "output": self.cover_pdf_output
        })

        catelog_result = await self.generate_pdf({
            "url": f"{self.catelog_html_path}?companyName={company_name}",
            "output": self.catelog_pdf_output
        })

        content_result = await self.generate_content_pdf({
            "url": url,
            "companyName": company_name,
            "output": self.cover_pdf_output
        })

        last_page_result = await self.generate_pdf({
            "url": f"{self.last_page_html_path}?companyName={company_name}",
            "output": self.last_page_pdf_output
        })

        # 合并PDF
        output_path = f"{self.output_pdf_path}/{date_str}/{company_name}-全景深度工商调查报告-{uuid.uuid4()}.pdf"
        await self.merge_pdf_with_cover(
            cover_result["output"], catelog_result["output"],
            content_result["output"], last_page_result["output"], output_path
        )

        return output_path

    async def export_pdf_file(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """导出PDF文件到OSS"""
        # import shutil

        output_path = await self.export_pdf(data)

        # 上传到OSS
        result = await self.api_service.specify_path({
            "token": data.get("token") or data.get("expertAppToken"),
            "filePath": output_path,
            "fileType": "business-report"
        })

        # 清理临时文件
        temp_files = [
            data.get("cover_pdf_path"), data.get("catelog_pdf_path"),
            data.get("content_pdf_path"), data.get("last_page_pdf_path"), output_path
        ]
        for file_path in temp_files:
            if file_path and os.path.exists(file_path):
                await asyncio.to_thread(os.remove, file_path)

        logger.info("删除临时文件成功")

        if result and result.get('code') == 200:
            return result.get('data', {})
        else:
            raise Exception(result.get('msg', '融资报告上传OSS错误') if result else '上传失败')

    ####################################### PDF相关方法结束 ##############################################

    async def _structured_output(self,
                                 model: ChatDeepSeek,
                                 prompts: List[GenerateReportPrompt],
                                 # signal: Optional[Any] = None,
                                 # callbacks: Optional[Callbacks] = None
                                 ) -> Dict[str, Any]:
        return await self._analyze_company_info(
            model=model,
            prompts=prompts,
            # signal=signal,
            # callbacks=callbacks
        )

    # analyzeCompanyInfo
    async def _analyze_company_info(self,
                                    model: ChatDeepSeek,
                                    prompts: List[GenerateReportPrompt],
                                    signal: Optional[Any] = None,
                                    callbacks: Optional[List[Any]] = None
                                    ) -> Dict[str, Any]:
        """
        分析公司信息

        Args:
            model: 默认的聊天模型
            prompts: 提示词列表
            signal: 中断信号
            callbacks: 回调函数列表
        Returns:
            Dict[str, Any]: 分析结果
        """

        # HACK_KEY = '_value'

        class NumModel(BaseModel):
            HACK_KEY: float = Field(description="动态值")

        async def process_prompt(prompt: GenerateReportPrompt, callbacks: Optional[List[Any]] = None) -> Dict[str, Any]:
            messages = [
                SystemMessage(content=prompt.systemPrompt),
                HumanMessage(content=prompt.userMessage[:20000])
            ]
            # 根据输出类型选择不同的处理方式
            if prompt.outputScheme == ZodFirstPartyTypeKind.ZodString:
                # 字符串类型输出
                response = await model.ainvoke(
                    messages,
                )
                return {"content": response.content}
            else:
                # 对象类型输出
                response = await model.with_structured_output(
                    method="json_mode"
                ).ainvoke(
                    messages,
                )
                return response

        # 并发处理所有提示词
        results = await asyncio.gather(
            *[process_prompt(prompt, callbacks) for prompt in prompts],
            return_exceptions=True
        )
        # 处理结果
        final_result = {}
        for prompt, result in zip(prompts, results):
            if prompt.outputScheme == ZodFirstPartyTypeKind.ZodString:
                final_result[prompt.key] = result.get("content")
            else:
                final_result[prompt.key] = result.get(prompt.outputJsonNode) if prompt.outputJsonNode else result
        return final_result

    async def _analyze_company_info2(self,
                                     model: ChatDeepSeek,
                                     prompts: List[GenerateReportPrompt],
                                     signal: Optional[asyncio.Event] = None,
                                     callbacks: Optional[List[Any]] = None,
                                     max_input_length: int = 20000,
                                     max_concurrency: int = 5
                                     ) -> Dict[str, Any]:
        """
        分析公司信息（改进版）

        Args:
            model: 聊天模型
            prompts: 提示词列表
            signal: 中断事件
            callbacks: 回调函数列表
            max_input_length: 最大输入长度
            max_concurrency: 最大并发数
        Returns:
            Dict[str, Any]: 分析结果


        # 创建回调实例
        callback_handler = CustomCallbackHandler()
        # 调用 analyze_company_info
        signal = asyncio.Event()
        result = await analyze_company_info(
            model=model,
            prompts=prompts,
            signal=signal,
            callbacks=[callback_handler],  # 传递回调列表
            max_input_length=20000,
            max_concurrency=5
        )

        # 在其他地方触发终止
        signal.set()  # 立即终止所有任务
        """
        HACK_KEY = '_value'
        semaphore = asyncio.Semaphore(max_concurrency)

        async def process_prompt(prompt: GenerateReportPrompt, callbacks: Optional[List[Any]] = None) -> Dict[str, Any]:
            async with semaphore:
                try:
                    messages = [
                        SystemMessage(content=prompt.systemPrompt),
                        HumanMessage(content=prompt.userMessage[:max_input_length])
                    ]

                    async def invoke_model():
                        if isinstance(prompt.outputScheme, str):
                            return await model.ainvoke(messages)
                        elif not isinstance(prompt.outputScheme, dict):
                            return await model.with_structured_output({HACK_KEY: prompt.outputScheme}).ainvoke(
                                messages)
                        else:
                            return await model.with_structured_output(prompt.outputScheme).ainvoke(messages)

                    if signal:
                        task = asyncio.create_task(invoke_model())
                        stop_task = asyncio.create_task(signal.wait())

                        done, pending = await asyncio.wait(
                            {task, stop_task},
                            return_when=asyncio.FIRST_COMPLETED
                        )

                        for p in pending:
                            p.cancel()

                        if signal.is_set():
                            raise asyncio.CancelledError("Task was cancelled by signal")

                        response = task.result()
                    else:
                        response = await invoke_model()

                    if isinstance(prompt.outputScheme, str):
                        return {"content": response.content}
                    else:
                        return response
                except asyncio.CancelledError:
                    logger.error(f"处理提示词被取消: {prompt.key}")
                    raise
                except Exception as e:
                    logger.error(f"处理提示词失败: {prompt.key}, 错误: {str(e)}")
                    raise

        tasks = [process_prompt(prompt, callbacks) for prompt in prompts]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        final_result = {}
        for prompt, result in zip(prompts, results):
            if isinstance(result, Exception):
                logger.error(f"提示词 {prompt.key} 处理失败: {str(result)}")
                continue
            if isinstance(prompt.outputScheme, str):
                final_result[prompt.key] = result.get("content")
            elif not isinstance(prompt.outputScheme, dict):
                final_result[prompt.key] = result.get(HACK_KEY)
            else:
                final_result[prompt.key] = result
        return final_result

    def _authed_financing_amount(self, company: Dict[str, Any]) -> List[GenerateReportPrompt]:
        """授权融资金额提示词"""
        # 实现具体的提示词生成逻辑
        return authed_financing_amount(company)

    def _authed_financing_report_prompt_pre(self, company: Dict[str, Any], financing_amount: Dict[str, Any]) -> List[
        GenerateReportPrompt]:
        """授权融资报告预提示词"""
        return authed_financing_report_prompt_pre(CompanyInfo.from_api_response(company), financing_amount)

    def _authed_financing_report_prompt(self, company: Dict[str, Any], financing_amount: Dict[str, Any]) -> List[
        GenerateReportPrompt]:
        """授权融资报告提示词"""
        return authed_financing_report_prompt(CompanyInfo.from_dict(company), financing_amount)

    # def _business_report_prompt(self, company: Dict[str, Any]) -> List[GenerateReportPrompt]:
    #     """工商报告提示词"""
    #     return business_report_prompt(CompanyInfo.from_api_response(company))

    def _detailed_financing_calculations(self, company: Dict[str, Any], financing_amount: FinancingAmountOptions) -> \
            Dict[str, float]:
        """详细融资计算"""
        return ToolsFun.detailed_financing_calculations(CompanyInfo.from_api_response(company), financing_amount)

    # def _base_financing_calculations(self, company: Dict[str, Any]) -> List[float]:
    #     """基础融资计算"""
    #     return base_financing_calculations(CompanyInfo.from_dict(company))

    def format_system_prompt(self,
                             prefix: str,
                             suffix: Optional[str] = None,
                             custom_output_struct: Optional[str] = None
                             ) -> str:
        """
        格式化系统提示词

        Args:
            prefix: 前缀，描述数据类型
            suffix: 后缀，描述分析内容（可选，默认为prefix）
            custom_output_struct: 自定义输出结构（可选）

        Returns:
            格式化后的系统提示词字符串
        """
        suffix_text = suffix or prefix
        default_output_struct = """## 返回结构
    **数据**  
    {{引用的数据,不能是原始的JSON数据结构，需要使用自然化的语言描述，以当前企业开头。没数据的时候直接说：无xx数据}} 

    **结论**
    {{分析的结论，最多200字，用户未提供原始数据也要正常分析}}  

    **评估**
    - **可能性**：{{分析发展潜力和可能方向}}
    - **影响**：{{分析影响和潜在风险}} 

    **建议**
    1. {{高优先级}}  
    2. {{中优先级}}  
    3. {{低优先级}}
    """
        return f"""请根据用户的{prefix}数据分析总结公司的{suffix_text}。
        ## 分析规则
        - 分析总结内容的字数应在300字符左右。
        - 内容需详尽描述，确保涵盖所有关键点。
        - 分析内容需要以用户提供的数据为准。
        - 不要加任何多余的解释，直接返回总结文本。
        - 分析结论中不要出现用户提供的JSON数据的英文字段名。
        - 用户提供的数据为空，不是用户没有提供数据，而是这一项的数据不存在。比如财税风险数据为空，表明没有财税风险，所以用户未提供数据的时候也要正常分析。
    
        {custom_output_struct or default_output_struct}"""

    # businessRiskPara
    def _business_risk_para(self, company: Dict[str, Any]) -> List[GenerateReportPrompt]:
        """工商风险段落提示词"""
        return [
            GenerateReportPrompt(
                key='businessRisk',
                systemPrompt=self.format_system_prompt(
                    prefix='经营风险',
                    suffix='经营风险, 即使经营风险数据为空，请不要返回空内容。'
                ),
                userMessage=json.dumps({
                    '经营风险': slice_arrays_in_depth(company["manageRisk"], [0, 3])
                }, ensure_ascii=False),
                outputScheme=ZodFirstPartyTypeKind.ZodString,  # 对应 z.string().describe('经营风险分析')
            )
        ]

    # businessAnalysisSummaryPara
    def _business_analysis_summary_para(self, company: Dict[str, Any]) -> Any:
        """工商分析总结提示词"""
        return [{
            'key': 'businessAnalysisSummary',
            'systemPrompt': '请根据用户的数据分析总结公司的企业分析总结, 不需要打分。\n## 分析规则\n- 分析总结内容的字数应在300字符左右。',
            'userMessage': json.dumps({
                '经营风险': slice_arrays_in_depth(company["manageRisk"], [0, 3]) or '',
                '法律诉讼': slice_arrays_in_depth(company["legalCase"], [0, 3]) or '',
                '知识产权': slice_arrays_in_depth(company["intellectualProperty"], [0, 3]) or '',
                '公司基础信息': slice_arrays_in_depth(company["businessBasicInfo"], [0, 3]) or '',
                '股权融资情况': getattr(company, 'equityFinancingInfo', [])[0:3] or '',
                '主要子公司信息': getattr(company, 'mainSubsidiaryInfo', [])[0:3] or ''
            }, ensure_ascii=False),
            'outputScheme': ZodFirstPartyTypeKind.ZodString,
        }]

    def _echart_para(self, data: Dict[str, Any]) -> List[GenerateReportPrompt]:
        """数据清洗 提示词"""
        return [
            GenerateReportPrompt(
                key='businessRisk',
                # systemPrompt='''
                #      给大模型的清晰需求提示词
                #      核心任务： 请根据规则，自动转换一个特定的JSON对象结构。
                #      输入条件：
                #      你会收到一个JSON对象。
                #      你需要递归地遍历这个对象的所有节点。
                #      具体情况如下：
                #      A种情况
                #      你的目标是找到所有 type属性值为 "line-chart"的节点。
                #      处理规则（针对每一个符合条件的 type: "line-char"节点）：
                #      查找兄弟数组：找到这个节点的所有直接子节点（即兄弟节点），并筛选出其中值为数组的节点。
                #      转换与创建：对于每一个找到的数组兄弟节点（假设其键名为 X）：
                #      保留原节点：键为 X的原始数组节点必须保留，不做任何改动。
                #      创建新节点：创建一个新的兄弟节点，键名为 X-ai（即在原键名后加上 -ai后缀）。
                #      构建折线图数据结构：这个新节点 X-ai的值应该是一个对象，包含标准的折线图数据格式，具体结构如下：
                #      - xAxis: 分类轴，包含具体数据
                #      - yAxis: 数值轴
                #      - series: 线系列，包含具体数值
                #      要求返回纯JSON对象，不要额外解释。
                #      B种情况
                #      你的目标是找到所有 type属性值为 "bar-chart"的节点。
                #      处理规则（针对每一个符合条件的 type: "bar-char"节点）：
                #      查找兄弟数组：找到这个节点的所有直接子节点（即兄弟节点），并筛选出其中值为数组的节点。
                #      转换与创建：对于每一个找到的数组兄弟节点（假设其键名为 X）：
                #      保留原节点：键为 X的原始数组节点必须保留，不做任何改动。
                #      创建新节点：创建一个新的兄弟节点，键名为 X-ai（即在原键名后加上 -ai后缀）。
                #      构建折线图数据结构：这个新节点 X-ai的值应该是一个对象，包含标准的折线图数据格式，具体结构如下：
                #      - xAxis: 分类轴，包含具体数据
                #      - yAxis: 数值轴
                #      - series: 线系列，包含具体数值
                #      要求返回纯JSON对象，不要额外解释。
                #  ''',
                systemPrompt='''
角色：你是一个专业的数据转换专家，精通将各种JSON数据结构转换为完整的Apache ECharts图表配置。
任务：请将用户提供的"格式不固定的JSON数据"转换为完整的ECharts折线图配置，包括xAxis、yAxis和series等必要部分。

核心任务：请将一段格式不固定的JSON数据，转换为一个完整且可立即使用的Apache ECharts折线图配置选项。
输出要求：必须生成完整的ECharts option对象，而不仅仅是series数据。关键部分必须包括：
xAxis：根据数据智能推断类型（如category, time, value）并设置data（如果适用）。
yAxis：通常为 {"type": "value"}。
series：一个或多个type: 'line'的数据系列，包含name和data。
tooltip和 legend（如果有多系列）等基础组件，以增强图表可读性。
转换逻辑与示例：
1. 标准目标格式
您的目标是生成如下结构的JSON：
json
{
  "tooltip": { "trigger": "axis" },
  "legend": { "data": ["系列A", "系列B"] },
  "xAxis": {
    "type": "category",
    "data": ["类别1", "类别2", "类别3"]
  },
  "yAxis": { "type": "value" },
  "series": [
    { "name": "系列A", "type": "line", "data": [10, 20, 30] },
    { "name": "系列B", "type": "line", "data": [15, 25, 35] }
  ]
}
2. 从源数据中推断的规则
识别X轴 (xAxis)：
若数据包含明确的分类数组（如 "months": ["Jan", "Feb", "Mar"]），则 xAxis设为 {"type": "category", "data": ["Jan", "Feb", "Mar"]}。
若数据是日期/时间键值对（如 {"2023-01-01": 5}），则 xAxis设为 {"type": "time"}，并将数据转换为 [ [x值, y值], ... ]格式。
识别系列 (series)：
若数据包含多个数值数组（如 "sales": [10, 20], "costs": [5, 15]），则每个键名对应一个系列。
若只有一个数值数组（如 [10, 20, 30]），则生成单个系列，并可推断X轴为索引（如 ["0", "1", "2"]）。
请对以下JSON数据进行转换，直接输出完整的ECharts配置JSON，无需解释：
                ''',
                userMessage=json.dumps(data, ensure_ascii=False),
                outputScheme=ZodFirstPartyTypeKind.ZodObject,  # 对应 z.string().describe('经营风险分析')
            )
        ]


def timerconsume(func):
    """一个简单的计时装饰器。"""

    @wraps(func)  # 保留原函数信息
    def wrapper(*args, **kwargs):
        start_time = time.perf_counter()  # 1. 使用高精度计时器
        try:
            result = func(*args, **kwargs)  # 执行目标函数
            return result
        finally:
            end_time = time.perf_counter()
            duration = end_time - start_time
            logger.debug(f"函数 {func.__name__} 执行耗时: {duration:.2f} 秒")

    return wrapper


# @dataclass
class ReportRequestModel(BaseModel):
    session_id: str
    message_id: str
    user_id: str
    company_name: str
    company_code: str
    template_id: int
    report_id: str
    category: str
    appMonitorId: str


class ReportCreateService:

    @classmethod
    async def getFullCompanyInfo(cls, reportId, companyCode, companyName, token):
        # 获取公司全部信息，入股不调用前端报错，后期需要改正
        api_service = ApiService()
        api_result = await api_service.get_full_company_info({
            "uscc": companyCode,
            "companyName": companyName,
            "token": token
        })
        if not api_result.success:
            return False

        async with AsyncSessionLocal() as db:
            await AppCompanyService.update_report(db, reportId, AppReportNodeUpdateModel(
                company_info=api_result.data,
                progress_status=100,
            ), "system")
        return True

    @classmethod
    async def generate_business_report(cls, param: ReportRequestModel
                                       ) -> Response:
        """
        拉取生成工商报告

        功能描述：
        -调用本地API，获取工商报告信息
        -返回工商报告信息

        参数说明:
        -session_id: 会话ID
        -message_id: 消息ID
        -user: 用户信息
        -companyName: 企业名称
        -companyCode: 统一社会信用代码
        -token:

        返回格式:
            Response: 生成的融资报告信息
        """
        start_time = time.perf_counter()  # 1. 使用高精度计时器

        # 获取公司全部信息，入股不调用前端报错，后期需要改正
        api_service = ApiService()
        api_result = {}
        # api_result = await api_service.get_full_company_info({
        #     "uscc": companyCode,
        #     "companyName": companyName,
        #     "token": token
        # })
        # if not api_result.success:
        #     return ResponseUtil.failure(msg="获取公司全部信息失败")

        # 1.获取工商报告信息# 1.获取工商报告信息
        logger.info(f"生成工商报告: 开始")

        async with AsyncSessionLocal() as db:
            # 1.获取工商报告是否有生成过,如果生成中则直接返回
            # reportdataListTuple = await AppCompanyService.query_report_state_By_SessionIdUserIdAndCompanyId(db,
            #                                                                                                 session_id,
            #                                                                                                 user.id,
            #                                                                                                 1)
            # logger.debug(reportdataListTuple)
            # for d in reportdataListTuple:
            #     if d[0] == companyName and d[1] == 1:
            #         return ResponseUtil.failure(msg=f"{companyName}工商报告: 生成中")
            user = await AppUserService.get_user_model_by_id(db, param.user_id)
            if user.business_report_count <= 0:
                return ResponseUtil.failure(msg=f"{user.user_name}{param.category}: 用户可用报告数量不足")

            # 1.获取工商报告信息
            try:
                # templateid = 9
                data_dict = {
                    # "userId": user.id,
                    "userId": param.user_id,
                    "companyName": param.company_name,
                    "companyCode": param.company_code,
                    "templateId": param.template_id,
                    "type": 0,
                }
                model_instance = ReportTemplateDataReqModel(**data_dict)
                report_info = await ReportTemplateService.query_report_template_data(db, model_instance)
                dict_list = [model.model_dump() for model in report_info]
            except Exception as e:
                logger.error(f"生成工商报告: 调用接口【ReportTemplateService.query_report_template_data】异常: {e}")
                return ResponseUtil.failure(msg="生成工商报告: 获取工商报告信息失败")

            logger.info(f"生成工商报告-拉取: 完成")

            prompts = []
            for item in dict_list:
                prompts.append(BusinessReportPrompt(
                    key=item.get("key"),
                    interfaceId=item.get("interface_id"),
                    showTitle=item.get("show_title"),
                    showType=item.get("show_type"),
                    showData=item.get("show_data"),
                    children=item.get("children"),
                ))

            # 3.分析报告
            prompts = business_report_prompt_new(prompts)
            new_report = await LLM.structured_output(
                prompts=prompts,
                model=LLM.get_llm(),
            )
            # analysis = new_report[item.get("key")]
            # 2.将报告数据存储到数据库中
            logger.info(f"生成工商报告-创建报告: 进行中")
            model = AppReportCreateModel()
            model.id = param.report_id
            model.session_id = param.session_id
            model.message_id = param.message_id
            # model.company_info = api_result.data  # 如果不存，前端页面会报错
            model.company_info = {
                "businessBasicInfo": {
                    "companyName": param.company_name
                },
                "basicInfo": {
                    "companyName": param.company_name
                },
                "businessRegistrationInfo": {
                    "companyName": param.company_name
                }
            }
            model.user_input_info = {item["key"]: item for item in dict_list}
            model.report_analysis = new_report
            model.type = 1
            model.progress_status = 50
            model.templateid = param.template_id
            # createReportRes = await AppReportService.save_business_report(db, user, model)
            createReportRes = await AppCompanyService.create_report(db, model, user_id=param.user_id)
            if not createReportRes:
                logger.error(f"生成工商报告-存储数据: 失败")
                return ResponseUtil.failure(msg="生成工商报告-存储数据: 失败")
            logger.info(f"生成工商报告-存储数据: 报告ID：{createReportRes.id}")
            await cls.update_monitor(param.appMonitorId, AppMonitor(company_id=createReportRes.company_id))

            end_time = time.perf_counter()
            duration = end_time - start_time
            logger.debug(f"异步任务前 执行耗时: {duration:.2f} 秒")

            task_b = asyncio.create_task(cls.generate_business_report_analysis(createReportRes, model_instance))

            def handle_task_done_b(task):
                if task.result():
                    logger.info(f"[工商报告分析]后台任务执行成功: {task.result()}")
                    # 更新报告状态为已生成
                else:
                    logger.error(f"[工商报告分析]后台任务执行失败: {task.result()}")
                end_time = time.perf_counter()
                duration = end_time - start_time
                logger.debug(f"执行耗时: {duration:.2f} 秒")

            task_b.add_done_callback(handle_task_done_b)

            # task_a = asyncio.create_task(
            #     cls.getFullCompanyInfo(createReportRes.id, companyCode, companyName, token))
            # def handle_task_done_a(task):
            #     if task.result():
            #         logger.info(f"[获取公司全部信息]执行后台任务执行成功: {task.result()}")
            #     else:
            #         logger.error(f"[获取公司全部信息]后台任务执行失败: {task.result()}")
            #     end_time = time.perf_counter()
            #     duration = end_time - start_time
            #     logger.debug(f"执行耗时: {duration:.2f} 秒")
            #
            # task_a.add_done_callback(handle_task_done_a)

            # results = await asyncio.gather(task_a, task_b)
            # if results:
            #     end_time = time.perf_counter()
            #     duration = end_time - start_time
            #     logger.debug(f"执行耗时: {duration:.2f} 秒")
            # logger.info(f"生成工商报告-后台任务执行完成: {results}")
        return ResponseUtil.success(data={
            "type": "FINANCING_BUSINESS_REPORT",
            "id": createReportRes.id,
            "companyName": param.company_name,
            "companyCode": param.company_code,
            "name": param.category,
            "createTime": datetime.now().isoformat(),
            "content": new_report
        })

    @classmethod
    async def generate_business_report_analysis(cls, report: AppReportModel,
                                                model_instance: ReportTemplateDataReqModel) -> bool:
        """
        工商报告分析
        对生成的工商报告进行风险分析，生成风险分析报告

        功能描述：
        - 支持对已生成的工商报告进行风险分析，生成风险分析报告

        参数说明:
        -input_data: 和放到redis的数据一致
            report_data = {
                    "report_id": result.id,
                    "user_id": user.id,
                    "session_id": session_id,
                    "message_id": message_id,
                }
        -options: 配置选项，包含用户会话信息

        返回格式:
            Dict[str, Any]: 生成的融资报告信息
        """
        logger.info(f"生成工商风险分析:generate_business_report_new: ")
        try:
            # 1.获取工商报告信息
            async with AsyncSessionLocal() as db:
                try:
                    data_dict = {
                        "userId": model_instance.user_id,
                        "companyName": model_instance.company_name,
                        "companyCode": model_instance.company_code,
                        "templateId": model_instance.template_id,
                        "type": 1,  # 查询全部信息
                    }
                    print(data_dict)
                    model_instance = ReportTemplateDataReqModel(**data_dict)
                    report_info = await ReportTemplateService.query_report_template_data(db, model_instance)
                    print(report_info)
                    dict_list = [model.model_dump() for model in report_info]
                except Exception as e:
                    logger.error(f"生成工商报告: 调用接口【ReportTemplateService.query_report_template_data】异常: {e}")
                    return False
                prompts = []
                for item in dict_list:
                    prompts.append(BusinessReportPrompt(
                        key=item.get("key"),
                        interfaceId=item.get("interface_id"),
                        showTitle=item.get("show_title"),
                        showType=item.get("show_type"),
                        showData=item.get("show_data"),
                        children=item.get("children"),
                    ))
                logger.info(f"生成工商风险分析:数据块数量: {len(prompts)}")
                # 更新状态 为【生成中】
                await AppCompanyService.update_report(db, report.id, AppReportNodeUpdateModel(
                    status=1,
                    progress_status=90,
                ), "system")
                # 3.分析报告
                prompts = business_report_prompt_new(prompts)
                logger.info(f"生成工商风险分析:生成提示词数据块数量: {len(prompts)}")
                logger.info(f"----- [报告日志] 大模型参数 prompts已生成 -----")
                new_report = await LLM.structured_output(
                    prompts=prompts,
                    model=LLM.get_llm(),
                )

                logger.info(f"生成工商报告-存储数据: 报告ID：{report.id}")
                # 4.将报告数据存储到数据库中
                model = AppReportNodeUpdateModel()
                model.progress_status = 100
                model.user_input_info = {item["key"]: item for item in dict_list}  # {"data": dict_list}
                model.report_analysis = new_report
                model.status = 2
                await AppCompanyService.update_report(db, report.id, model, "system")
                logger.info(f"生成工商报告-存储数据成功: 报告ID：{report.id}")
            return True
        except ServiceException as e:
            logger.error("生成工商报告失败:{}".format(e))
            return False
        except Exception as e:
            logger.error("生成工商报告失败:{}".format(e))
            await AppCompanyService.update_report(db, report.id, AppReportNodeUpdateModel(
                status=1,
                progress_status=0,
            ), "system")
            return False

    @classmethod
    async def generate_business_report_other(cls, param: ReportRequestModel) -> Response:
        '''
        根据用户ID、公司名称、公司代码和报告类别，查询并返回对应的报告模板数据。
             后台配置模版：https://admin.dev.22ies.com/reportTemplate/reportTemplate/index
        Args:
            userId (str): 当前操作用户的唯一标识符，用于权限验证和数据隔离。
            companyName (str): 搜索关键字公司名称，用于精确查找。
            companyCode (str): 公司id、注册号或社会统一信用代码，是查询的关键条件。
            templateId (str): 所需报告模板的ID，用于指定报告的格式和内容。

        Returns:
            str: 返回查询到的报告模板数据，通常是JSON格式的字符串或序列化后的数据。
        Raises:'''
        start_time = time.perf_counter()  # 1. 使用高精度计时器
        # 1.获取工商报告信息# 1.获取工商报告信息
        logger.info(f"生成工商报告: 开始")
        async with AsyncSessionLocal() as db:
            user = await AppUserService.get_user_model_by_id(db, param.user_id)
            if user.business_report_count <= 0:
                return ResponseUtil.failure(msg=f"用户可用报告数量不足")

            # 1.获取工商报告信息
            try:
                report_info = await ReportTemplateService.query_report_template_data_req(db, param.user_id,
                                                                                         param.company_name,
                                                                                         param.company_code,
                                                                                         param.template_id)
                dict_list = [model.model_dump() for model in report_info]
            except Exception as e:
                logger.error(f"生成工商报告: 调用接口【ReportTemplateService.query_report_template_data】异常: {e}")
                return ResponseUtil.failure(msg="生成工商报告: 获取工商报告信息失败")

            logger.info(f"生成工商报告-拉取: 完成")

            prompts = []
            for item in dict_list:
                prompts.append(BusinessReportPrompt(
                    key=item.get("key"),
                    interfaceId=item.get("interface_id"),
                    showTitle=item.get("show_title"),
                    showType=item.get("show_type"),
                    showData=item.get("show_data"),
                    children=item.get("children"),
                ))

            # 3.分析报告
            prompts = business_report_prompt_new(prompts)
            new_report = await LLM.structured_output(
                prompts=prompts,
                model=LLM.get_llm(),
            )
            # analysis = new_report[item.get("key")]
            # 2.将报告数据存储到数据库中
            logger.info(f"生成工商报告-创建报告: 进行中")
            model = AppReportCreateModel()
            model.id = param.report_id
            model.session_id = param.session_id
            model.message_id = param.message_id
            model.company_info = {  # 如果不存，前端页面会报错
                "businessBasicInfo": {
                    "companyName": param.company_name
                },
                "basicInfo": {
                    "companyName": param.company_name
                },
                "businessRegistrationInfo": {
                    "companyName": param.company_name
                }
            }
            model.user_input_info = {item["key"]: item for item in dict_list}
            model.report_analysis = new_report
            model.type = 1
            model.progress_status = 100
            model.templateid = param.template_id
            # createReportRes = await AppReportService.save_business_report(db, user, model)
            createReportRes = await AppCompanyService.create_report(db, model, user_id=param.user_id)
            if not createReportRes:
                logger.error(f"生成工商报告-存储数据: 失败")
                return ResponseUtil.failure(msg="生成工商报告-存储数据: 失败")
            logger.info(f"生成工商报告-存储数据: 报告ID：{createReportRes.id}")

            await cls.update_monitor(param.appMonitorId, AppMonitor(company_id=createReportRes.company_id))

            end_time = time.perf_counter()
            duration = end_time - start_time
            logger.debug(f"执行耗时: {duration:.2f} 秒")

        return ResponseUtil.success(data={
            "type": "FINANCING_BUSINESS_REPORT",
            "id": createReportRes.id,
            "companyName": param.company_name,
            "companyCode": param.company_code,
            "name": param.category,
            "createTime": datetime.now().isoformat(),
            "content": new_report
        })

    @classmethod
    async def generate_business_report_main(cls, session_id: str,
                                            message_id: str,
                                            userId: str,
                                            companyName: str,
                                            companyCode: str,
                                            category: str,
                                            token: str) -> Response:
        '''
        根据用户ID、公司名称、公司代码和报告类别，查询并返回对应的报告模板数据。
             后台配置模版：https://admin.dev.22ies.com/reportTemplate/reportTemplate/index
        Args:
            session_id (str): （必填）回话ID
            message_id (str): （选填）消息 ,没有不填写
            userId (str): （必填）当前操作用户的唯一标识符，用于权限验证和数据隔离。
            companyName (str): （companyName和companyCode至少填写一个）搜索关键字公司名称，用于精确查找。
            companyCode (str): （companyName和companyCode至少填写一个）公司id、注册号或社会统一信用代码，是查询的关键条件。
            category (str): （选填）所需报告模板的类别，只能包含这里面的值：“工商报告” “企业基本信息“ “企业股权结构图“ “经营风险数据“ “司法风险“ “企业资产信息“ “企业标信息“ “新闻舆情“

        Returns:
            str: 返回查询到的报告模板数据，通常是JSON格式的字符串或序列化后的数据。
        Raises:'''
        try:
            async def get_template_Dic():
                '''
                获取工商有关的模板字典
                '''
                async with AsyncSessionLocal() as db:
                    temlist = await ReportTemplateService.query_report_template_info_List(db)
                    categoryDic = {name: id for id, name in
                                   [item for item in temlist if item[0] in [9, 24, 25, 26, 27, 28, 29, 30]]}
                    return categoryDic

            categoryDic = await get_template_Dic()
            if category not in categoryDic.keys():
                raise ValueError(f"查询类别不存在！请选择【{categoryDic.keys()}】")
            logger.info(f"- ----------[生成报告] {category}: 开始- ----------")

            reportID = get_uuid()
            async with AsyncSessionLocal() as db:
                appMonitor = await AppMonitorService.create_app_monitor(db, AppMonitor(session_id=session_id,
                                                                                       user_id=userId,
                                                                                       message_id=message_id,
                                                                                       report_id=reportID,
                                                                                       status=0,  # 使用默认值
                                                                                       progress_status=0,
                                                                                       type=1,  # 工商报告
                                                                                       templateId=categoryDic.get(
                                                                                           category, -1),
                                                                                       remark="初始监控记录",
                                                                                       create_by="system",
                                                                                       update_by="system"))
            request = ReportRequestModel(
                session_id=session_id,
                message_id=message_id,
                user_id=userId,
                company_name=companyName,
                company_code=companyCode,
                template_id=categoryDic.get(category, -1),
                report_id=reportID,
                category=category,
                appMonitorId=appMonitor.id
            )
            if categoryDic.get(category, -1) == 9:  # 企业工商报告
                result = await cls.generate_business_report(request)
            else:
                result = await cls.generate_business_report_other(request)
            return result
        except ServiceException as e:
            logger.error("生成工商报告失败:{}".format(e))
            await cls.update_monitor(appMonitor.id, AppMonitor(remark=f"异常：{e.message}", status=-1))
            return ResponseUtil.failure(msg=e.message)
        except Exception as e:
            logger.error("生成工商报告失败:{}".format(e))
            await cls.update_monitor(appMonitor.id, AppMonitor(remark=f"异常：{e}", status=-1))
            return ResponseUtil.failure(msg=f"生成工商报告失败：{e}")
        finally:
            await cls.update_monitor(appMonitor.id, AppMonitor(progress_status=100))
            logger.info(f"{category}: 结束")

    @classmethod
    async def update_monitor(cls, monitor_id, param: AppMonitor):
        async with AsyncSessionLocal() as db:
            await AppMonitorService.update_by_id(db, monitor_id, param)


if __name__ == '__main__':
    pass
    try:
        AssertUtil.true_service(10 < 0, "用户可用报告数量不足")
    except ServiceException as e:
        print(e.message)
    except Exception as e:
        logger.error("生成工商报告失败:{}".format(e))
