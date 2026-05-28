# 此脚本用于启动元数据构建的流程
# 此脚本通过命令行参数的方式启动
import asyncio
from argparse import ArgumentParser
from pathlib import Path

from omegaconf import OmegaConf

from app.clients.embedding_client_manager import embedding_client_manager
from app.clients.es_client_manager import es_client_manager
from app.clients.mysql_client_manager import dw_mysql_client_manager, meta_mysql_client_manager
from app.clients.qdrant_client_manager import qdrant_client_manager
from app.repository.es.value_es_repository import ValueESRepository
from app.repository.mysql.dw.dw_mysql_repository import DWMySQLRepository
from app.repository.mysql.meta.meta_mysql_repository import MetaMySQLRepository
from app.repository.qdrant.metric_qdrant_repository import MetricQdrantRepository
from app.repository.qdrant.column_qdrant_repository import ColumnQdrantRepository
from app.service.meta_knowledge_service import MetaKnowledgeService


# 启动脚本 -> 调用业务逻辑（service，主要的业务逻辑存放在这里） -> 调用Repository层，实现数据的交互
# scripts 层 ： 同步元数据的入口脚本
# service 层 ： 编写主要代码运行逻辑的层
# repository 层 ： 封装一些数据交互的逻辑（和Mysql的交互，Qdrant的交互，ES的交互）
#   repository层 ： 会去调用我们刚才编写好的clients，engine，完成具体的数据操作的业务逻辑

# 1.为什么使用命令行参数去启动这个同步脚本
# 2.如何去使用命令行参数启动

# 使用命令行参数解析脚本的目的： 可以通过命令行参数传递进来一个元数据配置信息，此脚本可以去读取该配置文件的信息
# 用于后续的元数据同步 ，通过命令行传入的方式好处：方便于元数据信息的更替

async def builder(path: Path):
    # 构建服务的对象（client、session）
    dw_mysql_client_manager.init()
    meta_mysql_client_manager.init()
    qdrant_client_manager.init()
    embedding_client_manager.init()
    es_client_manager.init()
    async with (
        dw_mysql_client_manager.session_factory() as dw_session,
        meta_mysql_client_manager.session_factory() as meta_session
    ):
        # 通过session、client，去初始化创建一个Repository类对象
        dw_mysql_repository = DWMySQLRepository(dw_session)
        meta_mysql_repository = MetaMySQLRepository(meta_session)
        column_qdrant_repository = ColumnQdrantRepository(qdrant_client_manager.client)
        embedding_client = embedding_client_manager.client
        value_es_repository = ValueESRepository(es_client_manager.client)
        metric_qdrant_repository = MetricQdrantRepository(qdrant_client_manager.client)
        # 使用这个Repository类对象去注入到Service类中，构建一个Service类对象

        meta_knowledge_service = MetaKnowledgeService(
            dw_mysql_repository=dw_mysql_repository,
            meta_mysql_repository=meta_mysql_repository,
            column_qdrant_repository=column_qdrant_repository,
            embedding_client=embedding_client,
            value_es_repository=value_es_repository,
            metric_qdrant_repository=metric_qdrant_repository
        )
        await meta_knowledge_service.builder(path)
    await dw_mysql_client_manager.close()
    await meta_mysql_client_manager.close()
    await qdrant_client_manager.close()
    await es_client_manager.close()


if __name__ == '__main__':
    parser = ArgumentParser()

    parser.add_argument('-c', '--conf')

    args = parser.parse_args()

    path = Path(args.conf)

    asyncio.run(builder(path))
