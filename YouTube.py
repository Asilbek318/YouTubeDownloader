import asyncio
import os
import logging
from aiogram import Bot, Dispatcher, F, Router
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, FSInputFile
from aiogram.filters import Command
from aiogram.fsm.storage.memory import MemoryStorage
import yt_dlp
import re
from concurrent.futures import ThreadPoolExecutor
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Bot token from environment
BOT_TOKEN = os.getenv("BOT_TOKEN")
if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN not found in environment variables!")

# Bot va Dispatcher
bot = Bot(token=BOT_TOKEN)
storage = MemoryStorage()
dp = Dispatcher(storage=storage)
router = Router()

# Thread pool
executor = ThreadPoolExecutor(max_workers=3)


def is_youtube_url(text: str) -> bool:
    """YouTube link tekshirish"""
    patterns = [
        r'(https?://)?(www\.)?(youtube\.com/watch\?v=|youtu\.be/)[^\s]+',
        r'(https?://)?(www\.)?youtube\.com/shorts/[^\s]+'
    ]
    return any(re.search(pattern, text) for pattern in patterns)


async def get_video_info(url: str) -> dict:
    """Video info olish"""
    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
        'skip_download': True,
        'no_check_certificate': True,
    }

    def extract():
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            return ydl.extract_info(url, download=False)

    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(executor, extract)


async def download_video(url: str, format_type: str, video_id: str) -> str:
    """Yuklab olish (FFmpeg'siz)"""

    format_map = {
        "audio": "bestaudio[ext=m4a]",
        "360": "best[height<=360][ext=mp4]",
        "720": "best[height<=720][ext=mp4]",
        "1080": "best[height<=1080][ext=mp4]"
    }

    ydl_opts = {
        'format': format_map[format_type],
        'outtmpl': f'downloads/{video_id}.%(ext)s',
        'quiet': True,
        'no_warnings': True,
        'no_check_certificate': True,
        'extractaudio': False,
        'audioformat': 'm4a' if format_type == "audio" else None,
    }

    def download():
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            return ydl.prepare_filename(info)

    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(executor, download)


