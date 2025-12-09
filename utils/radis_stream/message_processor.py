# message_processor.py
from typing import Dict, Any

from module_agent.graph.financingagent.tools.reportServer import ReportService
from utils.log_util import logger


class MessageProcessor:
    """企业级消息处理器"""

    @classmethod
    async def process_message(cls, message_data: Dict[str, Any]) -> bool:
        """
        统一消息处理器
        返回: True-处理成功, False-处理失败需要重试
        """
        try:
            channel = message_data.get('channel', '')
            message_type = message_data.get('message_type', '')
            data = message_data.get('data', {}),  # 解析JSON数据
            message_id = message_data.get('message_id', 'unknown')
            logger.info(f"[频道: {channel}] 处理消息 {message_id}")
            # 根据频道路由到不同的处理器
            if channel == 'report':
                return await cls._process_report(message_type, data[0])
            else:
                logger.warning(f"未知消息频道: {channel}, 直接确认")
                return True  # 未知频道也确认，避免阻塞
        except Exception as e:
            logger.error(f"消息处理异常: {e}")
            return False  # 异常时返回False触发重试

    @classmethod
    async def _process_report(cls, message_type, input_data: Dict[str, Any]) -> bool:
        """处理报告
        报告类型:
            0 融资报告,
            1 工商报告,
            2 企业尽调报告,
            3 税务风险报告-税优版,
            4 投资尽调报告,"
            5 企业全景报告,
            6 供应商尽调报告,
            7 融资服务报告,
            8 财政补贴报告,
            9 经营参谋报告
        """
        try:
            reportService = ReportService()
            if message_type == '1':
                logger.info(f"调用生成工商报告！！！")
                return await reportService.generate_business_report_risk_analysis_new(input_data)
            else:
                logger.warning(f"未找到匹配报告类型：{message_type}")
                return False
        except Exception as e:
            logger.error(f"订单处理失败: {e}")
            return False
