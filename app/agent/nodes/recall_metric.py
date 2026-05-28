from langchain_core.output_parsers import JsonOutputParser
from langchain_core.prompts import PromptTemplate
from langgraph.runtime import Runtime

from app.agent.context import DataAgentContext
from app.agent.llm import llm
from app.agent.state import DataAgentState
from app.core.log import logger
from app.entities.metric_info import MetricInfo
from app.prompt.prompt_loader import load_prompt


async def recall_metric(state:DataAgentState,runtime:Runtime[DataAgentContext]):
    writer = runtime.stream_writer
    writer({"type": "progress", "step": "召回指标信息", "status": "running"})
    try:
        # 处理流程
        logger.info("开始召回指标信息")
        query =state['query']
        keywords = state['keywords']

        metric_qdrant_repository = runtime.context['metric_qdrant_repository']
        embedding_client = runtime.context['embedding_client']

        # 用大模型处理query，进行关键词的扩展
        prompt = PromptTemplate(
            template = load_prompt('extend_keywords_for_metric_recall'),
            input_variables=['query']
        )

        parser = JsonOutputParser()

        chain = prompt | llm | parser

        result = await chain.ainvoke({'query':query})
        keywords = list(set(keywords + result))
        # 进行指标的检索
        retrieved_metrics_map : dict[str,MetricInfo] = {}
        for keyword in keywords:
            # 给这条keyword进行向量化处理
            embedding = await embedding_client.aembed_query(keyword)
            metrics = await metric_qdrant_repository.search(embedding)
            for metric in metrics:
                metric_id = metric.id
                if metric_id not in retrieved_metrics_map:
                    retrieved_metrics_map[metric_id] = metric
        # 构造状态值，进行返回
        retrieved_metrics = list(retrieved_metrics_map.values())
        writer({"type": "progress", "step": "召回指标信息", "status": "success"})
        return {"retrieved_metrics":retrieved_metrics}
    except Exception as e:
        writer({"type": "progress", "step": "召回指标信息", "status": "error"})
        logger.error(f"召回指标信息失败: {str(e)}")
        raise

