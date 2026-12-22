from functools import lru_cache
from sqlmodel.ext.asyncio.session import  AsyncSession
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from app.config import get_settings


@lru_cache()
def get_engine() :
    settings = get_settings()
    engine = create_async_engine(str(settings.DATABASE_URL), 
                             pool_size=settings.DB_POOL_SIZE, 
                             max_overflow=settings.DB_MAX_OVERFLOW,
                             hide_parameters=True)
    
    return engine

@lru_cache()
def get_sessionmaker():
    AsyncSessionLocal = async_sessionmaker(bind=get_engine(), 
                                      class_=AsyncSession, 
                                      expire_on_commit=False)
    return AsyncSessionLocal

async def get_db():
    AsyncSessionLocal = get_sessionmaker()
    async with AsyncSessionLocal() as session:
        yield session

