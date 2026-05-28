from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent.state import DBInfoState


class DWMySQLRepository:
    def __init__(self,session : AsyncSession):
        self.session = session

    async def get_column_types(self, table_name : str) -> dict:
        # 核心是围绕着 show columns 这个SQL语句
        # 定义出SQL语句
        sql = f"show columns from {table_name}"
        result = await self.session.execute((text(sql)))
        # 得到一个dict类型的结果，key是字段名，value是字段类型
        return {row['Field']: row['Type']  for row in result.mappings().fetchall()}

    async def get_column_values(self, table_name:str, column_name:str,limit : int = 10) -> list:
        sql = f"select distinct {column_name} from {table_name} limit {limit}"
        result = await self.session.execute(text(sql))
        return result.scalars().fetchall()

    async def get_full_column_values(self, table_name: str, column_name: str) -> list:
        sql = f"select distinct {column_name} from {table_name}"
        result = await self.session.execute(text(sql))
        return result.scalars().fetchall()

    async def get_db_info(self):
        sql = "select version()"
        result = await self.session.execute(text(sql))
        version = result.scalar()
        # 使用SQLAlchemy的内部方法，直接获取数据库方言
        dialect = self.session.get_bind().dialect.name
        return DBInfoState(
            dialect=dialect,
            version=version
        )

    async def validate_sql(self, sql):
        await self.session.execute(text(f"explain {sql}"))

    async def execute_sql(self, sql):
        result = await self.session.execute(text(sql))
        return [dict(row) for row in result.mappings().fetchall()]