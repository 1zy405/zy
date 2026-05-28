import yaml
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate
from langgraph.runtime import Runtime

from app.agent.context import DataAgentContext
from app.agent.llm import llm
from app.agent.state import DataAgentState
from app.core.log import logger
from app.prompt.prompt_loader import load_prompt


async def correct_sql(state:DataAgentState,runtime:Runtime[DataAgentContext]):
    writer = runtime.stream_writer
    writer({"type": "progress", "step": "校正SQL", "status": "running"})
    try:
        # 处理流程
        # 如果进入此节点，说明sql语句报错了，需要在该节点进行校正
        error = state['error']
        sql = state['sql']
        query = state['query']
        table_infos = state['table_infos']
        metric_infos = state['metric_infos']
        date_info = state['date_info']
        db_info = state['db_info']

        prompt = PromptTemplate(
            template = load_prompt('correct_sql'),
            input_variables = ['error', 'sql', 'query', 'table_infos', 'metric_infos', 'date_info', 'db_info']
        )

        parser = StrOutputParser()

        chain = prompt | llm | parser

        result = await chain.ainvoke(
            {"query": query,
             "table_infos": yaml.dump(table_infos, allow_unicode=True, sort_keys=False),
             "metric_infos": yaml.dump(metric_infos, allow_unicode=True, sort_keys=False),
             "date_info": yaml.dump(date_info, allow_unicode=True, sort_keys=False),
             "db_info": yaml.dump(db_info, allow_unicode=True, sort_keys=False),
             "error" : error,
             "sql": sql
             })

        logger.info("开始校正SQL")
        writer({"type": "progress", "step": "校正SQL", "status": "success"})
        return {'sql':result}

    except Exception as e:
        writer({"type": "progress", "step": "校正SQL", "status": "error"})
        logger.error(f"校正SQL失败: {str(e)}")

