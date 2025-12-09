from module_agent.config.tools import SELECTED_RAG_PROVIDER, RAGProvider
from module_agent.rag.ragflow import RAGFlowProvider
from module_agent.rag.retriever import Retriever


def build_retriever() -> Retriever | None:
    if SELECTED_RAG_PROVIDER == RAGProvider.RAGFLOW.value:
        return RAGFlowProvider()
    elif SELECTED_RAG_PROVIDER:
        raise ValueError(f"Unsupported RAG provider: {SELECTED_RAG_PROVIDER}")
    return None
