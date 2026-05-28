from langgraph.runtime import Runtime

from app.agent.context import DataAgentContext
from app.agent.state import DataAgentState
from app.core.log import logger

async def execute_sql(state:DataAgentState,runtime:Runtime[DataAgentContext]):
    writer = runtime.stream_writer
    writer({"type": "progress", "step": "执行SQL", "status": "running"})
    try:
        # 处理流程
        # 任务：在数据仓库中执行sql
        sql = state['sql']
        dw_mysql_repository = runtime.context['dw_mysql_repository']
        result = await dw_mysql_repository.execute_sql(sql)

        logger.info("开始执行SQL")
        writer({"type": "progress", "step": "执行SQL", "status": "success"})
        writer({"type":"result","data":result})

    except Exception as e:
        writer({"type": "progress", "step": "执行SQL", "status": "error"})
        logger.error(f"执行SQL失败: {str(e)}")

