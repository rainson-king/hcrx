from langchain.schema import HumanMessage, SystemMessage

from module_agent.config.agents import AGENT_LLM_MAP
from module_agent.graph.nodes import get_prompt
from module_agent.llms.llm import get_llm_by_type
from module_agent.prompts.template import get_prompt_template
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

async def prose_fix_node(state: ProseState):
    logger.info("Generating prose fix content...")
    prompt = await get_prompt("prose_fix")
    model = await get_llm_by_type("prose_fix")
    prose_content = await model.ainvoke(
        [
            SystemMessage(content=prompt),
            HumanMessage(content=f"现有文本是: {state['content']}"),
        ]
    )
    logger.info(f"prose_content: {prose_content}")
    return {"output": prose_content.content}
