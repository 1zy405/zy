# 用来定义所有节点中都会使用的llm
from langchain.chat_models import init_chat_model

from app.conf.app_config import app_config

llm = init_chat_model(
    model_provider = 'openai',
    model = app_config.llm.model_name,
    api_key = app_config.llm.api_key,
    base_url = app_config.llm.base_url,
    temperature = 0
)