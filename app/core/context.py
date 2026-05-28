from contextvars import ContextVar

request_id_ctx_var = ContextVar("request_id", default="1")
# 在处理异步多用户的时候，可以创建一个ContextVar对象，实现对于不同请求的隔离
# 为当前这个请求创建一个request-id，这个request-id会在本次的调用中一直存在
