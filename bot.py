import asyncio
import logging
import os
from dataclasses import dataclass

from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from dotenv import load_dotenv

load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Settings:
    bot_token: str
    channel_id: str
    channel_url: str
    gift_url: str
    gift_title: str


def load_settings() -> Settings:
    required = {"BOT_TOKEN", "CHANNEL_ID", "CHANNEL_URL", "GIFT_URL"}
    missing = sorted(name for name in required if not os.getenv(name))
    if missing:
        raise RuntimeError("Missing environment variables: " + ", ".join(missing))
    return Settings(
        bot_token=os.environ["BOT_TOKEN"],
        channel_id=os.environ["CHANNEL_ID"],
        channel_url=os.environ["CHANNEL_URL"],
        gift_url=os.environ["GIFT_URL"],
        gift_title=os.getenv("GIFT_TITLE", "Забрать подарок 🎁"),
    )


settings = load_settings()
router = Router()


def subscription_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Подписаться на канал", url=settings.channel_url)],
        [InlineKeyboardButton(text="✅ Я подписался(ась)", callback_data="check_subscription")],
    ])


def gift_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=settings.gift_title, url=settings.gift_url)]
    ])


async def is_subscribed(bot: Bot, user_id: int) -> bool:
    try:
        member = await bot.get_chat_member(settings.channel_id, user_id)
    except Exception:
        logger.exception("Could not check membership for user %s", user_id)
        return False
    return member.status in {"creator", "administrator", "member"}


async def send_offer(message: Message) -> None:
    await message.answer(
        "Чтобы получить подарок, подпишитесь на наш канал, а затем нажмите кнопку проверки 👇",
        reply_markup=subscription_keyboard(),
    )


async def send_gift(message: Message) -> None:
    await message.answer("Готово — вы подписаны! Вот ваш подарок 🎁", reply_markup=gift_keyboard())


@router.message(CommandStart())
async def start(message: Message) -> None:
    await message.answer("Привет! Добро пожаловать 👋

Подпишитесь на канал, и я сразу открою вам бесплатный подарок.")
    if await is_subscribed(message.bot, message.from_user.id):
        await send_gift(message)
    else:
        await send_offer(message)


@router.callback_query(F.data == "check_subscription")
async def check_subscription(callback: CallbackQuery) -> None:
    if await is_subscribed(callback.bot, callback.from_user.id):
        await callback.answer("Подписка подтверждена ✅")
        await callback.message.edit_text("Готово — вы подписаны! Вот ваш подарок 🎁", reply_markup=gift_keyboard())
    else:
        await callback.answer("Подписка пока не найдена", show_alert=True)
        await callback.message.edit_text(
            "Похоже, подписка ещё не подтянулась. Подпишитесь на канал и нажмите проверку ещё раз 👇",
            reply_markup=subscription_keyboard(),
        )


async def main() -> None:
    bot = Bot(settings.bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dispatcher = Dispatcher()
    dispatcher.include_router(router)
    logger.info("Bot started")
    await dispatcher.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
