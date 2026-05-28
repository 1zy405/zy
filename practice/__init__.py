import uuid

from jieba.lac_small.predict import batch_size
from langchain_huggingface import HuggingFaceEndpointEmbeddings

from app.conf.meta_config import MetaConfig, ColumnConfig
from app.entities.column_info import ColumnInfo
from app.entities.column_metric import ColumnMetric
from app.entities.metric_info import MetricInfo
from app.repository.mysql.meta.meta_mysql_repository import MetaMySQLRepository
from app.repository.qdrant.metric_qdrant_repository import MetricQdrantRepository


class MetaKnowledgeService:
    def __init__(self,meta_mysql_repository: MetaMySQLRepository,
                 metric_qdrant_repository:MetricQdrantRepository,
                 embedding_client: HuggingFaceEndpointEmbeddings):
        self.meta_mysql_repository = meta_mysql_repository
        self.metric_qdrant_repository = metric_qdrant_repository
        self.embedding_client = embedding_client


    async def _save_metric_to_meta_db(self, meta_config: MetaConfig):
        metric_infos: list[MetricInfo] = []
        column_metrics: list[ColumnMetric] = []
        for metric in meta_config.metrics:
            metric_info: MetricInfo = MetricInfo(id=metric.name,
                                                 description=metric.description,
                                                 relevant_columns=metric.relevant_columns,
                                                 alias=metric.alias,
                                                 name=metric.name)
            metric_infos.append(metric_info)
            for column_id in metric.relevant_columns:
                column_metric: ColumnMetric = ColumnMetric(column_id=column_id, metric_id=metric.name)
                column_metrics.append(column_metric)
        async with self.meta_mysql_repository.session.begin():
            await self.meta_mysql_repository.save_metric_infos(metric_infos)
            await self.meta_mysql_repository.save_column_metrics(column_metrics)
        return metric_infos
    async def _save_metric_info_to_qdrant(self, metric_infos: list[MetricInfo]):
        await self.metric_qdrant_repository.ensure_collection()
        points:list[dict]=[]
        for metric_info in metric_infos:
            points.append({"id":uuid.uuid4(),"embedding_text":metric_info.name,"payloads":metric_info})
            points.append({"id":uuid.uuid4(),"embedding_text":metric_info.description,"payloads":metric_info})
            for alias in metric_info.alias:
                points.append({"id":uuid.uuid4(),"alias":alias,"payloads":metric_info})
        embedding_texts:list[str]=[point["embedding_text"] for point in points]
        ids:list[str]=[point["id"] for point in points]
        payloads:list[MetricInfo]=[point["payloads"] for point in points]
        embeddings=list[list[float]]=[]
        batch_size = 20
        for i in range(0,len(embedding_texts),batch_size):
            embedding_batch_texts=embedding_texts[i:i+batch_size]
            batch_result:list[list[float]]=await self.embedding_client.aembed_documents(embedding_batch_texts)
            embeddings.extend(batch_result)
        await self.metric_qdrant_repository.update(ids,embeddings, payloads)


