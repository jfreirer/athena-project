from app.core import database


async def get_db():
    async with database.AsyncSessionLocal() as session:
        yield session
