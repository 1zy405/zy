from langchain_core.output_parsers import JsonOutputParser
from langchain_core.prompts import PromptTemplate
from langgraph.runtime import Runtime

from app.agent.context import DataAgentContext
from app.agent.llm import llm
from app.agent.state import DataAgentState
from app.core.log import logger
from app.entities.value_info import ValueInfo
from app.prompt.prompt_loader import load_prompt


async def recall_value(state:DataAgentState,runtime:Runtime[DataAgentContext]):
    writer = runtime.stream_writer
    writer({"type": "progress", "step": "召回字段取值信息", "status": "running"})
    try:
        # 处理流程
        logger.info("开始召回字段取值信息")
        query = state["query"]
        keywords = state["keywords"]
        value_es_repository = runtime.context["value_es_repository"]

        # 用大模型扩展字段取值领域的关键词
        prompt = PromptTemplate(
            template = load_prompt('extend_keywords_for_value_recall'),
            input_variables=['query']
        )
        parser = JsonOutputParser()
        chain = prompt | llm |parser
        result = await chain.ainvoke({'query':query})
        keywords = list(set(keywords + result))
        retrieved_values_map :dict[str,ValueInfo] ={}
        for keyword in keywords:
            values = await value_es_repository.search(keyword)
            for value in values:
                value_id = value.id
                retrieved_values_map[value_id] = value
        retrieved_values = list(retrieved_values_map.values())
        writer({"type": "progress", "step": "召回字段取值信息", "status": "success"})
        return {"retrieved_values": retrieved_values}
    except Exception as e:
        writer({"type": "progress", "step": "召回字段取值信息", "status": "error"})
        logger.error(f"召回字段取值信息失败: {str(e)}")

