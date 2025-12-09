import datetime
import os

from sqlalchemy.ext.asyncio import AsyncSession
from langchain_deepseek import ChatDeepSeek
from langfuse import Langfuse, get_client
from langfuse.langchain import CallbackHandler

from module_app.dao.app_user_dao import AppUserDao
from module_app.dao.app_financial_card_dao import AppFinancialCardDao
from module_app.dao.app_chat_dao import AppChatDao
from module_app.entity.vo.app_financial_card_vo import ClickProductReqModel
from module_app.entity.vo.app_user_vo import AppUserModel
from module_app.schemas.llm_structs import FCExtraction
from utils.log_util import logger
from utils.llm_json_util import parse_llm_json
from utils.decorators import time_logger

from config.env import LangfuseConfig, AppConfig

LOCALE = "zh-CN"

langfuse = Langfuse(
    secret_key=LangfuseConfig.LANGFUSE_SECRET_KEY,
    public_key=LangfuseConfig.LANGFUSE_PUBLIC_KEY,
    host=LangfuseConfig.LANGFUSE_BASE_URL
)

# Derive environment label for tracing metadata
_env_raw = (os.getenv("APP_ENV") or getattr(AppConfig, "app_env", "") or "").lower()
if _env_raw in ("prod", "production", "release"):
    _env_label = "prod"
elif _env_raw in ("test", "testing", "qa", "staging"):
    _env_label = "test"
else:
    _env_label = "dev"

langfuse_handler = CallbackHandler()


def _lc_cfg(run_name: str, user_id: str | int | None = None, session_id: str | None = None):
    return {
        "callbacks": [langfuse_handler],
        "run_name": run_name,
        "tags": ["financial_card", _env_label],
        "metadata": {
            "env": _env_label,
            "user_id": str(user_id) if user_id else None,
            "session_id": session_id,
        },
    }

