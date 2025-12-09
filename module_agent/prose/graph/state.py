from langgraph.graph import MessagesState


class ProseState(MessagesState):
    """State for the prose generation."""

    # The content of the prose
    content: str = ""

    # Prose writer option: continue, improve, shorter, longer, fix, zap
    option: str = ""

    # The user custom command for the prose writer
    command: str = ""

    #风险点
    risks: list[dict]=[]

    # Output
    output: str = ""

    # 审查成都件
    review_degree: str = "均势"

    # 审查立场
    review_stance: str = "中立"