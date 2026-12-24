import asyncio
import logging
import os
import re
from aiohttp import web
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import Message

logging.basicConfig(level=logging.INFO)

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
PORT = int(os.getenv("PORT", "10000"))
DOMAIN = os.getenv("MAIL_DOMAIN", "ravdah.com").strip()

dp = Dispatcher()


def make_email_slug(text: str) -> str:
    """Исм-фамилияни почтага мос шаклга келтиради (масалан: 'Ali Valiyev' -> 'ali.valiyev')"""
    text = text.strip().lower()
    # Кириллча ёзилса, оддий лотинчага ўтказиш
    translit = {
        "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "yo",
        "ж": "j", "з": "z", "и": "i", "й": "y", "к": "k", "л": "l", "м": "m",
        "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u",
        "ф": "f", "х": "x", "ц": "ts", "ч": "ch", "ш": "sh", "ъ": "", "ь": "",
        "э": "e", "ю": "yu", "я": "ya", "ў": "o", "қ": "q", "ғ": "g", "ҳ": "h",
    }
    converted = "".join(translit.get(ch, ch) for ch in text)
    # Фақат ҳарф ва рақамларни қолдириб, бўш жойларни нуқта (.) га алмаштирамиз
    converted = re.sub(r"[^a-z0-9\s._-]", "", converted)
    converted = re.sub(r"\s+", ".", converted).strip(".")
    return converted


@dp.message(CommandStart())
async def cmd_start(message: Message) -> None:
    await message.answer(
        "Ассалому алайкум! Мен сизга тезкор почта манзили яратиб бераман.\n\n"
        "Шунчаки бирор исм ёки исм-фамилия ёзиб юборинг.\n"
        "Масалан: Halil Ibrohim ёки Али Валиев",
        parse_mode="Markdown",
    )


@dp.message(F.text)
async def create_email(message: Message) -> None:
    raw_name = message.text.strip()
    slug = make_email_slug(raw_name)

    if not slug:
        await message.answer("Илтимос, тўғрироқ исм ёзинг (фақат ҳарфлардан фойдаланинг).")
        return

    email_address = f"{slug}@{DOMAIN}"
    await message.answer(
        f"✅ Тайёр почта манзилингиз:\n\n"
        f"{email_address}\n\n"
        f"_(Нусха олиш учун устига босинг. Ушбу манзилга келган хатлар Cloudflare орқали асосий Gmail почтангизга юборилади.)_",
        parse_mode="Markdown",
    )


async def handle_health(request: web.Request) -> web.Response:
    return web.Response(text="OK")


async def start_web_server() -> web.AppRunner:
    app = web.Application()
    app.router.add_get("/", handle_health)
    app.router.add_get("/health", handle_health)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", PORT)
    await site.start()
    logging.info("Web server started on port %s", PORT)
    return runner


async def main() -> None:
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN topilmadi!")

    runner = await start_web_server()
    bot = Bot(token=BOT_TOKEN)
    try:
        await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(bot)
    finally:
        await bot.session.close()
        await runner.cleanup()


if __name__ == "__main__":
    asyncio.run(main())

