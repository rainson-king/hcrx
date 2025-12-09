from langgraph.graph import MessagesState

from module_agent.prompts.planner_model import Plan
from module_agent.rag.retriever import Resource


class State(MessagesState):
    """State for the agent system, extends MessagesState with next field."""

    # Runtime Variables
    locale: str = "en-US"
    observations: list[str] = []
    resources: list[Resource] = []
    plan_iterations: int = 0
    current_plan: Plan | str = None
    prompt_report: str = ""
    reflection_report: str = ""
    reflection_message:list = []
    final_report: str = ""
    document_type:str = ''
    document_requirements:str = ''
    user_requirement: str = ""
    auto_accepted_plan: bool = False
    enable_background_investigation: bool = True
    background_investigation_results: str = None
    deep_research: bool = True
    deep_search: bool = False
    network_query: bool = False
    document_id: str = "",
    document_version_id: str = ""
    document_name: str = ""
    review_degree: str = "均势"
    review_stance: str = "中立"
    service_error: str = ""
    document_all_contract: str = ""
