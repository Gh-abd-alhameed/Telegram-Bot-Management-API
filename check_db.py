import asyncio
import os
from dotenv import load_dotenv
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

load_dotenv()

async def check():
    engine = create_async_engine(os.getenv("DATABASE_URL"))
    async with engine.connect() as conn:
        result = await conn.execute(text("SELECT tablename FROM pg_catalog.pg_tables WHERE schemaname = 'public' ORDER BY tablename"))
        tables = [row[0] for row in result]
        print('Tables in DB:', tables)

        result = await conn.execute(text("SELECT to_regclass('model_roles')"))
        exists = result.scalar()
        print('model_roles table exists:', bool(exists))
    
    await engine.dispose()

asyncio.run(check())