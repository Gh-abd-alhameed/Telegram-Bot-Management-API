from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.ext.asyncio import async_sessionmaker, AsyncSession

from collections.abc import AsyncGenerator
import os
postgres_url = os.getenv("DATABASE_URL")


engine = create_async_engine(
    postgres_url,
    echo=False,  # Print SQL queries in Terminal (True for development only, False for production)
    pool_size=10,  # Number of persistent connections kept open in the Pool
    max_overflow=20,  # Number of additional temporary connections under high load
    pool_pre_ping=True,  # Check connection health before use to avoid Connection Dropped error
    pool_recycle=3600,  # Refresh connections every hour to avoid server-side session expiration
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,  # Bind the factory to the engine we created
    class_=AsyncSession,  # Set session type to Async
    expire_on_commit=False,  # ⭐ Important option: prevents clearing data from Memory after Commit
    autocommit=False,  # Transaction management is manual or via Context Manager
    autoflush=False,  # Do not send changes to the database automatically before each query unless ordered
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Session provider used by API Endpoints"""
    async with AsyncSessionLocal() as session:
        yield session
