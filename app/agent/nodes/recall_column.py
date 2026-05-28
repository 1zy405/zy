from langchain_core.output_parsers import JsonOutputParser
from langchain_core.prompts import PromptTemplate
from langgraph.runtime import Runtime

from app.agent.context import DataAgentContext
from app.agent.llm import llm
from app.agent.state import DataAgentState
from app.core.log import logger
from app.entities.column_info import ColumnInfo
from app.prompt.prompt_loader import load_prompt


async def recall_column(state:DataAgentState,runtime:Runtime[DataAgentContext]):
    writer = runtime.stream_writer
    writer({"type": "progress", "step": "召回字段信息", "status": "running"})
    try:
        # 处理流程
        logger.info("开始召回字段信息")
        # 此节点用来获取Qdrant中的字段信息
        # 使用Qdrant的数据连接服务
        query = state['query']
        keywords = state['keywords']
        column_qdrant_repository = runtime.context['column_qdrant_repository']
        embedding_client = runtime.context["embedding_client"]

        # 用大模型扩展了一下关键词列表
        prompt = PromptTemplate(
            template = load_prompt('extend_keywords_for_column_recall'),
            input_variables=["query"]
        )

        parser = JsonOutputParser()

        chain = prompt | llm | parser
        result = await chain.ainvoke({"query":query})
        # result : list
        keywords = list(set(keywords + result))
        # 关键词用在哪呢？？？ -> 用来检索
        # 怎么做？ 把每个关键词都给向量化，使用数据连接服务去查
        # 定义出了存储数据的载体 -> 为避免重复，使用key-value的形式存储
        retrieved_columns_map : dict[str,ColumnInfo] = {}
        for keyword in keywords:
            # 给单独的这个keyword进行向量化处理
            embedding = await embedding_client.aembed_query(keyword)
            # 使用这个向量数据，去Qdrant的column集合里面去进行匹配
            columns :list[ColumnInfo] = await column_qdrant_repository.search(embedding)
            for column in columns:
                column_id = column.id
                if column_id not in retrieved_columns_map:
                    retrieved_columns_map[column_id] = column
        # 提取retrieved_columns_map中的 value -> 放入另外一个数据类型为list[ColumnInfo]的载体 retrieved_columns
        retrieved_columns = list(retrieved_columns_map.values())
        writer({"type": "progress", "step": "召回字段信息", "status": "success"})
        return {"retrieved_columns": retrieved_columns}

    except Exception as e:
        writer({"type": "progress", "step": "召回字段信息", "status": "error"})
        logger.error(f"召回字段信息失败: {str(e)}")
        raise

