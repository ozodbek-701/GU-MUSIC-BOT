# GU MUSIC BOT

Telegram musiqa qidirish botining boshlang‘ich loyihasi.

## Funksiyalar
- Qo‘shiq nomi/ijrochi bo‘yicha qidirish (iTunes katalogi).
- Audio yoki voice parchasini AudD orqali aniqlash (AudD API token talab qiladi).
- YouTube, TikTok, Instagram, Facebook va SoundCloud havolalarini tanish.
- Admin panel: foydalanuvchilar statistikasi, reklama tarqatish, majburiy obuna kanallarini qo‘shish/o‘chirish.
- SQLite ma’lumotlar bazasi.

## Muhim
- BOT_TOKEN va API kalitlarini hech kimga yubormang.
- Bot kanal a’zoligini tekshirishi uchun botni tegishli kanallarga administrator qilib qo‘shing.
- Havolalar bo‘yicha ushbu boshlang‘ich versiya asl platformaga yo‘naltiradi; mualliflik huquqi bilan himoyalangan audio/video fayllarni ruxsatsiz yuklab bermaydi.
- Audio parcha AudD xizmatiga yuboriladi. Buning uchun AudD hisobidan API token oling va `AUDD_API_TOKEN` sifatida kiriting.
- Render diskidagi SQLite fayli doimiy saqlanishi uchun persistent disk kerak bo‘lishi mumkin. Ishlab chiqarish uchun PostgreSQL tavsiya qilinadi.

## Lokal ishga tushirish
1. Python 3.11+ o‘rnating.
2. `pip install -r requirements.txt`
3. `.env.example` nusxasini `.env` deb nomlang.
4. `.env` ichida BOT_TOKEN ni kiriting.
5. `python bot.py`

## Render
GitHub repository yarating va shu fayllarni yuklang. Render'da New > Background Worker orqali repository'ni ulang.
Build command: `pip install -r requirements.txt`
Start command: `python bot.py`
Environment Variables ichida BOT_TOKEN va kerak bo‘lsa AUDD_API_TOKEN ni kiriting.
