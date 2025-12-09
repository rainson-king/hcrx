from typing import Dict, Any

from langchain_core.tools import StructuredTool
from langgraph.prebuilt import create_react_agent

from module_agent.prompts.template import apply_template_from_redis


# Create agents using configured LLM types
async def create_agent(llm, agent_name: str, agent_type: str, tools: list, prompt_template: str, database_ids: list):
    """Factory function to create agents with consistent configuration."""

    # 包装工具函数，注入user_id
    def modify_tool(tool: StructuredTool) -> StructuredTool:
        if tool.name == "query_documents_wrapper":
            # 创建新函数，自动绑定user_id
            async def wrapped_func(*args, **kwargs):
                kwargs["knowledge_base_ids"] = database_ids
                return await tool.coroutine(*args, **kwargs)

            # 返回完全重构的工具
            return StructuredTool(
                name=tool.name,
                description=tool.description,
                func=wrapped_func,
                coroutine=wrapped_func,
                args_schema=tool.args_schema,
                return_direct=tool.return_direct
            )
        return tool

    wrapped_tools = [modify_tool(tool) for tool in tools]

    async def app_template(state):
        return await apply_template_from_redis(prompt_template, state)

    return create_react_agent(name=agent_name, model=llm, tools=wrapped_tools, prompt=app_template)