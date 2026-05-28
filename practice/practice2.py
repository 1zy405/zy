from langgraph.runtime import Runtime
from app.core.log import logger
from app.agent.context import DataAgentContext
from app.agent.state import DataAgentState, TableInfoState, ColumnInfoState, MetricInfoState
from app.entities.column_info import ColumnInfo
from app.entities.table_info import TableInfo


async def merge_retrieved_info(state: DataAgentState, runtime: Runtime[DataAgentContext]):
    writer = runtime.stream_writer
    writer({"type": "progress", "step": "合并召回信息", "status": "running"})
    try:
        # 处理流程
        logger.info("开始合并召回信息")
        retrieved_columns = state["retrieved_columns"]
        retrieved_metrics = state["retrieved_metrics"]
        retrieved_values = state["retrieved_values"]
        meta_mysql_repository = runtime.context["meta_mysql_repository"]
        table_infos: list[TableInfoState] = []
        retrieved_columns_map = {retrieved_column.id: retrieved_column for retrieved_column in retrieved_columns}
        for retrieved_metric in retrieved_metrics:
            columns = retrieved_metric.relevant_columns
            for column_id in columns:
                if column_id not in retrieved_columns_map:
                    column: ColumnInfo = await meta_mysql_repository.get_column_info_by_id(column_id)
                    retrieved_columns_map[column_id] = column
        for retrieved_value in retrieved_values:
            column_id = retrieved_value.id
            if column_id not in retrieved_columns_map:
                column: ColumnInfo = await meta_mysql_repository.get_column_info_by_id(column_id)
                retrieved_columns_map[column_id] = column
            if retrieved_value.value not in retrieved_columns_map[column_id].examples:
                retrieved_columns_map[column_id].examples.append(retrieved_value.value)
        table_columns_map: dict[str, list[ColumnInfo]] = {}
        for column in retrieved_columns_map.values():
            table_id = column.table_id
            if table_id not in table_columns_map:
                table_columns_map[table_id].append(column)
        for table_id in table_columns_map.keys():
            key_columns: list[ColumnInfo] = await meta_mysql_repository.get_key_columns_by_table_id(table_id)
            column_ids: list[str] = [column.id for column in table_columns_map[table_id]]
            for key_column in key_columns:
                key_column_id = key_column.id
                if key_column_id not in column_ids:
                    table_columns_map[table_id].append(key_column)

        for table_id, columns in table_columns_map.items():
            table_info: TableInfo | None = await meta_mysql_repository.get_table_info_by_id(table_id)
            column_infos = [ColumnInfoState(
                name=column.name,
                type=column.type,
                role=column.role,
                examples=column.examples,
                description=column.description,
                alias=column.alias,

            ) for column in columns]
            table_infos.append(TableInfoState(
                name=table_info.name,
                role=table_info.role,
                description=table_info.description,
                columns=column_infos

            ))
        metric_infos: list[MetricInfoState] = []
        for metric_info in retrieved_metrics:
            metric_infos.append(MetricInfoState(
                name=metric_info.name,
                description=metric_info.description,
                relevant_columns=metric_info.relevant_columns,
                alias=metric_info.alias

            ))
        writer({"type": "progress", "step": "合并召回信息", "status": "success"})
        return {'table_infos': table_infos, 'metric_infos': metric_infos}

    except Exception as e:
        writer({"type": "progress", "step": "合并召回信息", "status": "error"})
        logger.error(f"合并召回信息失败: {str(e)}")
