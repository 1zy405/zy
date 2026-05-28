import asyncio

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine, AsyncSession, async_sessionmaker

from app.conf.app_config import DBConfig, app_config


class MysqlCLientManager:
    def __init__(self, db_config: DBConfig):
        self.db_config = db_config
        self.engine : AsyncEngine | None = None
        self.session_factory = None

    def _get_url(self):
        return f"mysql+asyncmy://{self.db_config.user}:{self.db_config.password}@{self.db_config.host}:{self.db_config.port}/{self.db_config.database}?charset=utf8mb4"


    def init(self):
        # self.engine = create_async_engine(self._get_url())
        # self.session_factory = async_sessionmaker(self.engine)
        self.engine = create_async_engine(self._get_url(), pool_size=10, pool_pre_ping=True)
        self.session_factory= async_sessionmaker(self.engine, autoflush=True, expire_on_commit=False)

    async def close(self):
        await self.engine.dispose()


dw_mysql_client_manager = MysqlCLientManager(app_config.db_dw)
meta_mysql_client_manager = MysqlCLientManager(app_config.db_meta)

if __name__ =='__main__':
    dw_mysql_client_manager.init()
    engine = dw_mysql_client_manager.engine
    async def test():
        # async with AsyncSession(engine) as session:
        async with dw_mysql_client_manager.session_factory() as session:
            # sql ='select * from dim_customer '
            # result = await session.execute(text(sql))
            # rows = result.mappings().fetchall()
            # print(rows[0]['gender'])
            # sql = f"show columns from dim_customer"
            # result = await session.execute((text(sql)))
            # final_result =  {rows['Field']: rows['Type'] for rows in result.mappings().fetchall()}
            # print(final_result)
            sql = f"select distinct member_level from dim_customer limit 10"
            result = await session.execute(text(sql))
            print(result.scalars().fetchall())

    asyncio.run(test())
