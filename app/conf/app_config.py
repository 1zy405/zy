from pathlib import Path

from omegaconf import OmegaConf
from dataclasses import dataclass

# @dataclass
# class Student:
#     name: str
#     age: int
#     height : float
#
# def test():
#     path = Path(__file__).parent.parent.parent / 'conf' / 'app_config.yaml'
#     # print(path)
#     context = OmegaConf.load(path)
#     schema = OmegaConf.structured(Student)
#     conf = OmegaConf.to_object(OmegaConf.merge(schema, context))
#     print(conf)
# if __name__ == '__main__':
#     test()

@dataclass
class File:
    enable: bool
    level: str
    path: str
    rotation: str
    retention: str

@dataclass
class Console:
    enable: bool
    level: str

@dataclass
class LoggingConfig:
    file: File
    console: Console

# 数据库配置
@dataclass
class DBConfig:
    host: str
    port: int
    user: str
    password: str
    database: str

@dataclass
class QdrantConfig:
    host: str
    port: int
    embedding_size: int

@dataclass
class EmbeddingConfig:
    host: str
    port: int
    model: str

@dataclass
class ESConfig:
    host: str
    port: int
    index_name: str

@dataclass
class LLMConfig:
    model_name: str
    api_key: str
    base_url: str

@dataclass
class AppConfig:
    logging: LoggingConfig
    db_meta: DBConfig
    db_dw: DBConfig
    qdrant: QdrantConfig
    embedding: EmbeddingConfig
    es: ESConfig
    llm: LLMConfig

path = Path(__file__).parents[2] / 'conf' / 'app_config.yaml'
# print(path)
context = OmegaConf.load(path)
schema = OmegaConf.structured(AppConfig)
app_config : AppConfig = OmegaConf.to_object(OmegaConf.merge(schema, context))
