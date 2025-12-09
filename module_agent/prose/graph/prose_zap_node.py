from langchain.schema import HumanMessage, SystemMessage

from module_agent.graph.nodes import get_prompt
from module_agent.llms.llm import get_llm_by_type
from module_agent.prose.graph.state import ProseState
from utils.log_util import logger
from config.env import LangfuseConfig
from langfuse import Langfuse, get_client
from langfuse.langchain import CallbackHandler

# langfuse = Langfuse(
#     secret_key=LangfuseConfig.LANGFUSE_SECRET_KEY,
#     public_key=LangfuseConfig.LANGFUSE_PUBLIC_KEY,
#     host=LangfuseConfig.LANGFUSE_BASE_URL
# )
#
# langfuse_handler = CallbackHandler()

async def prose_zap_node(state: ProseState):
    logger.info("Generating prose zap content...")
    model = await get_llm_by_type("zap")
    prompt = await get_prompt("prose_zap")
    human_prompt = await get_prompt(
        "prose_zap.human",
        f"对于这段文本: {state['content']}.\n你必须遵守以下指令: {state['command']}",
        content=state["content"],
        command=state["command"],
    )
    prose_content = await model.ainvoke(
        [SystemMessage(content=prompt), HumanMessage(content=human_prompt)],

    )
    logger.info(f"prose_content: {prose_content}")
    return {"output": prose_content.content}
