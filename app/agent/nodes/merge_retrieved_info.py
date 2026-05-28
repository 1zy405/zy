from langgraph.runtime import Runtime

from app.agent.context import DataAgentContext
from app.agent.state import DataAgentState, TableInfoState, ColumnInfoState, MetricInfoState
from app.core.log import logger
from app.entities.column_info import ColumnInfo
from app.entities.table_info import TableInfo


async def merge_retrieved_info(state:DataAgentState,runtime:Runtime[DataAgentContext]):
    writer = runtime.stream_writer
    writer({"type": "progress", "step": "合并召回信息", "status": "running"})
    try:
        # 处理流程
        logger.info("开始合并召回信息")
        retrieved_columns = state['retrieved_columns']
        retrieved_metrics = state['retrieved_metrics']
        retrieved_values = state['retrieved_values']

        meta_mysql_repository = runtime.context['meta_mysql_repository']
        # 1.从retrieved_metrics和retrieved_values中提取出retrieved_columns里面暂时不包含的字段数据信息
        # 这么做主要是为了补齐全部所需的字段信息
        table_infos:list[TableInfoState] =[]

        retrieved_columns_map ={retrieved_column.id: retrieved_column for retrieved_column in retrieved_columns}
        for retrieved_metric in retrieved_metrics:
            columns = retrieved_metric.relevant_columns
            for column_id in columns:
                if column_id not in retrieved_columns_map:
                    # column.id 作为column_info表的主键
                    column: ColumnInfo = await meta_mysql_repository.get_column_info_by_id(column_id)
                    retrieved_columns_map[column_id] = column

        for retrieved_value in retrieved_values:
            column_id = retrieved_value.column_id
            if column_id not in retrieved_columns_map:
                column : ColumnInfo = await meta_mysql_repository.get_column_info_by_id(column_id)
                retrieved_columns_map[column_id] = column
            # 将value值插入到column.examples中，补齐生成SQL所需的字段取值示例
            if retrieved_value.value not in retrieved_columns_map[column_id].examples:
                retrieved_columns_map[column_id].examples.append(retrieved_value.value)
        #2.构造表数据的存储载体，字典形式，key是table_id，value是lisyt[ColumnInfo]
        table_columns_map :dict[str,list[ColumnInfo]] = {}

        for column in retrieved_columns_map.values():
            table_id = column.table_id
            if table_id not in table_columns_map:
                table_columns_map[table_id] = []
            table_columns_map[table_id].append(column)

        #3.对table_columns_map进行主外键的补充
        # 我们有table_id -> 调用SQLAlchemy服务，去查询当前这个table中 role为（primary 和 foreign）的列信息
        for table_id in table_columns_map.keys():
            # 根据当前的这个表id，去获取到表中主键外键的列信息
            key_columns : list[ColumnInfo] = await meta_mysql_repository.get_key_columns_by_table_id(table_id)
            # columns 表示当前这个key下的全部ColumnInfo数据
            column_ids : list[str] = [ column.id for column in table_columns_map[table_id]]
            for key_column in key_columns:
                key_column_id = key_column.id
                if key_column_id not in column_ids:
                    table_columns_map[table_id].append(key_column)

        #4.构造状态值进行返回
        # 现在可以使用的数据是table_columns_map :dict[str,list[ColumnInfo]]
        # 通过table_id 去查找对应的table_info表中的信息
        for table_id ,columns in table_columns_map.items():
            table_info: TableInfo | None = await meta_mysql_repository.get_table_info_by_id(table_id)
            column_infos = [ColumnInfoState(
                name= column.name,
                type = column.type,
                role = column.role,
                examples = column.examples,
                description = column.description,
                alias = column.alias,
            ) for column in columns]
            table_infos.append(TableInfoState(
                name = table_info.name,
                role = table_info.role,
                description = table_info.description,
                columns = column_infos
            ))

        metric_infos : list[MetricInfoState] = []
        for metric_info in retrieved_metrics:
            metric_infos.append(
                MetricInfoState(
                    name = metric_info.name,
                    description = metric_info.description,
                    relevant_columns = metric_info.relevant_columns,
                    alias = metric_info.alias
                )
            )
        writer({"type": "progress", "step": "合并召回信息", "status": "success"})
        return {'table_infos':table_infos,'metric_infos':metric_infos}

    except Exception as e:
        writer({"type": "progress", "step": "合并召回信息", "status": "error"})
        logger.error(f"合并召回信息失败: {str(e)}")

