import yaml
from langchain_core.output_parsers import JsonOutputParser
from langchain_core.prompts import PromptTemplate
from langgraph.runtime import Runtime

from app.agent.context import DataAgentContext
from app.agent.llm import llm
from app.agent.state import DataAgentState
from app.core.log import logger
from app.prompt.prompt_loader import load_prompt


async def filter_table(state:DataAgentState,runtime:Runtime[DataAgentContext]):
    writer = runtime.stream_writer
    writer({"type": "progress", "step": "过滤表格信息", "status": "running"})
    try:
        # 处理流程
        # 目的：过滤掉检索出的不需要的表信息
        table_infos = state['table_infos']
        query = state['query']

        # 定义大模型服务，得到result结果
        prompt = PromptTemplate(
            template=load_prompt('filter_table_info'),
            input_variables=['query','table_infos']
        )
        # 利用模型输出过滤table_infos
        # {
        #   'fact_order':['order_amount', 'region_id'],
        #   'dim_region':['region_id', 'region_name']
        # }

        parser = JsonOutputParser()
        chain = prompt | llm | parser
        result = await chain.ainvoke({"query":query,"table_infos":yaml.dump(table_infos, allow_unicode=True, sort_keys=False)})

        # 先去遍历table_infos，剔除掉不包含在result中的表
        for table_info in table_infos[:]:
            if table_info['name'] not in result:
                table_infos.remove(table_info)
            # 遍历其中的字段，剔除掉不需要的字段信息
            else:
                selected_columns = result[table_info['name']]
                for column in table_info['columns'][:]:
                    # 获取到column中的name，去看是否在selected_columns 中
                    # 不在就剔除，在就保留
                    column_name = column['name']
                    if column_name not in selected_columns:
                        table_info["columns"].remove(column)

        logger.info("开始过滤表格信息")
        writer({"type": "progress", "step": "过滤表格信息", "status": "success"})
        return {'table_infos':table_infos}

    except Exception as e:
        writer({"type": "progress", "step": "过滤表格信息", "status": "error"})
        logger.error(f"过滤表格信息失败: {str(e)}")
        raise

