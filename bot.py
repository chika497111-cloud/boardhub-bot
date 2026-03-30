import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage

from config import BOT_TOKEN
from database import init_db
from handlers import start, create_ad, moderation, setup

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)


async def main():
    await init_db()

    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher(storage=MemoryStorage())

    dp.include_router(setup.router)
    dp.include_router(start.router)
    dp.include_router(create_ad.router)
    dp.include_router(moderation.router)

    logging.info("BoardHub Bot started")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