class FinancialCardService:

    ASK_FLOW = [
        ("companyName", "请问您想融资的企业全称是什么？主要从事哪个行业呢？"),
        ("companyIndustry", "您的企业主要从事哪个行业呢？"),
        ("moneyNeed", "您这次希望的融资金额是多少呢？"),
        ("companyDebt", "企业和企业主个人的征信记录都保持良好吗？近两年有没有出现过逾期的情况？"),
        ("legalPersonDebt", "您个人的征信记录是否良好呢？"),
        ("urgency", "您的融资款项预计什么时间使用？"),
        ("mortgageableAssets", "请问您计划用于抵押的主要资产是什么？可在以下选项中选择：住宅/商铺/写字楼/工业厂房/土地/其他"),
    ]

    END_MESSAGE = (
        "请点击联系服务专家，您的初步评估以及您的融资报告转交给银行专属客户经理，"
        "将在1个工作日内联系您，沟通后准备详细材料正式申请流程"
    )

    _llm = None
    _structured_llm = None

    @classmethod
    @time_logger
    def _get_llm(cls):
        # 只创建一次
        if cls._llm is None:
            cls._llm = ChatDeepSeek(
                model=os.getenv("LLM_MODEL"),
                api_key=os.getenv("LLM_API_KEY"),
                api_base=os.getenv("LLM_API_BASE"),
            )
        return cls._llm

    @classmethod
    def _get_structured_llm(cls):
        # 只在第一次时基于同一 LLM 包一层 structured_output
        if cls._structured_llm is None:
            base_llm = cls._get_llm()
            cls._structured_llm = base_llm.with_structured_output(
                # FCExtraction,
                method="json_mode",
                include_raw=True,
            )
        return cls._structured_llm
    @classmethod
    @time_logger
    async def extract_financial_fields(cls, msg_data: list[dict], card_info: dict | None = None) -> dict:
        """
        只做“抽取”这一步，不负责生成下一问。
        """
        card_info = card_info or {}

        # 1) 拼接对话（保持你的原始格式）
        msg_str = ""
        if msg_data:
            last = msg_data[-1]
            ask = last.get("ask", "") or ""
            ans = last.get("answer", "") or ""
            msg_str = f"### 助手\n{ask}\n\n### 用户\n{ans}\n\n"
        else:
            msg_str = ""

        # today_str = datetime.date.today().strftime("%Y-%m-%d")

        prompt = f"""
你是一个专业的融资顾问助手。你的任务是从用户最新对话中抽取融资相关字段，并结合已有的卡片信息进行补全（已有值优先）。

输入：
- 当前对话上下文：{msg_str}

请执行以下操作：
1. 从整个对话上下文中抽取以下字段（字符串，缺失则为空字符串）对话中用户可能不按问题逐字回答，请根据语义提取信息，而非仅按关键词匹配：
companyName：企业名称，可能涉及"公司名称""企业全称""公司叫什么"等问题
companyIndustry：所属行业，可能涉及"从事行业""主营业务""行业领域"等问题
moneyNeed：融资金额，可能涉及"需要多少资金""融资额度""金额需求"等问题
companyDebt：企业和征信状况，可能涉及"企业征信""公司信用记录""是否有逾期"等问题
legalPersonDebt：法人个人征信，可能涉及"个人征信""法人信用""个人信用记录"等问题
urgency：用款时间，可能涉及"何时用款""时间安排""紧急程度"等问题
mortgageableAssets：抵押资产，可能涉及"抵押物""担保资产""可抵押财产"等问题

2. 判断 userCooperation：
   - 若用户明确表达合作意愿（如"愿意合作""可以继续""感兴趣""需要融资""好的""行""可以"等肯定性表述），则设为 true
   - 若用户明确拒绝（如"不需要""不合作""没兴趣""暂时不考虑""不用了""算了"等否定性表述），则设为 false
   - 若对话中未明确表达合作意向或表述模糊，则设为 false

3. 判断紧急程度：
   - 若 urgency 字段包含"3天内""马上""尽快""紧急""本周内""立即""急用""加急"等表示紧迫的词汇，则 urgency_state 为 true
   - 其他情况为 false

输出要求：
- 只输出有值的字段，空字符串字段不输出
- 布尔字段（userCooperation、urgency_state）必须输出
- 输出格式为 JSON

输出示例：
如果只有 companyName 和 moneyNeed 有值：
{{
    "companyName": "ABC科技",
    "moneyNeed": "500万",
    "userCooperation": true,
    "urgency_state": false
}}

如果所有字符串字段都为空：
{{
    "userCooperation": false,
    "urgency_state": false
}}
""".strip()

        # 2) 调用 structured_llm，稳健解析（仅在你的基础上做健壮性补齐）
        structured_llm = cls._get_structured_llm()
        def _parse_result(res_obj):
            """在你原有逻辑上，补上对多形态返回的兼容，不改变整体结构与流程。"""
            # dict-like
            if isinstance(res_obj, dict):
                parsed = res_obj.get("parsed", None)
                if parsed is not None:
                    if hasattr(parsed, "model_dump"):
                        return parsed.model_dump()
                    if hasattr(parsed, "dict"):
                        return parsed.dict()
                    if isinstance(parsed, dict):
                        return parsed
                    return parse_llm_json(str(parsed))
                raw = res_obj.get("raw", None)
                if raw is not None:
                    return parse_llm_json(raw)
                return parse_llm_json(str(res_obj))

            # object-like
            parsed = getattr(res_obj, "parsed", None)
            if parsed is not None:
                if hasattr(parsed, "model_dump"):
                    return parsed.model_dump()
                if hasattr(parsed, "dict"):
                    return parsed.dict()
                if isinstance(parsed, dict):
                    return parsed
                return parse_llm_json(str(parsed))

            content = getattr(res_obj, "content", None)
            if content is not None:
                return parse_llm_json(content)

            raw = getattr(res_obj, "raw", None)
            if raw is not None:
                return parse_llm_json(raw)

            return parse_llm_json(str(res_obj))

        try:
            res = await structured_llm.ainvoke(
                [{"role": "system", "content": prompt}],
                config=_lc_cfg("financial_card.extract_fields"),
            )
            data = _parse_result(res)
        except Exception as e:
            logger.error(f"[extract_financial_fields] structured_output 失败，用原解析兜底: {e}")
            llm = cls._get_llm()
            raw = await llm.ainvoke(
                [{"role": "system", "content": prompt}],
                config=_lc_cfg("financial_card.extract_fields.fallback"),
            )
            content = getattr(raw, "content", raw)
            data = parse_llm_json(content)

        # 3) 字段齐全化 + 布尔规范化（修正 bool("false")==True 的问题）
        def _to_str(v) -> str:
            return "" if v is None else str(v).strip()

        def _to_bool(v, default=False) -> bool:
            if isinstance(v, bool):
                return v
            if isinstance(v, (int, float)):
                return bool(v)
            if isinstance(v, str):
                s = v.strip().lower()
                if s in ("true", "yes", "y", "1"):
                    return True
                if s in ("false", "no", "n", "0"):
                    return False
            return default

        final_data = {
            "companyName": _to_str(data.get("companyName", "")),
            "companyIndustry": _to_str(data.get("companyIndustry", "")),
            "moneyNeed": _to_str(data.get("moneyNeed", "")),
            "companyDebt": _to_str(data.get("companyDebt", "")),
            "legalPersonDebt": _to_str(data.get("legalPersonDebt", "")),
            "urgency": _to_str(data.get("urgency", "")),
            "mortgageableAssets": _to_str(data.get("mortgageableAssets", "")),
            "userCooperation": _to_bool(data.get("userCooperation", True), default=True),
            "urgency_state": _to_bool(data.get("urgency_state", False), default=False),
        }

        return final_data

    @classmethod
    @time_logger
    async def runLLM(cls, messages):
        structured_llm = cls._get_structured_llm()

        try:
            result = await structured_llm.ainvoke(
                messages,
                config=_lc_cfg("financial_card.runLLM"),
            )
            # result 一般是 {"parsed": <pydantic对象>, "raw": "..."}
            parsed = result.get("parsed", {})
            # 兼容 pydantic v2 / v1
            if hasattr(parsed, "model_dump"):
                return parsed.model_dump()
            elif hasattr(parsed, "dict"):
                return parsed.dict()
            else:
                # 已经是个普通 dict
                return parsed
        except Exception as e:
            logger.error(f"structured_output 失败，回退到原解析：{e}")
            # 回退用“原始 llm”而不是再 new 一个
            llm = cls._get_llm()
            d = await llm.ainvoke(
                messages,
                config=_lc_cfg("financial_card.runLLM.fallback"),
            )
            content = getattr(d, "content", d)
            return parse_llm_json(content)

    # 抽取大模型结果集中的json数据
    @classmethod
    async def getJsonResultStrDef(cls, llmContent):
        try:
            import json as _json
            return _json.dumps(parse_llm_json(llmContent), ensure_ascii=False, separators=(",", ":"))
        except Exception:
            return str(llmContent)

    @classmethod
    async def get_next_ask(cls, query_db, user_id):
        """
        根据用户id，获取下一个询问的问题，仅用于初始化融资对话时
        :param query_db: 请求句柄
        :param user_id: 用户id
        :return: isComplete 是否完成, ask_str 问题
        """
        card = await AppFinancialCardDao.get_financial_card_by_user_id(query_db, user_id)
        card_info = card.card_info if card else {}

        # 按顺序找第一个没填的字段
        for field, question in cls.ASK_FLOW:
            value = str(card_info.get(field, "")).strip()
            if not value:
                return 0, question

        # 都填了
        return 1, cls.END_MESSAGE

    @classmethod
    def _build_llm_prompt(cls, msg_data: list[dict], card_info: dict, next_question: str) -> str:
        # 构建对话历史


        last_answer = msg_data[-1]["answer"] if msg_data else ""
        # 临时的处理消息方式不专业的方式
        prompt = f"""
    你是企小叮的融资顾问，请基于以下信息生成下一条发送给用户的消息：

    【用户已有信息】
    {card_info}

    【任务要求】
    1. 首先根据整体对话自然地回应用户最后这句话："{last_answer}"
    2. 然后必须询问以下问题：{next_question}
    3. 语气专业友好，避免机械感

    【注意事项】
    - 如果用户闲聊或跑题，先简单回应再引导回融资话题
    - 不要解释字段含义或收集流程
    - 输出仅包含要发送的中文内容，不要额外说明

    请生成回复："""
        return prompt

    # ====== 2. 合并已有卡片信息 + 本轮 LLM 抽取 ======
    @classmethod
    def _merge_card_info(cls, card_info: dict, llm_result: dict) -> dict:
        """
        规则：已有卡片优先，如果 LLM 抽到了新的非空，就覆盖进去
        """
        merged = dict(card_info or {})
        keys = [
            "companyName",
            "companyIndustry",
            "moneyNeed",
            "companyDebt",
            "legalPersonDebt",
            "urgency",
            "mortgageableAssets",
        ]
        for k in keys:
            v = llm_result.get(k, "")
            if isinstance(v, str):
                v = v.strip()
            if v not in ("", None):
                merged[k] = v
        return merged

    # ====== 3. 根据 merged_info + llm_result 决策下一问 ======
    def _to_ds_messages(prompt: str, msg_data: list[dict]) -> list[dict]:
        """将 prompt+历史问答转换为 DeepSeek role 消息列表。"""
        messages: list[dict] = [{"role": "system", "content": prompt}]

        for item in msg_data:
            ask = (item.get("ask") or "").strip()
            ans = (item.get("answer") or "").strip()

            # 历史中“助手提出问题” → assistant
            if ask:
                messages.append({"role": "assistant", "content": ask})

            # 历史中“用户作答” → user
            if ans:
                messages.append({"role": "user", "content": ans})

        return messages

    @classmethod
    def _pick_next_question(cls, merged_info: dict) -> tuple[str, str, int]:
        """
        根据合并后的信息，找下一个要问的问题
        :return: (next_field, next_question, is_complete)
        """
        for field, question in cls.ASK_FLOW:
            # 哪个字段是空的，就问哪个
            if not str(merged_info.get(field, "")).strip():
                return field, question, 0

        # 都填了
        return "", cls.END_MESSAGE, 1

    # ====== 4. 最终对外的方法（原来的 analysisMsg） ======
    @classmethod
    async def analysisMsg(cls, query_db, msg_data, userId, invalidNum=0, maxAllowedInvalid=5):
        """
        新流程：
        1. 先查DB看这个人之前有没有卡片
        2. 先跑“抽取模块” extract_financial_fields，拿到一个标准 JSON
        3. 把DB里的 card_info 和这次抽到的结果做一次 merge，谁有用谁
        4. 根据 merge 后的结果，找到“下一个要问的字段”
        5. 把这个字段塞进问答 prompt 里，让大模型生成真正要发给用户的话
        6. 如果这次抽取说用户不配合，就把 invalidNum + 1；连续 5 次（>=5）就 isRefuse = 1
        """
        # 1) 查已有卡片
        card = await AppFinancialCardDao.get_financial_card_by_user_id(query_db, userId)
        card_info = card.card_info if card else {}

        # 2) 先跑“抽取”——它只负责从这轮对话里扒字段，不管怎么说人话
        extract_res = await cls.extract_financial_fields(msg_data, card_info)
        logger.info(f"[analysisMsg] extract_res={extract_res}")


        # 3) 依据抽取结果更新“不配合计数”
        #    抽取结果里说 userCooperation = False，就+1；否则清零
        if extract_res.get("userCooperation") is False:
            invalidNum += 1
        else:
            invalidNum = 0

        # 4) 合并已有卡片 + 本轮抽取
        merged_info = cls._merge_card_info(card_info, extract_res)

        # 5) 看看还差哪个字段
        next_field, next_question, is_complete = cls._pick_next_question(merged_info)

        # 6) 如果不配合次数超限，直接温柔收尾，不再问
        if invalidNum >= maxAllowedInvalid:
            return {
                "userId": userId,
                "userAnswer": extract_res,      # 这一轮实际抽到的字段
                "msgCollectMore": "我们已经多次尝试为您登记融资信息，如果后面需要办理，直接在这里说一声就行～",
                "isComplete": 0,                # 不算完成，只是用户这会儿不配合
                "isRefuse": 1,
                "merged_info": merged_info,
                "invalidNum": invalidNum,
            }

        # 7) 正常情况：让模型帮我们“说”出这个问题（带点上下文 + 引导）
        prompt = cls._build_llm_prompt(
            msg_data=msg_data,
            card_info=merged_info,   # 用合并后的，让模型知道目前有啥
            next_question=next_question,
        )

        llm = cls._get_llm()
        messages = cls._to_ds_messages(prompt, msg_data)
        print(messages)
        llm_resp = await llm.ainvoke(
            messages,
            config=_lc_cfg("financial_card.next_question", user_id=userId),
        )
        msg_to_user = getattr(llm_resp, "content", llm_resp)
        logger.info(f"[analysisMsg] model_answer_raw={msg_to_user}")

        # 8) 如果我们判断信息其实已经全了，就直接返回结束文案
        if is_complete == 1:
            msg_to_user = cls.END_MESSAGE
            logger.info(f"[analysisMsg] final_model_answer={msg_to_user}")

        # 9) 按你原来的结构返回
        return {
            "userId": userId,
            # 这里放“这轮抽到的 json 结果”，你原来是放 llmRes，这里等价
            "userAnswer": extract_res,
            # 给前端/会话层的下一句提示
            "msgCollectMore": msg_to_user,
            "isComplete": is_complete,
            "isRefuse": 0,
            "merged_info": merged_info,
            "invalidNum": invalidNum,
        }


    # 查询用户融资卡片详情
    @classmethod
    @time_logger
    async def getFinancialCardsByUserId(cls, query_db: AsyncSession, userId):
        """
        根据用户ID查询融资卡片信息

        :param query_db: 数据库会话对象
        :return: 用户融资卡片列表
        """
        try:
            # 根据用户ID查询融资卡片
            cards = await AppFinancialCardDao.get_by_user_id(query_db, userId)
            card_data = {}

            for card in cards:
                card_info = card.card_info
                card_data = {
                    "id": card.id,
                    "userId": card.user_id,
                    "card_info": card_info,
                    "urgency_state": card.urgency_state or 0,
                    "is_complete": card.is_complete or 0,
                    "createTime": card.create_time.strftime("%Y-%m-%d %H:%M:%S") if card.create_time else None,
                    "updateTime": card.update_time.strftime("%Y-%m-%d %H:%M:%S") if card.update_time else None,
                    "status": card.status,
                }

                # 根据配置拼接卡片显示内容
                # 目前没有配置内容，先写死
                temp_data = [
                    {"key": "企业行业", "value": card_info.get("companyIndustry", "")},
                    {"key": "资金需求", "value": card_info.get("moneyNeed", "")},
                    {"key": "企业负债", "value": card_info.get("companyDebt", "")},
                    {"key": "企业主负债", "value": card_info.get("legalPersonDebt", "")},
                    {"key": "资金需求时间", "value": card_info.get("urgency", "")},
                    {"key": "可抵押资产", "value": card_info.get("mortgageableAssets", "")},
                ]


                # 如果融资卡片全空 则不给前端返回数据
                all_empty = all(
                    (isinstance(item.get("value", ""), str) and item.get("value", "").strip() == "")
                    for item in temp_data
                )
                if all_empty:
                    return None

                card_data["card_show"] = temp_data
                card_data["company_name"] = card_info.get("companyName", "")

            return card_data
        except Exception as e:
            return str(e)

    # 将融资信息入库
    @classmethod
    @time_logger
    async def saveFinancialCard(cls, query_db: AsyncSession, financial_data: dict, userId, isCompleteTag):
                
        """
        将融资信息保存到数据库

        :param query_db: 数据库会话对象
        :param financial_data: 融资数据字典
        :param userId: 用户id
        :param isCompleteTag: 完成标志
        :return: 保存结果
        """
        try:
            clean_data = dict(financial_data or {})
            clean_data.pop("userCooperation", None)
            clean_data.pop("urgency_state", None)
            # 创建新的融资卡片
            await AppFinancialCardDao.add_financial_card(
                db=query_db,
                user_id=userId,
                card_info=clean_data,
                isComplete=isCompleteTag,
            )

            await query_db.commit()
            return {"success": True, "message": "融资卡片保存成功"}

        except Exception as e:
            logger.error(f"创建融资卡片失败：{str(e)}")
            await query_db.rollback()  # 异步事务提交遗留问题
            return str(e)

    @classmethod
    @time_logger
    async def get_user_card_list(cls, query_db: AsyncSession, expert_id, max_num=3):
        """
        向专家推荐用户的融资卡片
        :param query_db: 数据库句柄
        :param expert_id: 专家id
        :param max_num: 最大返回数量
        """
        # 先查询已对话用户
        exclude_user_list = []
        sqlResult = await AppChatDao.query_expert_chat_list(query_db, str(expert_id))
        for row in sqlResult:
            session, message, appuser = row
            exclude_user_list.append(session.user_id)

        exclude_user_list = list(set(exclude_user_list))

        # 查询 未对话过的 用户的融资卡片 限定发送x条
        cards = await AppFinancialCardDao.get_by_user_all(query_db, max_num, exclude_user_list=exclude_user_list)

        card_list = []

        for card in cards:
            card_info = card.card_info

            # 无公司信息的，认为是无效卡片，不返回
            if card_info.get("companyName") in [None, "", False]:
                continue

            user_obj = await AppUserDao.get_user_by_id(query_db, card.user_id)
            phonenumber = user_obj.phonenumber or ""
            encryption_phonenumber = f"{phonenumber[:3]}****{phonenumber[-4:]}" if len(phonenumber) == 11 else phonenumber
            card_data = {
                "id": card.id,
                "userId": card.user_id,
                "phonenumber": phonenumber,
                "card_info": card_info,
                "urgency_state": card.urgency_state or 0,
                "is_complete": card.is_complete or 0,
                "createTime": card.create_time.strftime("%Y-%m-%d %H:%M:%S") if card.create_time else None,
                "updateTime": card.update_time.strftime("%Y-%m-%d %H:%M:%S") if card.update_time else None,
                "status": card.status,
            }

            # 根据配置拼接卡片显示内容
            # 目前没有配置内容，先写死
            temp_data = [
                {
                    "key": "电话",
                    "value": encryption_phonenumber,
                },
                {
                    "key": "企业行业",
                    "value": card_info.get("companyIndustry", "")
                },
                {
                    "key": "资金需求",
                    "value": card_info.get("moneyNeed", "")
                },
                {
                    "key": "企业负债",
                    "value": card_info.get("companyDebt", "")
                },
                {
                    "key": "企业主负债",
                    "value": card_info.get("legalPersonDebt", "")
                }, {
                    "key": "资金需求时间",
                    "value": card_info.get("urgency", "")
                },
                {
                    "key": "可抵押资产",
                    "value": card_info.get("mortgageableAssets", "")
                },
            ]

            card_data["card_show"] = temp_data
            card_data["company_name"] = card_info.get("companyName", "")

            card_list.append(card_data)
        return card_list

    @classmethod
    @time_logger
    async def saveClickProduct(cls, db: AsyncSession, 
                               model: ClickProductReqModel, 
                               current_user: AppUserModel):
        logger.info(f"saveClickProduct start userId: {current_user.id}, model:{model}")

        try:
            # 记录用户点击产品操作
            await AppFinancialCardDao.saveClickProduct(db, model, current_user.id, current_user.phonenumber)
            await db.commit()
        except Exception as e:
            await db.rollback()
            raise e

        logger.info(f"saveClickProduct end userId: {current_user.id}")
