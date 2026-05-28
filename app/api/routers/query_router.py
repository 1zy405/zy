import asyncio

from fastapi import APIRouter, Depends
from starlette.responses import StreamingResponse

from app.api.dependencies import get_query_service
from app.api.schemas.query_schema import QuerySchema
from app.service.query_service import QueryService

query_router = APIRouter()



@query_router.post("/api/query")
async def query(
    query: QuerySchema,
    query_service: QueryService = Depends(get_query_service)
):
    return StreamingResponse(
        query_service.query(query.query), media_type="text/event-stream"
    )

# 通过此路由函数，首先从请求中接收了一个query，根据依赖项，创建出了一个QueryService对象
# 之后调用这个依赖项创建的Service类对象，实现了查询方法，把参数中的query进行了传入