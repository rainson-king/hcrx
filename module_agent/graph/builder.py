import os
from contextlib import asynccontextmanager

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

from module_agent.graph.types import State
from module_agent.graph.nodes import (
    coordinator_node,
    planner_node,
    reporter_node,
    research_team_node,
    researcher_node,
    coder_node,
    human_feedback_node,
    background_investigation_node, document_all_contract_node,
)
from utils.log_util import logger

def _build_base_graph():
    """Build and return the base state graph with all nodes and edges."""
    builder = StateGraph(State)
    builder.add_edge(START, "coordinator")
    builder.add_node("coordinator", coordinator_node)
    builder.add_node("background_investigator", background_investigation_node)
    builder.add_node("planner", planner_node)
    builder.add_node("reporter", reporter_node)
    builder.add_node("document_contract", document_all_contract_node)
    # builder.add_node("prompt_reporter", prompt_reporter_node)
    builder.add_node("research_team", research_team_node)
    builder.add_node("researcher", researcher_node)
    builder.add_node("coder", coder_node)
    builder.add_node("human_feedback", human_feedback_node)
    builder.add_edge("reporter", END)
    return builder

@asynccontextmanager
async def build_graph_with_postgres():
    from config.database import async_engine
    # check_pointer_pool = AsyncConnectionPool(
    #     conninfo=os.getenv("CHECK_POINTER_DB"),
    #       max_size=int(os.getenv("CHECKPOINTER_POOL_SIZE", "3"))
    # )
    logger.debug(f'测试：{os.getenv("CHECK_POINTER_DB")}')
    async with AsyncPostgresSaver.from_conn_string(os.getenv("CHECK_POINTER_DB")) as saver:
        builder = _build_base_graph()
        a= builder.compile(checkpointer=saver)
        yield a





def build_graph():
    """Build and return the agent workflow graph without memory."""
    # build state graph
    builder = _build_base_graph()
    return builder.compile()
