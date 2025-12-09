from config.env import HuoshanConfig
from module_app.entity.vo.app_agent_vo import KnowledgeQueryModel


class HuoshanService:

    def __init__(self):
        from volcengine.viking_knowledgebase import VikingKnowledgeBaseService

        self.service = VikingKnowledgeBaseService(
            host=HuoshanConfig.HUOSHAN_HOST,
            scheme="https", connection_timeout=HuoshanConfig.HUOSHAN_CONNECTION_TIMEOUT,
            socket_timeout=HuoshanConfig.HUOSHAN_SOCKET_TIMEOUT
        )
        self.service.set_ak(HuoshanConfig.HUOSHAN_AK)
        self.service.set_sk(HuoshanConfig.HUOSHAN_SK)

    async def query_knowledgebase(self, model: KnowledgeQueryModel):
        if not model.pre_processing :
            model.pre_processing = {
                "need_instruction": True,
                "rewrite": True,
                "messages": [
                    {
                        "role": "system",
                        "content": ""
                    },
                    {
                        "role": "user",
                        "content": model.query
                    }
                ],
                "return_token_usage": True
            }
        if not model.post_processing:
            model.post_processing = {
                "rerank_switch": True,
                "rerank_model": "Doubao-pro-4k-rerank",
                "rerank_only_chunk": False,
                #  'chunk_diffusion_count': 2,
                "retrieve_count": 10,
                #  "endpoint_id": "ep-20240725211310-b28mr",
                "chunk_group": True,
                "get_attachment_link": True
            }

        return self.service.search_knowledge(
            **model.model_dump(exclude_unset=True)
        )

huoshan_client = HuoshanService()