def create_download_keyboard(video_id: str) -> InlineKeyboardMarkup:
    """Klaviatura yaratish"""
    buttons = [
        [InlineKeyboardButton(text="🎵 MP3 Audio • 320kbps", callback_data=f"dl_audio_{video_id}")],
        [InlineKeyboardButton(text="📱 360p • Tez yuklanadi", callback_data=f"dl_360_{video_id}")],
        [InlineKeyboardButton(text="⭐ 720p • HD Sifat", callback_data=f"dl_720_{video_id}")],
        [InlineKeyboardButton(text="👑 1080p • Full HD", callback_data=f"dl_1080_{video_id}")],
        [InlineKeyboardButton(text="❌ Bekor qilish", callback_data="cancel")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


@router.message(Command("start"))
async def start_handler(message: Message):
    """Start komandasi"""
    text = """
🎬 <b>YouTube Downloader</b>

⚡ <b>FAST BOT</b>

📹 <b>Video Formatlar:</b>
• 360p - Tez
• 720p - HD  
• 1080p - Full HD

🎵 <b>Audio Format:</b>
• M4A Audio - Yuqori sifat

💡 <b>Qanday ishlaydi?</b>
1️⃣ YouTube linkini yuboring
2️⃣ Formatni tanlang  
3️⃣ Yuklab oling

<i>YouTube linkini yuboring 👇</i>
"""
    await message.answer(text, parse_mode='HTML')


@router.message(F.text)
async def text_handler(message: Message):
    """Link qayta ishlash"""
    text = message.text.strip()

    if not is_youtube_url(text):
        await message.answer(
            "❌ <b>Xatolik!</b>\n\n"
            "Faqat YouTube linkini yuboring!\n\n"
            "<i>Misol:</i>\n"
            "https://youtube.com/watch?v=...",
            parse_mode='HTML'
        )
        return

    loading_msg = await message.answer("⚡ <b>Tahlil qilinmoqda...</b>", parse_mode='HTML')

    try:
        info = await get_video_info(text)

        title = info.get('title', 'Noma\'lum')
        channel = info.get('uploader', 'Noma\'lum')
        duration = info.get('duration', 0)
        video_id = info.get('id', '')

        mins = duration // 60
        secs = duration % 60

        caption = f"""
🎬 <b>Video Topildi!</b>

📹 <b>{title[:60]}...</b>

📺 Kanal: <i>{channel}</i>
⏱ Vaqt: <code>{mins}:{secs:02d}</code>

<i>Kerakli formatni tanlang 👇</i>
"""

        keyboard = create_download_keyboard(video_id)
        await loading_msg.delete()

        # Thumbnail bilan yuborish
        thumbnail = info.get('thumbnail')
        if thumbnail:
            try:
                await message.answer_photo(
                    photo=thumbnail,
                    caption=caption,
                    reply_markup=keyboard,
                    parse_mode='HTML'
                )
                return
            except:
                pass

        await message.answer(caption, reply_markup=keyboard, parse_mode='HTML')

    except Exception as e:
        logger.error(f"Error in text_handler: {e}")
        await loading_msg.edit_text(
            "❌ <b>Xatolik!</b>\n\n"
            "Video topilmadi yoki xususiy video.",
            parse_mode='HTML'
        )


@router.callback_query(F.data.startswith("dl_"))
async def download_handler(callback: CallbackQuery):
    """Yuklab olish"""
    await callback.answer()

    data = callback.data
    video_id = data.split("_")[-1]
    url = f"https://www.youtube.com/watch?v={video_id}"

    # Format aniqlash
    format_configs = {
        "audio": {"name": "🎵 M4A Audio", "type": "audio"},
        "360": {"name": "📱 360p Video", "type": "video"},
        "720": {"name": "⭐ 720p HD", "type": "video"},
        "1080": {"name": "👑 1080p Full HD", "type": "video"}
    }

    format_key = next((key for key in format_configs if key in data), "360")
    config = format_configs[format_key]

    loading_msg = await callback.message.answer(
        f"⬇️ <b>Yuklanmoqda...</b>\n{config['name']}",
        parse_mode='HTML'
    )

    try:
        os.makedirs('downloads', exist_ok=True)

        # Yuklab olish
        file_path = await download_video(url, format_key, video_id)

        if not file_path or not os.path.exists(file_path):
            await loading_msg.edit_text("❌ Fayl yuklanmadi")
            return

        # Fayl hajmi tekshirish
        file_size = os.path.getsize(file_path)

        if file_size > 50 * 1024 * 1024:
            await loading_msg.edit_text(
                f"⚠️ <b>Fayl juda katta!</b>\n\n"
                f"Hajm: <b>{file_size / (1024 * 1024):.1f}MB</b>\n"
                f"Maksimal: <b>50MB</b>\n\n"
                f"<i>Past sifatni tanlang</i>",
                parse_mode='HTML'
            )
            try:
                os.remove(file_path)
            except:
                pass
            return

        await loading_msg.edit_text(
            f"📤 <b>Yuborilmoqda...</b>\n"
            f"Hajm: <b>{file_size / (1024 * 1024):.1f}MB</b>",
            parse_mode='HTML'
        )

        file = FSInputFile(file_path)

        # Yuborish
        caption = f"✅ <b>Tayyor!</b>\n\n{config['name']}\nHajm: <b>{file_size / (1024 * 1024):.1f}MB</b>"

        if config['type'] == "audio":
            await callback.message.answer_audio(
                audio=file,
                caption=caption,
                parse_mode='HTML'
            )
        else:
            await callback.message.answer_video(
                video=file,
                caption=caption,
                parse_mode='HTML',
                supports_streaming=True
            )

        await loading_msg.delete()

        # Faylni o'chirish
        try:
            os.remove(file_path)
        except:
            pass

    except Exception as e:
        logger.error(f"Download error: {e}")
        await loading_msg.edit_text(
            "❌ <b>Yuklab olishda xatolik!</b>\n\n"
            "Iltimos, boshqa formatni tanlang yoki qaytadan urinib ko'ring.",
            parse_mode='HTML'
        )


@router.callback_query(F.data == "cancel")
async def cancel_handler(callback: CallbackQuery):
    """Bekor qilish"""
    await callback.answer("✅ Bekor qilindi")
    await callback.message.delete()


async def main():
    """Botni ishga tushirish"""
    dp.include_router(router)
    await bot.delete_webhook(drop_pending_updates=True)

    # Downloads papkasini yaratish
    os.makedirs('downloads', exist_ok=True)

    logger.info("Bot ishga tushdi! (FFmpeg'siz versiya)")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())