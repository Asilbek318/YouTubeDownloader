# YouTube Telegram Bot – Railway Deploy

Bu loyiha Railway.com uchun tayyorlangan.

## Kerakli fayllar

- `YouTube.py` — asosiy bot fayli
- `requirements.txt` — kerakli paketlar
- `Procfile` — Railway worker sifatida ishga tushiradi
- `.env` — BOT_TOKEN shu yerga yoziladi (o'zingiz yaratib olasiz)
- `.env.example` — namunaviy env fayl

## Railway’da deploy qilish

1. Railway.com → New Project → Deploy from GitHub yoki ZIP
2. Ushbu loyihani yuklang
3. `Variables` bo'limiga quyidagilarni qo'shing:
   - `BOT_TOKEN` = sizning Telegram bot tokeningiz
   - `PYTHON_VERSION` = `3.12`
4. Deploy qiling va worker avtomatik ishga tushadi.

⚠ Nega `PYTHON_VERSION=3.12` kerak?

Railway hozir odatda Python 3.13 bilan build qiladi.
Aiogram va Pydantic paketlarining ba'zi versiyalari Python 3.13 uchun
hali to'liq tayyor bo'lmagani uchun `pydantic-core` ni Rust orqali
kompilyatsiya qilishga harakat qiladi va xato beradi.

Python versiyasini 3.12 ga tushirsangiz, `pydantic-core` tayyor wheel’dan
o'rnatiladi va xato yo'qoladi.


Kerakli paketlarga `yt-dlp` ham qo'shilgan, chunki bot YouTube videolarini yuklash uchun aynan shu kutubxonadan foydalanadi.
