import asyncio

from langchain_huggingface import HuggingFaceEndpointEmbeddings

from app.conf.app_config import EmbeddingConfig, app_config


class EmbeddingClientManager:
    def __init__(self, embedding_config : EmbeddingConfig):
        self.embedding_config = embedding_config
        self.client : HuggingFaceEndpointEmbeddings | None = None

    def _get_url(self):
        return f"http://{self.embedding_config.host}:{self.embedding_config.port}"

    def init(self):
        self.client = HuggingFaceEndpointEmbeddings(model=self._get_url())


embedding_client_manager = EmbeddingClientManager(app_config.embedding)

if __name__ == '__main__':
    embedding_client_manager.init()
    client = embedding_client_manager.client
    # result = client.embed_query("哈哈")
    # result = client.embed_documents(["哈哈","不许哈哈"])
    # print(result[0][:3])
    # print(result[1][:3])
    async def test():
        result = await client.aembed_query("哈哈")
        print(result[:3])

    asyncio.run(test())