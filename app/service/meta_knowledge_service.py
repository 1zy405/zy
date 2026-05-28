import uuid
from dataclasses import asdict
from pathlib import Path

from langchain_huggingface import HuggingFaceEndpointEmbeddings
from omegaconf import OmegaConf

from app.conf.app_config import AppConfig
from app.conf.meta_config import MetaConfig, ColumnConfig
from app.entities.column_info import ColumnInfo
from app.entities.column_metric import ColumnMetric
from app.entities.metric_info import MetricInfo
from app.entities.table_info import TableInfo
from app.entities.value_info import ValueInfo
from app.repository.es.value_es_repository import ValueESRepository
from app.repository.mysql.dw.dw_mysql_repository import DWMySQLRepository
from app.repository.mysql.meta.meta_mysql_repository import MetaMySQLRepository
from app.repository.qdrant.column_qdrant_repository import ColumnQdrantRepository
from app.repository.qdrant.metric_qdrant_repository import MetricQdrantRepository


class MetaKnowledgeService:
    def __init__(self,
                 dw_mysql_repository: DWMySQLRepository,
                 meta_mysql_repository: MetaMySQLRepository,
                 column_qdrant_repository: ColumnQdrantRepository,
                 embedding_client: HuggingFaceEndpointEmbeddings,
                 value_es_repository: ValueESRepository,
                 metric_qdrant_repository: MetricQdrantRepository):
        self.dw_mysql_repository = dw_mysql_repository
        self.meta_mysql_repository = meta_mysql_repository
        self.column_qdrant_repository = column_qdrant_repository
        self.embedding_client = embedding_client
        self.value_es_repository = value_es_repository
        self.metric_qdrant_repository = metric_qdrant_repository

    """
    async def _save_tables_to_meta_db(self, meta_config: MetaConfig) -> list[ColumnInfo]:
        # 用来作为TableInfo数据的载体
        table_infos: list[TableInfo] = []
        # 用来作为ColumnInfo数据的载体
        column_infos: list[ColumnInfo] = []

        # 分析meta_config数据，提取其中的tables和columns
        for table in meta_config.tables:
            # 定义一个载体，承接每一个TableInfo对象
            table_info: TableInfo = TableInfo(
                id=table.name,
                name=table.name,
                role=table.role,
                description=table.description
            )
            # 在表信息列表中追加每一项
            table_infos.append(table_info)
            # 调用dw的Repository层服务，实现表层面的字段类型获取
            columns_type: dict = await self.dw_mysql_repository.get_column_types(table.name)

            # 进入下一层的循环，处理column维度的信息
            for column in table.columns:
                # 从字段的维度处理，获取每个字段的取值实例
                values = await self.dw_mysql_repository.get_column_values(table.name, column.name)
                # 定义出存放单条column数据的载体
                column_info: ColumnInfo = ColumnInfo(
                    id=f"{table.name}.{column.name}",
                    name=column.name,
                    type=columns_type[column.name],
                    role=column.role,
                    examples=values,
                    description=column.description,
                    alias=column.alias,
                    table_id=table.name
                )
                # 实现column_info列表的值追加
                column_infos.append(column_info)
        # print(table_infos)
        # print("————————————————————————————————————————")
        # print(column_infos)

        # 目前有table_infos是存储TableInfo数据的列表
        # column_infos是存储ColumnInfo数据的列表
        async with self.meta_mysql_repository.session.begin():
            await self.meta_mysql_repository.save_table_infos(table_infos)
            await self.meta_mysql_repository.save_column_infos(column_infos)
        return column_infos

    async def _save_column_info_to_qdrant(self, column_infos: list[ColumnInfo]):
        # 确认Qdrant中是否存在着所需要的集合（collection）
        await self.column_qdrant_repository.ensure_collection()
        # 开始构建数据的输入
        # 构建points载体，承接id，待向量化的文本，元数据信息
        points: list[dict] = []
        for column_info in column_infos:
            points.append(
                {
                    "id": uuid.uuid4(),
                    "embedding_text": column_info.name,
                    "payloads": column_info
                }
            )
            points.append(
                {
                    "id": uuid.uuid4(),
                    "embedding_text": column_info.description,
                    "payloads": column_info
                }
            )
            for alia in column_info.alias:
                points.append(
                    {
                        "id": uuid.uuid4(),
                        "embedding_text": alia,
                        "payloads": column_info
                    }
                )
        # 完成了points的构建
        # 进行points['embedding_text']的向量化处理
        embeddings: list[list[float]] = []
        embedding_texts: list[str] = [point['embedding_text'] for point in points]
        ids: list[str] = [point['id'] for point in points]
        payloads = [point['payloads'] for point in points]

        # embeddings 列表的装填，这里使用到了批处理的方式
        batch_size = 20
        for i in range(0, len(embedding_texts), batch_size):
            embedding_batch_texts = embedding_texts[i:i + batch_size]
            batch_embeddings: list[list[float]] = await self.embedding_client.aembed_documents(embedding_batch_texts)
            embeddings.extend(batch_embeddings)
        # 实现了embeddings值的填充

        await self.column_qdrant_repository.update(ids, embeddings, payloads)

    async def _save_value_info_to_es(self, meta_config: MetaConfig, column_infos: list[ColumnInfo]):
        # 需要遍历meta_config中的column信息，提出其中sync为True的信息，作为后续需要的数据
        # 数据是meta_config
        column2sync: dict[str, bool] = {}
        for table in meta_config.tables:
            for column in table.columns:
                column2sync[f"{table.name}.{column.name}"] = column.sync
        value_infos: list[ValueInfo] = []
        for column_info in column_infos:
            sync = column2sync[column_info.id]
            if sync:
                table_name = column_info.table_id
                colmn_name = column_info.name
                values: list[str] = await self.dw_mysql_repository.get_full_column_values(table_name=table_name,
                                                                                          column_name=colmn_name)
                for value in values:
                    value_info: ValueInfo = ValueInfo(
                        id=f"{column_info.id}.{value}",
                        value=value,
                        column_id=column_info.id
                    )
                    value_infos.append(value_info)
        await self.value_es_repository.index(value_infos)
    """

    async def _save_metric_to_meta_db(self, meta_config: MetaConfig) -> list[MetricInfo]:
        # 定义出一些载体，存放数据
        metric_infos: list[MetricInfo] = []
        column_metrics: list[ColumnMetric] = []
        # 目前只有meta_config作为可使用的数据
        for metric in meta_config.metrics:
            metric_info: MetricInfo = MetricInfo(
                id=metric.name,
                name=metric.name,
                description=metric.description,
                relevant_columns=metric.relevant_columns,
                alias=metric.alias
            )
            metric_infos.append(metric_info)
            for column_id in metric.relevant_columns:
                column_metric: ColumnMetric = ColumnMetric(
                    column_id=column_id,
                    metric_id=metric.name
                )
                column_metrics.append(column_metric)
            # 已完成了metric_infos、column_metrics的数据装填
            # 将构造好的数据写入到数据库中
        async with self.meta_mysql_repository.session.begin():
            await self.meta_mysql_repository.save_metric_infos(metric_infos)
            await self.meta_mysql_repository.save_column_metrics(column_metrics)

        return metric_infos

    async def _save_metric_info_to_qdrant(self, metric_infos: list[MetricInfo]):
        # 确认是否存在该集合
        await self.metric_qdrant_repository.ensure_collection()
        # 构建points数据（id，embedding_text，payloads）
        points: list[dict] = []
        for metric_info in metric_infos:
            points.append(
                {
                    "id": uuid.uuid4(),
                    "embedding_text": metric_info.name,
                    "payloads": metric_info
                }
            )
            points.append(
                {
                    "id": uuid.uuid4(),
                    "embedding_text": metric_info.description,
                    "payloads": metric_info
                }
            )
            for alia in metric_info.alias:
                points.append(
                    {
                        "id": uuid.uuid4(),
                        "embedding_text": alia,
                        "payloads": metric_info
                    }
                )
        # 进行向量化处理
        embedding_texts: list[str] = [point['embedding_text'] for point in points]
        ids: list[str] = [point['id'] for point in points]
        payloads: list[MetricInfo] = [point['payloads'] for point in points]

        # 批处理向量化
        embeddings: list[list[float]] = []
        batch_size = 20
        for i in range(0, len(embedding_texts), batch_size):
            # 取出这次批处理会处理的embedding_texts
            embedding_batch_texts = embedding_texts[i:i + batch_size]
            # 批量向量化
            batch_result: list[list[float]] = await self.embedding_client.aembed_documents(embedding_batch_texts)
            embeddings.extend(batch_result)
        # 调用Repository服务，实现数据装填
        await self.metric_qdrant_repository.update(ids, embeddings, payloads)

    async def builder(self, path: Path):
        context = OmegaConf.load(path)
        schema = OmegaConf.structured(MetaConfig)
        meta_config: MetaConfig = OmegaConf.to_object(OmegaConf.merge(schema, context))
        # print(conf)
        # await self.meta_mysql_repository.print_hello()
        # 会在这里编写主要的业务逻辑
        # 1.去填充MySQL元数据库中的数据信息
        # column_infos = await self._save_tables_to_meta_db(meta_config)

        # 2.Qdrant数据的装填,装填column部分
        # await self._save_column_info_to_qdrant(column_infos)

        # 3.同步ES中的全文索引信息
        # await self._save_value_info_to_es(meta_config, column_infos)

        # 4.同步指标信息到meta数据库中
        metric_infos = await self._save_metric_to_meta_db(meta_config)

        # 5.同步指标信息到Qdrant中
        await self._save_metric_info_to_qdrant(metric_infos)
