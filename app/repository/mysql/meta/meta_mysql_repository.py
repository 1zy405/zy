from sqlalchemy.ext.asyncio import AsyncSession
from app.entities.metric_info import MetricInfo
from app.entities.column_info import ColumnInfo
from app.entities.table_info import TableInfo
from app.repository.mysql.meta.mappers.column_info_mapper import ColumnInfoMapper
from app.repository.mysql.meta.mappers.table_info_mapper import TableInfoMapper
from app.repository.mysql.meta.mappers.column_metric_mapper import ColumnMetricMapper
from app.repository.mysql.meta.mappers.metric_info_mapper import MetricInfoMapper
from app.entities.column_metric import ColumnMetric
from app.models.table_info_mysql import TableInfoMySQL
from app.models.column_info_mysql import ColumnInfoMySQL
from sqlalchemy import text
class MetaMySQLRepository:
    def __init__(self,session : AsyncSession):
        self.session = session

    # async def print_hello(self):
    #     print('哈喽')
    async def save_table_infos(self, table_infos:list[TableInfo]):
        # 将我们的TableInfo转化为TableInfoMySQL
        models = [TableInfoMapper.to_model(table_info) for table_info in table_infos]
        # 执行SQLAlchemy的方法，实现模型类的处理
        self.session.add_all(models)

    async def save_column_infos(self, column_infos:list[ColumnInfo]):
        models = [ColumnInfoMapper.to_model(column_info) for column_info in column_infos]
        self.session.add_all(models)

    async def save_metric_infos(self, metric_infos: list[MetricInfo]):
        models = [MetricInfoMapper.to_model(metric_info) for metric_info in metric_infos]
        self.session.add_all(models)

    async def save_column_metrics(self, column_metrics: list[ColumnMetric]):
        models = [ColumnMetricMapper.to_model(column_metric) for column_metric in column_metrics]
        self.session.add_all(models)

    async def get_table_info_by_id(self, table_id: str):
        result: TableInfoMySQL | None = await self.session.get(TableInfoMySQL, table_id)
        if result:
            return TableInfoMapper.to_entity(result)
        return None

    async def get_key_columns_by_table_id(self, table_id: str) -> list[ColumnInfo]:
        # 构造sql
        sql = '''
        select * from column_info
            where table_id = :table_id
            and role in ('primary_key','foreign_key')
        '''
        # 调用该条sql
        result = await self.session.execute(text(sql), {'table_id': table_id})
        # 承接result的结果
        return [ColumnInfo(**row) for row in result.mappings().fetchall()]

    async def get_column_info_by_id(self, column_id):
        # 使用SQLAlchemy的get，传入MySQL实体类和主键值，实现查询
        result: ColumnInfoMySQL | None = await self.session.get(ColumnInfoMySQL, column_id)
        if result:
            return ColumnInfoMapper.to_entity(result)
        return None