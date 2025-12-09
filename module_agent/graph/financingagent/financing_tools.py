import logging
import asyncio
from datetime import datetime
from typing import Optional, Dict, Tuple

from langchain_core.runnables import RunnableConfig
from langchain_core.tools import tool
from langgraph.config import get_stream_writer

from module_agent.config.configuration import ConfigurationAgent
from module_agent.graph.financingagent.financing_type import GenerateAgentReportTypeEnum
from module_agent.graph.financingagent.tools.apiServer import ApiService
from module_agent.graph.financingagent.tools.custom_types.report_model import FinancingReportStatusEnum, \
    BusinessReportStatusEnum
from module_agent.graph.financingagent.tools.financing_reports import FinancingOtherReport
from module_agent.graph.financingagent.tools.financing_tools_server import *
from module_agent.graph.financingagent.tools.reportServer import ReportService, GenerateAgentReportDto
from module_agent.graph.financingagent.tools.types_model import *
from module_muti_agent.tools.financingCalculations import ToolsFun


class AgentFinancingTool:
    logger = None
    SELECT_COMPANY_BY_FINANCING_REPORT_TIP = '您好，您先绑定一下需要生成融资报告的企业吧！'
    SELECT_COMPANY_BY_BUSINESS_REPORT_TIP = '您好，您先绑定一下需要生成工商报告的企业吧！'

    def __init__(self):
        self.logger = logging
        self.api_service = ApiService()
        self.report_service = ReportService()

    # isNoneCount
    def _is_none_count(self, count: Optional[int]) -> bool:
        '''
        判断是否已经没有次数了
        '''
        if count is None:
            return True
        return count < 1

    # GET_RECHARGE_RESPONSE
    def _get_recharge_response(self, report_type: AgentReportTypeEnum = AgentReportTypeEnum.FINANCING_REPORT,
                               message: str = '企业报告') -> AgentFinancingToolResponse:
        return get_tool_build_in_response(AgentFinancingToolResponse(
            type=AgentToolResponseTypeEnum.NEED_HUMAN,
            data={
                "is_await": True,
                "type": AgentFinancingInterruptTypeEnum.RECHARGE,
                "payload": {
                    "message": f"您好，您{message}生成次数已经用完，请充值后使用。",
                    "type": report_type.value
                }
            }
        ))

    # GET_IS_CONTINUE_RESPONSE
    def _get_is_continue_response(self,
                                  payload: AgentFinancingInterruptAutoContinueCompanyPayload) -> AgentFinancingToolResponse:
        return get_tool_build_in_response(AgentFinancingToolResponse(
            type=AgentToolResponseTypeEnum.NEED_HUMAN,
            data={
                "type": AgentFinancingInterruptTypeEnum.IS_AUTO_CONTINUE,
                "payload": payload.model_dump(),
                "isAwait": True
            }
        ))

    # REPLACE_COMPANY_RESPONSE
    def _replace_company_response(self,
                                  # 方法参数：公司替换请求的负载数据
                                  payload: AgentFinancingInterruptReplaceCompanyPayload) -> AgentFinancingToolResponse:
        # 返回一个需要人工处理的工具响应
        # 使用get_tool_build_in_response函数构建响应对象
        return get_tool_build_in_response(AgentFinancingToolResponse(
            # 设置响应类型为需要人工处理
            type=AgentToolResponseTypeEnum.NEED_HUMAN,
            # 设置响应数据
            data={
                # 设置中断类型为公司替换
                "type": AgentFinancingInterruptTypeEnum.REPLACE_COMPANY,
                # 将请求负载数据转换为字典格式
                "payload": payload.model_dump(),
                # 设置为等待状态
                "isAwait": True
            }
        ))

    # letUserSelectCompanyResponse
    def let_user_select_company_response(self,
                                         message: str = '您好，您先绑定一下企业吧！') -> AgentFinancingToolResponse:
        return get_tool_build_in_response(AgentFinancingToolResponse(
            type=AgentToolResponseTypeEnum.NEED_HUMAN,
            data={
                "is_await": True,
                "type": AgentFinancingInterruptTypeEnum.SELECT_COMPANY,
                "payload": {"message": message}
            }
        ))

    # getFullCompanyInfo
    async def _get_full_company_info(self, caller_name: str,
                                     options: RunnableConfig,
                                     format_func: Callable) -> CompanyInfo | Any:
        '''
        const companyInfo = await this.getFullCompanyInfo(
            'getCompanyInfo',
            options,
            (companyInfo) => pick(companyInfo, ['businessBasicInfo']),
          )
        '''
        logging.info(f"{caller_name} 开始调用,入参：{options}")
        # config = Configuration.from_runnable_config(options)
        # config = options["configurable"]
        config = ConfigurationAgent.from_runnable_config(options)
        if not config.uscc:
            return self.let_user_select_company_response()
        try:
            result = await self.api_service.get_full_company_info({
                'companyName': config.companyName,
                'uscc': config.uscc,
                'financing_report': 0,
                'token': config.userToken
            })

            if not result.success:
                self.logger.error(f"{caller_name} 调用失败：{result}", )
                raise Exception("获取公司信息失败")
            self.logger.error(f"{caller_name} 调用成功：{result}", )

            # return CompanyInfo.from_json(result['data'])[node]
            return format_func(result.data)
        except Exception as e:
            self.logger.error(f"{caller_name} 调用异常", e)
            raise e

    @tool('FGCI', description='获取企业相关信息')
    async def get_company_info(self, input_data: Dict, options: RunnableConfig):
        """
       获取企业相关信息

       Args:
           input_data: 输入参数字典，包含要获取的信息类型列表
           options: 配置选项，包含用户会话信息

       Returns:
           Dict[str, Any]: 返回企业相关信息
       """
        types = input_data.get('types', [])
        if types:
            thinking = "、".join([t for t in types if t])
            self.send_message(get_thinking_payload({"message": f"正在获取 {thinking} 等信息……"}))

        def format_company_info(company_info):
            # 简化实现，实际需要根据types过滤字段
            return {key: company_info.get(key) for key in types if key in company_info}

        return await self._get_full_company_info("get_company_info", options, format_company_info)

    @tool("FGEFR", description="获取自己生成的融资报告(融资可行性分析报告)内容")
    async def get_finance_report(self, input_data: Dict[str, Any],
                                 options: RunnableConfig) -> Any:
        """
        获取自己生成的融资报告(融资可行性分析报告)内容

        Args:
            input_data: 输入数据（本工具不需要输入参数）
            options: 配置选项，包含用户会话信息

        Returns:
            Any: 融资报告内容或错误响应
        """
        try:
            # 记录开始日志
            self.logger.info(f'调用工具getFinanceReport:{options}')
            # config = options["configurable"]
            config = ConfigurationAgent.from_runnable_config(options)
            # 检查是否已绑定企业
            if not config.uscc:
                self.logger.info('用户未绑定企业，提示绑定')
                return self.let_user_select_company_response(self.SELECT_COMPANY_BY_FINANCING_REPORT_TIP)

            # 检查报告ID是否存在
            if not config.reportId:
                self.logger.error('调用工具:{}{}{}', 'getFinanceReport', options, '报告ID不存在')
                raise ValueError('报告ID不存在')

            # 发送思考消息 - 开始获取报告
            self.send_message(get_thinking_payload({"message": "正在获取报告信息……"}))
            # 调用API获取报告
            # report_request = GetAgentReportRequest(
            #     reportId=config.reportId,
            #     token=config.userToken
            # )
            response = await self.api_service.get_agent_report(
                {"reportId": config.reportId,
                 "token": config.userToken
                 })

            self.send_message(get_thinking_payload({"message": "已获取到报告信息……"}))
            # 检查API响应是否成功
            if not response.success:
                self.logger.error(f"API调用失败 getFinanceReport 获取报告失败: {response.message}")
                raise Exception(f"获取报告失败: {response.message}")

            # 记录成功日志
            self.logger.info('调用工具成功getFinanceReport')

            # 简化公司信息并返回
            company_info = response.data['data']['companyInfo']
            simplified_info = simplify_company_info_used_by_generate_financing_report(company_info)
            return simplified_info
        except ValueError as ve:
            # 业务逻辑错误（如报告ID不存在）
            self.logger.error('业务逻辑错误', 'getFinanceReport', str(ve))
            return {
                "error": "BUSINESS_ERROR",
                "message": str(ve),
                "details": "请检查报告ID是否正确"
            }
        except Exception as e:
            # 其他错误
            self.logger.error(
                '调用工具失败', 'getFinanceReport',
                f'获取融资报告失败: {str(e)}'
            )
            return {
                "error": "SYSTEM_ERROR",
                "message": "获取融资报告时发生系统错误",
                "details": str(e)
            }

    @tool("FGEBR", description="获取自己生成的工商报告(工商报告)内容")
    async def get_business_report(self, input_data: Dict[str, Any],
                                  options: RunnableConfig) -> Dict[str, Any]:
        """
        获取自己生成的工商报告(工商报告)内容

        Args:
            input_data: 输入数据（本工具不需要输入参数）
            options: 配置选项，包含用户会话信息

        Returns:
            Dict: 工商报告内容
        """
        try:
            # 发送思考消息
            self.send_message(get_thinking_payload({"message": "正在获取工商报告信息……"}))

            # 记录日志
            self.logger.info('调用工具getBusinessReport')

            # 获取公司信息（只获取工商基本信息）
            def _pick_business_basic_info(company_info: Dict[str, Any]) -> Dict[str, Any]:
                """提取公司基本信息"""
                return {
                    "businessBasicInfo": company_info.get("businessBasicInfo", {})
                }

            company_info = await self._get_full_company_info('getCompanyInfo', options,
                                                             format_func=lambda info: _pick_business_basic_info(info))

            if company_info is None:
                return {"error": "未绑定企业，无法获取工商报告"}

            self.send_message(get_thinking_payload({"message": "已获取工商报告信息……"}))
            # 简化公司信息并返回工商基本信息
            simplified_info = simplify_company_info(company_info)
            return simplified_info
        except Exception as e:
            self.logger.error(
                '调用工具', 'getBusinessReport', f'获取工商报告失败: {str(e)}')
            # 返回错误信息
            return {
                "error": "获取工商报告失败",
                "message": str(e),
                "details": "请检查企业绑定状态或联系管理员"
            }

    @tool("FGFR", description="生成融资报告")
    async def generate_financing_report(self, input_data: Dict, options: RunnableConfig):
        """
        生成融资报告

        Args:
            input_data: 输入参数字典，包含企业信息
            options: 配置选项，包含用户会话信息

        Returns:
            Dict[str, Any]: 生成的融资报告信息
        """
        try:
            # config = options["configurable"]
            config = ConfigurationAgent.from_runnable_config(options)
            if not config.uscc:
                return self.let_user_select_company_response(message=self.SELECT_COMPANY_BY_FINANCING_REPORT_TIP)

            # 检查是否已有报告的逻辑
            has_info = config.hasInfo
            if has_info.get('has_financing_report'):
                company_name = input_data.get('companyName')
                is_replace_company = input_data.get('isReplaceCompany', False)

                if (company_name and company_name != config.companyName) or is_replace_company:
                    return self._replace_company_response(
                        AgentFinancingInterruptReplaceCompanyPayload(
                            referenceMessage=input_data.get('message', ''),
                            companyName='' if company_name == config.companyName else company_name or ''
                        ))
                elif not input_data.get('isContinue'):
                    return self._get_is_continue_response(AgentFinancingInterruptAutoContinueCompanyPayload(
                        message=f"您是否继续查询 **{config.companyName}** 企业的融资可行性报告吗?",
                        referenceMessage=input_data.get('message', ''),
                        companyName=input_data.get('companyName', '')
                    ))

            self.send_message(get_thinking_payload({"message": "生成报告前我正在做一些准备工作，请稍后..."}))
            if self._is_none_count(config.userInfo.get('report_count')):
                return self._get_recharge_response()

            self.send_message(get_thinking_payload({"message": "正在查询您的企业信息，请稍后..."}))
            # 获取公司信息
            company_info_res = await self.api_service.get_full_company_info({
                'companyName': config.companyName,
                'uscc': config.uscc,
                'financing_report': 0,
                'token': config.userToken
            })
            if not company_info_res.success:
                raise Exception("获取公司信息失败")

            # 风险检查
            company_data = company_info_res.data
            risk_conditions = [
                company_data.manageRisk.get('illegalListCount', 0) > 0,
                bool(company_data.manageRisk.get('illegalList')),
                bool(company_data.legalCase.get('zhixingList')),
                company_data.legalCase.get('zhixingCount', 0) > 0,
                bool(company_data.legalCase.get('dishonestList')),
                company_data.legalCase.get('dishonestCount', 0) > 0
            ]

            if any(risk_conditions):
                raise Exception(
                    "您的企业经过大模型数据抓取分析评估存在非常大的融资风险，建议点击转人工对接华城瑞讯的企服人员。")

            companyInfo = company_info_res.data

            # 创建报告
            createReportRes = await self.api_service.create_report_api({
                'companyInfo': companyInfo,
                'extend': {},
                'sessionId': config.thread_id,
                'type': CreateReportTypeEnum.Financing.value,
                'status': FinancingReportStatusEnum.UnAuthGenerating_AuthGenerating.value[0]
            }, config.userToken)

            self.send_message(
                get_thinking_payload({"message": "我已查询到您的企业信息，开始生成融资报告，请耐心等待..."}))
            self.logger.info("调用工具 generateAsyncFinancingReport 开始生成融资报告")
            authed = company_info_res.data.auth_status == CompanyInfoAuthStatusEnum.AUTHED

            reportId = createReportRes.data.get('data', {}).get('id')
            if not reportId:
                self.logger.info(f"融资报告生成失败，{createReportRes.data}")
                return "报告生成失败"

            # 异步处理报告生成 await this.reportService.addJobUnAuthedFinancingReport({
            await self.report_service.add_job_unauthed_financing_report({
                'report': createReportRes.data
            })

            self.send_message(get_thinking_payload({"message": "我已查询到您的企业信息，开始生成融资报告，请稍后..."}))
            # 获取Session，如果成功在更新session void this.apiService.getAgentSession
            session = await self.api_service.get_agent_session(
                {"sessionId": config.thread_id, "token": config.userToken})
            if session.success:
                newSession = session.data  # .get_data_dict().get("data", {})
                newSession.info.userRelated.report_id = reportId
                newSession.info.hasInfo.hasFinancingReport = True
                success = await self.api_service.update_agent_session(newSession, config.thread_id)
                if success:
                    self.logger.info("session[{}]更新报告ID成功".format(newSession.id))
                else:
                    self.logger.info("session[{}]更新报告ID失败".format(newSession.id))

            self.logger.info("创建报告以提交到后端:{}".format(reportId))

            self.send_message(get_thinking_payload({"message": "报告已生成完成，我在整理一下马上给到您..."}))
            # getToolBuildInResponse
            return get_tool_build_in_response(AgentFinancingToolResponse(
                type=AgentToolResponseTypeEnum.NEED_HUMAN,
                data={
                    "type": AgentFinancingInterruptTypeEnum.SHOW_REPORT,
                    "payload": {
                        "type": AgentReportTypeEnum.FINANCING_REPORT,
                        "id": reportId,
                        "companyName": config.companyName,
                        "companyCode": config.uscc,
                        "name": "企业融资可行性分析报告",
                        "createTime": int(datetime.now().timestamp() * 1000)
                    }
                }
            ))
        except Exception as e:
            self.logger.error("生成融资报告失败:{}".format(e))
            return get_tool_build_in_response(AgentFinancingToolResponse(
                type=AgentToolResponseTypeEnum.NEED_HUMAN,
                data={
                    "type": AgentFinancingInterruptTypeEnum.SHOW_REPORT,
                    "payload": {
                        "type": AgentReportTypeEnum.FINANCING_REPORT,
                        "id": None,
                        "companyName": "",
                        "companyCode": "",
                        "name": "企业融资可行性分析报告",
                        "createTime": int(datetime.now().timestamp() * 1000),
                        "content": str(e)
                    }
                }
            ))

    @tool("FGBR", description="生成工商报告")
    async def generate_business_report(self, input_data: Dict, options: RunnableConfig):
        """
        生成工商报告

        Args:
            input_data: 输入参数字典，包含企业信息
            options: 配置选项，包含用户会话信息

        Returns:
            Dict[str, Any]: 生成的工商报告信息
        """
        try:
            self.logger.info("调用工具[generateBusinessReport]:{}".format(options))
            self.logger.info(
                "调用工具 generateBusinessReport",
                # extra={"config": self.log_configurable(options)}
            )
            # config = options["configurable"] or {}
            config = ConfigurationAgent.from_runnable_config(options)
            if not config.uscc:
                return self.let_user_select_company_response(AgentFinancingTool.SELECT_COMPANY_BY_BUSINESS_REPORT_TIP)

            if not config.hasInfo.get('hasBusinessReport'):
                if input_data["companyName"] != config.companyName or input_data["isReplaceCompany"]:
                    return self._replace_company_response(
                        AgentFinancingInterruptReplaceCompanyPayload(
                            referenceMessage=input_data["companyName"],
                            companyName="" if input_data["companyName"] != config.companyName else input_data[
                                "isReplaceCompany"],
                        )
                    )
                elif not input_data["isContinue"]:
                    return self._get_is_continue_response(
                        AgentFinancingInterruptAutoContinueCompanyPayload.from_dict(
                            {
                                "message": "您是否继续查询 **${options.configurable.companyName} ** 企业的融资可行性报告吗?",
                                "referenceMessage": input_data["message"],
                                "companyName": input_data["companyName"],
                            }
                        )
                    )

            self.send_message(get_thinking_payload({"message": "生成报告前我正在做一些准备工作，请稍后..."}))
            if self._is_none_count(config.userInfo.get("report_count", 0)):
                return self._get_recharge_response(
                    report_type=AgentReportTypeEnum.FINANCING_BUSINESS_REPORT,
                    message="工商报告",
                )

            self.logger.info(
                "获取企业信息 generateBusinessReport",
                # extra={"config": self.log_configurable(options)}
            )

            companyInfoRes = await self.api_service.get_full_company_info({
                "companyName": config.companyName,
                "uscc": config.uscc,
                "token": config.userToken,
            })
            if not companyInfoRes.success:
                self.logger.error('获取公司信息失败 generateBusinessReport:{}'.format(companyInfoRes.data))
                raise Exception("获取公司信息失败")
            self.logger.info(
                '创建报告generateBusinessReport:{}'.format(options))

            createReportRes = await self.api_service.create_report_api({
                "type": CreateReportTypeEnum.Business,
                "companyInfo": companyInfoRes.data,
                "sessionId": config.thread_id,
                "extend": {},
                "status": BusinessReportStatusEnum.Generating,
            }, config.userToken)
            if not createReportRes.success or not createReportRes.data.id:
                self.logger.error('创建报告失败 generateBusinessReport:{}'.format(createReportRes.data))
                raise Exception("创建报告失败")

            reportId = createReportRes.data.id

            self.logger.info("异步生成报告 generateBusinessReport:{}".format(options))
            await self.report_service.add_job_unauthed_financing_report({"report": createReportRes.data})
            self.logger.info("返回内容 generateBusinessReport:{}".format(options))

            userToken = config.userToken

            # 获取Session，如果成功在更新session void this.apiService.getAgentSession
            session = await self.api_service.get_agent_session(
                {"sessionId": config.thread_id, "token": config.userToken})
            if session.success:
                newSession = session.data
                newSession.info.userRelated.report_id = reportId
                newSession.info.hasInfo.has_financing_report = True
                success = await self.api_service.update_agent_session(newSession, userToken)
                if success:
                    self.logger.info("session[{}]更新报告ID成功".format(newSession.id))
                else:
                    self.logger.info("session[{}]更新报告ID失败".format(newSession.id))

            class PromiseStatus(Enum):
                FULFILLED = 'fulfilled'
                REJECTED = 'rejected'

            async def all_settled(*tasks) -> List[Tuple[PromiseStatus, Any]]:
                """模拟 Promise.allSettled 行为"""
                results = []
                for task in asyncio.as_completed(tasks):
                    try:
                        result = await task
                        results.append((PromiseStatus.FULFILLED, result))
                    except Exception as e:
                        results.append((PromiseStatus.REJECTED, e))

                # 保持原始任务顺序
                final_results = []
                task_to_index = {id(task): i for i, task in enumerate(tasks)}
                temp_results = {id(task): result for task, result in zip(tasks, results)}

                for i in range(len(tasks)):
                    task_id = id(tasks[i])
                    final_results.append(temp_results[task_id])

                return final_results

            async def generate_reports_advanced(company_info_res, create_report_res):
                # 创建任务
                task1 = self.report_service.generate_agent_report(GenerateAgentReportDto.from_dict(
                    {
                        "fail_retries_num": 2,
                        "payload": {
                            "company_info": company_info_res.data.data
                        },
                        "report_id": create_report_res.data.data.id,
                        "type": GenerateAgentReportTypeEnum.FinancingBusinessRisk
                    })
                )

                task2 = self.report_service.generate_agent_report(GenerateAgentReportDto.from_dict(
                    {
                        "fail_retries_num": 2,
                        "payload": {
                            "company_info": company_info_res.data.data
                        },
                        "report_id": create_report_res.data.data.id,
                        "type": GenerateAgentReportTypeEnum.FinancingBusinessAnalysisSummary
                    })
                )

                # 使用自定义的 all_settled
                settled = await all_settled(task1, task2)
                business_risk_status, business_risk_value = settled[0]
                business_summary_status, business_summary_value = settled[1]

                result: List[str] = []

                if business_risk_status == PromiseStatus.FULFILLED:
                    risk_str = getattr(business_risk_value, 'business_risk', '') or ''
                    if risk_str:
                        result.append(str(risk_str))
                    else:
                        result.append("")

                if business_summary_status == PromiseStatus.FULFILLED:
                    summary_str = getattr(business_summary_value, 'business_analysis_summary', '') or ''
                    if summary_str:
                        result.append(str(summary_str))
                    else:
                        result.append("")

                return result

            # 经营风险\总结分析
            businessRisk, businessSummaryProfile = await generate_reports_advanced(companyInfoRes, createReportRes)

            return get_tool_build_in_response(AgentFinancingToolResponse(
                type=AgentToolResponseTypeEnum.NEED_HUMAN,
                data={
                    "type": AgentFinancingInterruptTypeEnum.SHOW_REPORT,
                    "payload": {
                        "type": AgentReportTypeEnum.FINANCING_BUSINESS_REPORT,
                        "id": "temp_business_report_id",
                        "companyName": config.companyName,
                        "companyCode": config.uscc,
                        "name": "企业工商报告",
                        "createTime": int(datetime.now().timestamp() * 1000),
                        "content": {
                            "remainingCount": createReportRes.data.count,
                            "changeLog": companyInfoRes.data.historical_changes_market_position[0].get('changeTotal', 0)
                            if isinstance(companyInfoRes.data.historical_changes_market_position, list) and len(
                                companyInfoRes.data.historical_changes_market_position) > 0
                            else 0,
                            "tagInfo": companyInfoRes.data.basic_info.get('business_tags', [])
                            if isinstance(
                                companyInfoRes.data.business_basic_info.get('historicalChangesMarketPosition'),
                                list) else [],
                            "businessRisk": businessRisk,
                            "businessSummaryProfile": businessSummaryProfile,
                            # 诉讼记录 计数
                            "litigationRecords": len(
                                (companyInfoRes.data.legalCase.get('judicialAnalysis')
                                 if isinstance(companyInfoRes.data.legalCase.get('judicialAnalysis'), list) else [])),
                        }
                    }
                }
            ))
        except Exception as e:
            self.logger.error("生成工商报告失败", e)
            return get_tool_build_in_response(AgentFinancingToolResponse.from_dict({
                "type": AgentToolResponseTypeEnum.NEED_HUMAN,
                "data": {
                    "type": AgentFinancingInterruptTypeEnum.SHOW_REPORT,
                    "payload": {
                        "type": AgentReportTypeEnum.FINANCING_BUSINESS_REPORT,
                        "id": '',
                        "companyName": '',
                        "companyCode": '',
                        "name": '企业工商报告',
                        "createTime": int(datetime.now().timestamp() * 1000),
                        "content": str(e)
                    },
                }
            }))

    @tool("FGEOR", description="获取某个第三方报告内容")
    async def get_third_party_report(self, input_data: Dict[str, Any],
                                     options: RunnableConfig) -> Any:
        """
        获取某个第三方报告内容

        Args:
            input_data: 输入参数字典，包含报告名称
            options: 配置选项，包含用户会话信息

        Returns:
            Dict[str, Any]: 第三方报告内容或错误信息
        """
        try:
            def _find_wfq_report(reports: List[Dict], report_name: str) -> Optional[Dict[str, Any]]:
                """
                查找指定的第三方报告

                Args:
                    reports: 报告列表
                    report_name: 报告名称

                Returns:
                    Optional[Dict]: 找到的报告或None
                """
                if not reports:
                    return None

                for report in reports:
                    if isinstance(report, dict) and report.get('name') == report_name:
                        return report
                return None

            report_name = input_data.get('name', '')
            # config = options["configurable"]
            config = ConfigurationAgent.from_runnable_config(options)
            # 查找对应的第三方报告
            wfq_reports = config.wfqReports
            wfq_report = _find_wfq_report(wfq_reports, report_name)
            if len(wfq_reports) <= 0:
                error_message = f"未找到第三方报告[{report_name}]"
                self.logger.info('报告未找到{}'.format(report_name))
                return error_message

            self.logger.info('调用工具getThirdPartyReport,获取到第三方报告{}'.format(report_name))

            # 从URL提取Markdown内容
            user_token = config.userToken
            if not user_token:
                return "用户令牌缺失，无法获取报告内容"

            if not wfq_report.get('url'):
                return f"报告[{report_name}]的URL为空"

            response = await self.api_service.extract_markdown_from_url(
                wfq_report['url'], user_token
            )

            if response.success:
                self.logger.info(f'成功获取报告[{report_name}]内容')
                return response.data
            else:
                error_msg = f"获取报告内容失败: {response.message}"
                self.logger.error('API调用失败', error_msg)
                return error_msg
        except Exception as err:
            # 错误处理和日志记录
            error_message = getattr(err, 'message', str(err))
            self.logger.error('调用工具', 'getThirdPartyReport', error_message)
            # 返回错误信息，但不抛出异常以保持流程继续
            return f"处理第三方报告时发生错误: {error_message}"

    @tool("FCC", description="固定的方式让用户绑定咨询的企业, 优先考虑语境下相关联的其他工具, 否则才选择此工具")
    async def let_user_choose_company(self, data: Dict[str, Any], options: RunnableConfig) -> Dict[
        str, Any]:
        """
        固定的方式让用户绑定咨询的企业, 优先考虑语境下相关联的其他工具, 否则才选择此工具

        Args:
            data: 输入参数字典，包含操作类型和企业信息
            options: 配置选项，包含用户会话信息

        Returns:
            Dict[str, Any]: 操作结果信息
        """
        self.logger.info('调用工具 letUserChooseCompany'.format(options))
        try:
            # config = options["configurable"]
            config = ConfigurationAgent.from_runnable_config(options)
            # 如果用户没有绑定企业，提示绑定
            if not config.uscc:
                self.logger.info('用户未绑定企业，提示绑定')
                response = self.let_user_select_company_response(data.get('tip', '您好，您先绑定一下企业吧！'))
                return response.to_dict()

            # 如果用户要求切换企业
            if data.get('isReplaceCompany', False):
                self.logger.info('用户要求切换企业')
                replace_company_name = data.get('replaceCompanyName', '')
                response = self._replace_company_response(AgentFinancingInterruptReplaceCompanyPayload.from_dict({
                    "companyName": replace_company_name or ''
                }))
                return response.to_dict()

            # 企业已绑定，无需操作
            self.logger.info('企业已绑定，无需操作')
            return {
                "message": "企业已绑定"
            }
        except Exception as e:
            self.logger.error('调用工具 letUserChooseCompany 失败', str(e))
            return {
                "error": str(e),
                "message": "处理企业绑定请求时发生错误"
            }

    @tool("SEARCH_KNOWLEDGE",
          description="通过知识库搜索需要的信息,包含融资贷款相关银行产品、贷款机构产品、抵押产品等信息")
    async def search_knowledge(self, input_data: Dict, options: RunnableConfig):
        """
        通过知识库搜索需要的信息,包含融资贷款相关银行产品、贷款机构产品、抵押产品等信息

        Args:
            input_data: 输入参数字典，包含搜索查询
            options: 配置选项，包含用户会话信息

        Returns:
            List[Dict[str, Any]]: 搜索结果列表
        """
        self.send_message(get_thinking_payload({"message": "知识库搜索中..."}))
        self.logger.info('调用工具searchKnowledge：{}'.format(input_data))
        query = input_data.get('query', '')

        res = await self.api_service.search_knowledge({
            "query": query,
            "include": [KnowledgeIncludeEnum.融资]
        })

        if not res.success:
            return []

        return [{"content": r['content'], "doc_name": r['doc_info']['doc_name']}
                for r in res.get_data_dict().get('result_list', [])]

    @tool("GET_SPECIFIC_FUNDING_AMOUNT",
          description="当用户想简单的获取当前应企业可融资(贷款)的额度或者能融多少资金额，或者是询问: 看看我的企业能融多少钱？")
    async def get_specific_funding_amount(self, input_data: Dict, options: RunnableConfig):
        """
        当用户想简单的获取当前应企业可融资(贷款)的额度或者能融多少资金额，或者是询问: 看看我的企业能融多少钱？

        Args:
            input_data: 输入参数字典，包含企业信息
            options: 配置选项，包含用户会话信息

        Returns:
            Dict[str, Any]: 融资额度信息
        """
        self.logger.info('--- --- --- getSpecificFundingAmount data --- --- ---')
        self.logger.info(input_data)
        self.logger.info('调用工具getSpecificFundingAmount:{}'.format(options))
        # config = options["configurable"]
        config = ConfigurationAgent.from_runnable_config(options)
        if not config.uscc:
            return self.let_user_select_company_response().to_dict()
        if config.hasInfo.get('hasFinancingAmount'):
            if (input_data.get('companyName') != config.companyName) or bool(
                    input_data.get('isReplaceCompany')):
                return self._replace_company_response(AgentFinancingInterruptReplaceCompanyPayload(
                    referenceMessage=input_data.get('message', ''),
                    companyName=input_data.get('companyName', '') if input_data.get(
                        'companyName') != config.companyName else ""))
            elif not input_data.get('isContinue'):
                return self._get_is_continue_response(AgentFinancingInterruptAutoContinueCompanyPayload(
                    message="您是否继续查询 **{0} ** 企业的融资额度吗?".format(config.companyName),
                    referenceMessage=input_data.get('message', ''),
                    companyName=input_data.get('companyName', '')))
        self.send_message(get_thinking_payload({"message": "我正在分析企业信息，请稍后..."}))
        # 融资额度计算
        base_amount = [0, 0]

        try:
            company_info_res = await self.api_service.get_full_company_info({
                'companyName': config.companyName,
                'uscc': config.uscc,
                'token': config.userToken
            })

            if not company_info_res.success:
                self.logger.error('调用工具 获取公司信息失败 getSpecificFundingAmount:{}'.format(options))
                raise Exception('获取公司信息失败')

            company_data = company_info_res.data
            base_amount = ToolsFun.base_financing_calculations(company_data.business_basic_info.get('businessTags', []))
        except Exception as e:
            self.logger.error("计算融资额度失败", e)
            # base_amount = base_financing_calculations()

        # session操作
        # 获取Session，如果成功在更新session void this.apiService.getAgentSession
        session = await self.api_service.get_agent_session(
            {"sessionId": config.thread_id, "token": config.userToken})
        if session.success:
            newSession = session.data
            newSession.info.hasInfo.hasFinancingAmount = True
            success = await self.api_service.update_agent_session(newSession, config.userToken)
            if success:
                self.logger.info("session[{}]更新报告ID成功".format(newSession.id))
            else:
                self.logger.info("session[{}]更新报告ID失败".format(newSession.id))

        return get_tool_build_in_response(AgentFinancingToolResponse(
            type=AgentToolResponseTypeEnum.NEED_HUMAN,
            data={
                "type": AgentFinancingInterruptTypeEnum.SHOW_CARD,
                "payload": {
                    "type": AgentCardTypeEnum.FINANCING_CARD,
                    "content": {
                        "text": "您好，您的企业经过大模型数据抓取分析评估资质非常优质，如果对华城瑞讯的融资服务感兴趣可以直接联系我们的企服顾问",
                        "financing": {
                            "min": base_amount[0],
                            "max": base_amount[1]
                        }
                    }
                }
            }
        ))

    @tool("GET_SQ", description="获取快捷问答")
    async def get_shortcut_qa(self, input_data: Dict, options: ConfigurationFinancingAgentType):
        """
        当用户询问:
1. 关于 如何快速拿到融资 或者是类似的询问融资流程的问题
时使用

        Args:
            input_data: 输入参数字典
            options: 配置选项，包含用户会话信息

        Returns:
            Dict[str, Any]: 快捷问答内容
        """
        try:
            self.logger.info('调用工具 getShortcutQA {}'.format(options))

            contestinner = ""
            if options.configurable.get("companyName"):
                contestinner = '''
                    
                ---
    
                ## 三、下一步行动
    
                立即绑定企业信息，获取您的专属融资报告！
                    '''

            content = """
                # 华城瑞讯融资服务及流程说明
    
    ## 华城瑞讯融资服务
    
    **我们的服务旨在为企业提供专业、高效的融资支持，帮助企业实现融资目标。并为企业家提供一站式智能管家服务，全面优化企业运营**
    
    ## 一、快速融资流程
    
    1. **企业信息绑定**  
        - 需先绑定企业信息，系统将自动生成**融资分析报告**。
    
    2. **智能分析与方案匹配**  
        - 系统根据企业情况智能分析，匹配**适配银行政策**（因各地政策差异）；  
        - 提供初步融资方案，并推荐银行专业人员对接。
    
    3. **深度沟通与资料准备**  
        - 链接**企服咨询师**，协助收集：  
            ✅ 企业财务报表  
            ✅ 企业及法人征信报告  
        - 明确融资用途后，咨询师出具**融资可行性报告**。
    
    4. **银行对接与放款落地**  
        - 根据方案对接银行，推进业务落地直至放款。
    
    5. **全年综合服务支持**  
        - 提供一站式服务，包括：  
            - 工商注册/变更  
            - 财税规划  
            - 知识产权保护  
            - 法务咨询  
            - 后续融资支持  
    
    ---
    
    ## 二、暂不符合融资条件？我们有方案
    
    1. **定制化增信服务**  
        - 针对资质不足企业，提供**企业增信方案**（周期约6个月），通过：  
            - 财务优化  
            - 信用提升  
            - 经营合规指导  
        - 助您达到银行融资标准。
    
    2. **一站式管家服务**  
        - 同步提供工商、财税、法务等综合支持，全面优化企业运营。
    {}
                """.format(contestinner)
            return get_tool_build_in_response(AgentFinancingToolResponse(
                type=AgentToolResponseTypeEnum.NEED_HUMAN,
                data={
                    "type": AgentFinancingInterruptTypeEnum.SHOW_CARD,
                    "payload": {
                        "type": AgentCardTypeEnum.SHORTCUT_CARD,
                        "payload": {
                            "type": AgentShortcutCardTypeEnum.Financing_Process,
                            "content": content
                        }
                    }
                }
            ))
        except Exception as error:
            self.logger.error('调用工具 getShortcutQA 出错', error)
            raise Exception('调用工具出错')

    @tool("GET_OTHER_REPORT", description="可用于生成信用报告、风险评估报告、财务分析报告时使用")
    async def get_other_report(self, data: Dict,
                               options: RunnableConfig) -> AgentFinancingToolResponse:
        """
        可用于生成:
            1.企业全景报告（企业全景报告是一款定制化的企业推广引流辅助工具，通过零授权模式+微风企独有模型可以高效精准的了解企业客户的经营状况，为企服机构提供准确、全面的商业数据支持和洞察，协助企服机构低成本快速引起客户兴趣抢占市场，并且针对性提供更精准的企业服务。）',
            2.供应商尽调报告（系统汇集企业/供应商的基本信息、经营业务分析、企业经营规模、销售情况分析、主营产品单价分析等方面分析供应商的综合实力和潜在风险。）',
            3.融资服务报告（智能信贷产品匹配服务基于企业财务、税务、发票、工商等多维度数据的分析，结合金融机构不同信贷产品的准入模型指标，智能生成分析结果，自动匹配符合企业的信贷产品，帮助企业快速选择最佳的贷款方案，也帮助金融机构安全放贷。）',
            4.财政补贴报告（整合全国各地区的企业优惠政策（目前支持全国税收优惠政策），通过多维度标签，360度评估企业资质，为企业提供专业的可申报方案、预测方案。实现一键授权，高效、精准、快速匹配政策项目。）',
            5.税务风险报告（微风企税务风险检测报告基于企业税务场景分为税优版和通用版，两者系统内置近百个财税风险检测指标和风控模型，综合分析企业的财务指标、 税务指标、关联交易、发票进销项风险等信息，通过线上平台直接生成涉税风险评估报告，为企业的税务风险保驾护航。）',
            6.投资尽调报告（系统汇集企业的基本信息、财务情况，行业发展情况、经营情况分析、信用情况的分析等方面分析投资企业的综合实力和潜在风险。）',
            7.企业尽调报告（减少尽调企服机构人工核算分析时间，系统自动进行全方位评估分析，线上自动生成尽调报告，判断被调企业的业务情况、实际经营状况等企业资信能力。）',
            8.经营参谋报告（基于授权企业所处行业分析、产品竞争分析、经营风险、税务风险等多方数据，智能分析判断企业经营发展状况，为企业定位自身经营风险、分析行业竞争情况等提供一站式策略分析决策服务。）'
        时使用
        Args:
            data: 输入参数字典，包含报告类型
            options: 配置选项，包含用户会话信息

        Returns:
            AgentFinancingToolResponse: 工具响应对象
        """
        self.logger.info('调用工具 getOtherReport'.format(options))
        try:
            # 获取报告名称
            report_type = data.get('type')
            report_info = FinancingOtherReport.get(report_type)
            if not report_info:
                raise ValueError(f"未知的报告类型: {report_type}")

            report_name = report_info['name']
            # config = options["configurable"]
            config = ConfigurationAgent.from_runnable_config(options)
            # 检查是否已绑定企业
            if not config.uscc:
                return self.let_user_select_company_response()

            # 检查是否已有该类型报告
            has_other_report = config.hasInfo.get('hasOtherReport', '')
            if str(report_type) in has_other_report:
                company_name = data.get('companyName')
                is_replace_company = data.get('isReplaceCompany', False)

                if (company_name and company_name != config.companyName) or is_replace_company:
                    return self._replace_company_response(AgentFinancingInterruptReplaceCompanyPayload.from_dict({
                        "referenceMessage": data.get('message', ''),
                        "companyName": '' if company_name == config.companyName else company_name or ''
                    }))
                elif not data.get('isContinue'):
                    return self._get_is_continue_response(AgentFinancingInterruptAutoContinueCompanyPayload.from_dict({
                        "message": f"您是否继续查询 **{config.companyName}** 企业的{report_name}吗?",
                        "referenceMessage": data.get('message', ''),
                        "companyName": data.get('companyName', '')
                    }))

            # 检查次数是否用完
            if self._is_none_count(config.userInfo.get('other_report_count')):
                return self._get_recharge_response(
                    AgentReportTypeEnum.FINANCING_OTHER_REPORT,
                    report_name
                )

            # 获取公司信息
            company_info_res = await self.api_service.get_full_company_info({
                'companyName': config.companyName,
                'uscc': config.uscc,
                'token': config.userToken
            })

            if not company_info_res.success:
                raise Exception("获取公司信息失败")

            # 拉取融资报告
            pull_data = await self.api_service.pull_financing_report(
                {
                    'report_type': report_type,
                    'company_code': config.uscc
                },
                config.userToken
            )

            if not pull_data.success:
                self.logger.error('拉取报告失败')
                raise Exception('拉取报告失败')

            # 创建报告
            create_report_res = await self.api_service.create_report_api(
                {
                    'type': report_type,
                    'company_info': company_info_res.data,
                    'session_id': config.thread_id,
                    'extend': {
                        'url': pull_data.data.get('url')
                    },
                    'status': BusinessReportStatusEnum.Success.value if pull_data.data.get('url')
                    else BusinessReportStatusEnum.Generating.value
                },
                config.userToken
            )

            if not create_report_res.success or not create_report_res.data.get('id'):
                self.logger.error('报告生成失败', create_report_res.msg)
                raise Exception('报告生成失败')

            report_id = create_report_res.data['id']

            # 异步更新会话信息
            try:
                session_res = await self.api_service.get_agent_session({
                    'session_id': config.thread_id,
                    'token': config.userToken
                })

                if session_res.success:
                    new_session = session_res.data
                    # 更新会话中的报告信息
                    has_other_report = new_session.info.hasInfo.has_other_report or ''
                    new_has_other_report = has_other_report + str(report_type)
                    # 这里需要实际的更新逻辑
                    await self.api_service.update_agent_session(new_session, config.userToken)
            except Exception as update_error:
                self.logger.error('更新会话失败', update_error)
                # 不阻断主流程

            # 返回成功响应
            return self._get_tool_build_in_response({
                "type": AgentToolResponseTypeEnum.NEED_HUMAN.value,
                "data": {
                    "type": AgentFinancingInterruptTypeEnum.SHOW_REPORT.value,
                    "payload": {
                        "type": AgentReportTypeEnum.FINANCING_OTHER_REPORT.value,
                        "id": report_id,
                        "companyName": config.companyName,
                        "companyCode": config.uscc,
                        "name": report_name,
                        "createTime": int(datetime.now().timestamp() * 1000)
                    }
                }
            })
        except Exception as e:
            self.logger.error('调用工具 getOtherReport 失败', str(e))
            return self._get_tool_build_in_response({
                "type": AgentToolResponseTypeEnum.NEED_HUMAN.value,
                "data": {
                    "type": AgentFinancingInterruptTypeEnum.SHOW_REPORT.value,
                    "payload": {
                        "type": AgentReportTypeEnum.FINANCING_OTHER_REPORT.value,
                        "id": '',
                        "companyName": '',
                        "companyCode": '',
                        "name": '',
                        "createTime": int(datetime.now().timestamp() * 1000),
                        "content": str(e)
                    }
                }
            })

    def _get_tool_build_in_response(self, res: Dict[str, Any]) -> AgentFinancingToolResponse:
        return AgentFinancingToolResponse.from_dict(
            {
                "type": res["type"],
                "data": res["data"]
            }
        )

    # async def execute_tool(self, tool_name: str, input_data: Dict, options: ConfigurationFinancingAgentType) -> Any:
    #     """执行指定工具"""
    #     if tool_name in self.tools:
    #         tool_func = self.tools[tool_name]
    #         return await tool_func(input_data, options)
    #     else:
    #         raise ValueError(f"工具 {tool_name} 不存在")

    # 定义全局的进度发送函数
    def send_message(self, message: dict):
        """
        全局进度发送函数
        Args:
            message: 回调消息
        """
        try:
            # 获取当前执行上下文的流写入器
            writer = get_stream_writer()
            # 发送进度信息
            writer(message)
        except Exception as e:
            # 如果不在LangGraph上下文中，静默失败或记录日志
            print(f"无法发送进度信息: {e}")


############################## 定义工具函数 ##################################
agent = AgentFinancingTool()


@tool("generate_business_report", description="生成工商报告")
async def generate_business_report_new(input_data: Dict, options: RunnableConfig) -> Dict[str, Any]:
    """
    生成工商报告

    功能描述：
    -调用本地API，获取工商报告信息
    -返回工商报告信息

    参数说明:
    -input_data: 输入参数字典，包含企业信息
    -options: 配置选项，包含用户会话信息

    返回格式:
        Dict[str, Any]: 生成的融资报告信息
    """
    try:
        logging.info(f"生成工商报告:generate_business_report_new: {input_data} {options}")
        # config = options["configurable"]
        config = ConfigurationAgent.from_runnable_config(options)
        if not config.uscc:
            return agent.let_user_select_company_response(
                message=agent.SELECT_COMPANY_BY_FINANCING_REPORT_TIP).to_dict()

        return {"test": "测试数据返回-工商报告信息"}
    except Exception as e:
        logging.error("生成融资报告失败:{}".format(e))
        return {}


toolsAll = [generate_business_report_new]
############################## 定义工具函数 ##################################
