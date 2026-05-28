from datetime import datetime

from langgraph.runtime import Runtime

from app.agent.context import DataAgentContext
from app.agent.state import DataAgentState,DateInfoState
from app.core.log import logger


async def add_extra_context(state:DataAgentState,runtime:Runtime[DataAgentContext]):
    writer = runtime.stream_writer
    writer({"type": "progress", "step": "添加额外上下文信息", "status": "running"})
    try:
        # 处理流程
        # 获取数据仓库的repository服务
        dw_mysql_repository = runtime.context['dw_mysql_repository']
        # 获取日期
        # today: 年、月、日、时、分、秒、毫秒
        today = datetime.today()
        # date：年-月-日
        date = today.strftime("%Y-%m-%d")
        # weekday：星期几
        weekday = today.strftime("%A")
        # quarter :Qn (Q1,Q2..)
        quarter = f"Q{(today.month - 1) // 3 + 1}"
        date_info = DateInfoState(
            date = date,
            weekday = weekday,
            quarter = quarter
        )
        db_info = await dw_mysql_repository.get_db_info()

        logger.info("开始添加额外上下文信息")
        writer({"type": "progress", "step": "添加额外上下文信息", "status": "success"})
        return {"date_info":date_info,"db_info":db_info}
    except Exception as e:
        writer({"type": "progress", "step": "添加额外上下文信息", "status": "error"})
        logger.error(f"添加额外上下文信息失败: {str(e)}")

if __name__ == "__main__":
    today = datetime.today()
    date = today.strftime("%Y-%m-%d")
    weekday = today.strftime("%A")
    # 季度 1-3 第一季度，4-6 第二季度，7-9 第三季度，10-12 第四个季度
    quarter = f"Q{(today.month -1) //3 +1}"
    # print(today)
    print(date)
    print(weekday)
    print(quarter)