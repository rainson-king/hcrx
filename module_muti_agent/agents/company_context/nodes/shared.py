from typing import Dict, Any, List, Tuple, Optional
from module_muti_agent.agents.state import AgentState


def need_confirm_company_state(state: AgentState) -> bool:
    if not state.company_name:
        return False
    if state.company_confirmed is None:
        return True
    return state.company_confirmed is False
