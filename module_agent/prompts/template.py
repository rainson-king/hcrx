import dataclasses
import os
from datetime import datetime

from jinja2 import Environment, FileSystemLoader, select_autoescape, Template
from langchain_core.messages import SystemMessage
from langgraph.prebuilt.chat_agent_executor import AgentState

from module_agent.config.configuration import Configuration

from utils.common_util import get_sysconfig, get_redis_config

# Initialize Jinja2 environment
env = Environment(
    loader=FileSystemLoader(os.path.dirname(__file__)),
    autoescape=select_autoescape(),
    trim_blocks=True,
    lstrip_blocks=True,
)


def get_prompt_template(prompt_name: str) -> str:
    """
    Load and return a prompt template using Jinja2.

    Args:
        prompt_name: Name of the prompt template file (without .md extension)

    Returns:
        The template string with proper variable substitution syntax
    """
    try:
        template = env.get_template(f"{prompt_name}.md")
        return template.render()
    except Exception as e:
        raise ValueError(f"Error loading template {prompt_name}: {e}")


def apply_prompt_template(
        prompt_name: str, state: AgentState, configurable: Configuration = None
) -> list:
    """
    Apply template variables to a prompt template and return formatted messages.

    Args:
        prompt_name: Name of the prompt template to use
        state: Current agent state containing variables to substitute

    Returns:
        List of messages with the system prompt as the first message
    """
    # Convert state to dict for template rendering
    state_vars = {
        "CURRENT_TIME": datetime.now().strftime("%a %b %d %Y %H:%M:%S %z"),
        **state,
    }

    # Add configurable variables
    if configurable:
        state_vars.update(dataclasses.asdict(configurable))

    try:
        template = env.get_template(f"{prompt_name}.md")
        system_prompt = template.render(**state_vars)
        return [{"role": "system", "content": system_prompt}] + state["messages"]
    except Exception as e:
        raise ValueError(f"Error applying template {prompt_name}: {e}")


async def apply_template_from_redis(key: str, state: AgentState=None, configurable: Configuration = None) -> list:
    from module_app.service.app_document_service import AppDocumentService
    """
    Apply template variables to a prompt template and return formatted messages.
    """
    state_vars = {
        "CURRENT_TIME": datetime.now().strftime("%a %b %d %Y %H:%M:%S %z"),
        **(state if state else {})
    }
    if configurable:
        state_vars.update(dataclasses.asdict(configurable))
    #template_str = await get_redis_config(f"sys.{key}")
    prompt=await AppDocumentService.simple_get_prompt_by_name(key)
    if not prompt or not prompt.prompt_content:
        raise ValueError(f"Redis 中未找到键为 {key} 的模板")
    try:
        template = Template(prompt.prompt_content)
        system_prompt = template.render(**state_vars)
        if state and key == "planner":
            return [SystemMessage(system_prompt)] + [state["messages"][-1]]
        if state:
            return [SystemMessage(system_prompt)] + state["messages"]
        return [{"role": "system", "content": system_prompt}]
    except Exception as e:
        raise ValueError(f"Error applying template {key}: {e}")
