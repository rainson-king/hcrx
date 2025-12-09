import os
from contextlib import asynccontextmanager

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

from module_agent.graph.financingagent.financing_nodes import node_call_model, \
    node_select_call_model, node_tools, should_continue, node_interrupt
from module_agent.graph.financingagent.financing_type import StateFinancingAgent   #, NodeFinancingEnum
from utils.log_util import logger


def _finalcing_build_base_graph():
    """Build and return the base state graph with all nodes and edges."""
    workflow = StateGraph(StateFinancingAgent)
    # workflow.add_node(NodeFinancingEnum.CALL_MODEL, self._node_call_model)
    # workflow .add_edge(START, "coordinator")
    # workflow .add_node("financing_coordinator_node", financing_coordinator_node)

    # workflow.add_node("coordinator", financing_coordinator_node)
    # workflow.add_edge(START, "coordinator")
    # workflow.add_edge("coordinator", END)

    workflow.add_node("node_call_model", node_call_model)
    workflow.add_node("node_select_call_model", node_select_call_model)
    workflow.add_node("node_tools", node_tools)
    workflow.add_node("node_interrupt", node_interrupt)

    workflow.add_edge(START, "node_select_call_model")
    workflow.add_edge("node_select_call_model", "node_call_model")
    workflow.add_conditional_edges(
        "node_call_model",
        should_continue,
        {
            "tools": "node_tools",
            "end": END
        }
    )

    return workflow


@asynccontextmanager
async def build_graph_finalcing_with_postgres():
    logger.debug(f'测试：{os.getenv("CHECK_POINTER_DB")}')
    async with AsyncPostgresSaver.from_conn_string(os.getenv("CHECK_POINTER_DB")) as saver:
        builder = _finalcing_build_base_graph()
        a = builder.compile(checkpointer=saver)
        yield a


def build_graph():
    """Build and return the agent workflow graph without memory."""
    # build state graph
    builder = build_graph_finalcing_with_postgres()
    return builder.compile()
