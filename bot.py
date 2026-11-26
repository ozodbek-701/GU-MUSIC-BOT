import asyncio
import logging
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart, Command, StateFilter
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError
from aiogram.types import BufferedInputFile

from config import BOT_TOKEN, ADMIN_ID, AUDD_API_TOKEN
from database import Database
from music import search_tracks, recognize_audio, detect_social_platform

logging.basicConfig(level=logging.INFO)
db = Database()
dp = Dispatcher()

class AdminFlow(StatesGroup):
    broadcast = State()
    add_channel = State()

def main_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎵 Qo‘shiq qidirish", callback_data="search")],
        [InlineKeyboardButton(text="🎧 Audio parchasini aniqlash", callback_data="identify_help")],
        [InlineKeyboardButton(text="🔗 Havola tekshirish", callback_data="link_help")],
        [InlineKeyboardButton(text="ℹ️ Yordam", callback_data="help")]
    ])

def admin_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📊 Statistika", callback_data="admin_stats")],
        [InlineKeyboardButton(text="📢 Reklama tarqatish", callback_data="admin_broadcast")],
        [InlineKeyboardButton(text="📡 Kanallar", callback_data="admin_channels")],
        [InlineKeyboardButton(text="⬅️ Asosiy menyu", callback_data="home")]
    ])

async def is_subscribed(bot: Bot, user_id: int) -> bool:
    channels = await db.get_channels()
    for channel in channels:
        try:
            member = await bot.get_chat_member(channel, user_id)
            if member.status in ("left", "kicked"):
                return False
        except (TelegramBadRequest, TelegramForbiddenError):
            # Bot kanalga admin bo‘lmasa, tekshiruv ishlamasligi mumkin.
            return False
    return True

async def subscription_prompt(bot: Bot, user_id: int):
    channels = await db.get_channels()
    rows = []
    for ch in channels:
        try:
            chat = await bot.get_chat(ch)
            username = chat.username
            if username:
                rows.append([InlineKeyboardButton(text=f"➕ {chat.title}", url=f"https://t.me/{username}")])
        except Exception:
            pass
    rows.append([InlineKeyboardButton(text="✅ Obunani tekshirish", callback_data="check_sub")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

async def require_subscription(message: Message, bot: Bot) -> bool:
    if await is_subscribed(bot, message.from_user.id):
        return True
    await message.answer(
        "Botdan foydalanish uchun avval quyidagi kanal(lar)ga obuna bo‘ling:",
        reply_markup=await subscription_prompt(bot, message.from_user.id)
    )
    return False

@dp.message(CommandStart())
async def start(message: Message, bot: Bot):
    await db.add_user(message.from_user.id, message.from_user.full_name, message.from_user.username)
    if not await require_subscription(message, bot):
        return
    await message.answer(
        f"🎵 <b>GU MUSIC BOT</b>ga xush kelibsiz!\n\n"
        "Qo‘shiq nomi yoki ijrochi nomini yozing. Audio parchasini yuborsangiz, aniqlashga harakat qilaman. "
        "Ijtimoiy tarmoq havolasini yuborsangiz, manbasini aniqlab beraman.",
        reply_markup=main_menu()
    )

@dp.message(Command("admin"))
async def admin(message: Message):
    if message.from_user.id != ADMIN_ID:
        return
    await message.answer("🛠 <b>GU MUSIC — ADMIN PANEL</b>", reply_markup=admin_menu())

@dp.callback_query(F.data == "home")
async def home(call: CallbackQuery, bot: Bot):
    if not await is_subscribed(bot, call.from_user.id):
        await call.message.answer("Avval majburiy kanallarga obuna bo‘ling.", reply_markup=await subscription_prompt(bot, call.from_user.id))
    else:
        await call.message.answer("🎵 Asosiy menyu", reply_markup=main_menu())
    await call.answer()

@dp.callback_query(F.data == "check_sub")
async def check_sub(call: CallbackQuery, bot: Bot):
    if await is_subscribed(bot, call.from_user.id):
        await call.message.answer("✅ Obuna tasdiqlandi! Botdan foydalanishingiz mumkin.", reply_markup=main_menu())
    else:
        await call.answer("Hali barcha kanallarga obuna bo‘lmagansiz.", show_alert=True)

@dp.callback_query(F.data == "search")
async def search_button(call: CallbackQuery):
    await call.message.answer("🔎 Qo‘shiq nomi yoki ijrochi nomini yozing.")
    await call.answer()

@dp.callback_query(F.data == "identify_help")
async def identify_help(call: CallbackQuery):
    await call.message.answer("🎧 Qo‘shiqdan 10–20 soniyalik audio parcha, voice yoki audio fayl yuboring. Aniqlash xizmati sozlangan bo‘lishi kerak.")
    await call.answer()

@dp.callback_query(F.data == "link_help")
async def link_help(call: CallbackQuery):
    await call.message.answer("🔗 YouTube, TikTok, Instagram yoki Facebook havolasini yuboring. Bot manbani aniqlaydi va asl sahifani ochish havolasini qaytaradi. Ruxsatsiz yuklab olish amalga oshirilmaydi.")
    await call.answer()

@dp.callback_query(F.data == "help")
async def help_button(call: CallbackQuery):
    await call.message.answer("Qo‘shiq nomini yozing, audio parcha yuboring yoki ijtimoiy tarmoq havolasini jo‘nating.")
    await call.answer()

@dp.message(F.audio | F.voice)
async def audio_handler(message: Message, bot: Bot):
    if not await require_subscription(message, bot):
        return
    if not AUDD_API_TOKEN:
        await message.answer("Audio orqali aniqlash hozircha yoqilmagan. Admin AudD API kalitini sozlashi kerak.")
        return
    media = message.audio or message.voice
    file = await bot.get_file(media.file_id)
    stream = await bot.download_file(file.file_path)
    data = stream.read()
    result = await recognize_audio(data, AUDD_API_TOKEN, media.file_name or "audio.ogg")
    if result and result.get("title"):
        artist = result.get("artist", "Noma’lum ijrochi")
        await message.answer(f"🎵 <b>{result['title']}</b>\n👤 {artist}\n🔗 {result.get('song_link', '')}")
    else:
        await message.answer("Afsus, bu parchadan qo‘shiqni aniqlay olmadim. Aniqroq yoki biroz uzunroq parcha yuboring.")

@dp.message(F.text, StateFilter(None))
async def text_handler(message: Message, bot: Bot):
    if message.text.startswith("/"):
        return
    if not await require_subscription(message, bot):
        return
    text = message.text.strip()
    platform = detect_social_platform(text)
    if platform:
        await message.answer(
            f"🔗 Havola aniqlandi: <b>{platform}</b>\n"
            "Kontentni asl platformada ko‘rishingiz mumkin:\n"
            f"{text}\n\n"
            "Eslatma: bot ruxsatsiz audio/video nusxasini yuklab bermaydi."
        )
        return
    await message.answer("🔎 Qidiryapman...")
    tracks = await search_tracks(text)
    if not tracks:
        await message.answer("Mos qo‘shiq topilmadi. Boshqa nom yoki ijrochi nomini yozib ko‘ring.")
        return
    for track in tracks[:5]:
        title = track.get("trackName", "Noma’lum qo‘shiq")
        artist = track.get("artistName", "Noma’lum ijrochi")
        url = track.get("trackViewUrl", "")
        preview = track.get("previewUrl")
        text_out = f"🎵 <b>{title}</b>\n👤 {artist}\n🔗 <a href=\"{url}\">Rasmiy sahifa</a>"
        if preview:
            text_out += f"\n🎧 <a href=\"{preview}\">Qisqa preview tinglash</a>"
        await message.answer(text_out, disable_web_page_preview=True)

# --- Admin panel ---

@dp.callback_query(F.data.startswith("admin_"))
async def admin_callbacks(call: CallbackQuery, state: FSMContext, bot: Bot):
    if call.from_user.id != ADMIN_ID:
        await call.answer("Ruxsat yo‘q.", show_alert=True)
        return
    action = call.data
    if action == "admin_stats":
        stats = await db.stats()
        await call.message.answer(
            "📊 <b>BOT STATISTIKASI</b>\n"
            f"👥 Jami foydalanuvchilar: <b>{stats['total']}</b>\n"
            f"🆕 Bugun qo‘shilganlar: <b>{stats['today']}</b>\n"
            f"⚡ Oxirgi 7 kunda faol: <b>{stats['active']}</b>\n"
            f"🔎 Qidiruvlar: <b>{stats['searches']}</b>"
        )
    elif action == "admin_broadcast":
        await state.set_state(AdminFlow.broadcast)
        await call.message.answer("📢 Tarqatmoqchi bo‘lgan reklama/xabarni yuboring. Bekor qilish: /cancel")
    elif action == "admin_channels":
        channels = await db.get_channels()
        listing = "\n".join(channels) if channels else "Hozircha kanal qo‘shilmagan."
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="➕ Kanal qo‘shish", callback_data="admin_add_channel")],
            [InlineKeyboardButton(text="➖ Kanalni o‘chirish", callback_data="admin_remove_channel")],
            [InlineKeyboardButton(text="⬅️ Admin menyu", callback_data="admin_back")]
        ])
        await call.message.answer(f"📡 <b>Majburiy obuna kanallari</b>\n{listing}", reply_markup=kb)
    elif action == "admin_add_channel":
        await state.set_state(AdminFlow.add_channel)
        await call.message.answer("Kanal username yoki chat ID sini yuboring (masalan: @kanal_nomi). Bot kanalga administrator qilib qo‘yilgan bo‘lishi shart.")
    elif action == "admin_remove_channel":
        channels = await db.get_channels()
        if not channels:
            await call.message.answer("O‘chirish uchun kanal yo‘q.")
        else:
            kb = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text=f"❌ {ch}", callback_data=f"removech:{ch}")]
                for ch in channels
            ])
            await call.message.answer("O‘chiriladigan kanalni tanlang:", reply_markup=kb)
    await call.answer()

@dp.callback_query(F.data == "admin_back")
async def admin_back(call: CallbackQuery):
    if call.from_user.id == ADMIN_ID:
        await call.message.answer("🛠 Admin panel", reply_markup=admin_menu())
    await call.answer()

@dp.callback_query(F.data.startswith("removech:"))
async def remove_channel(call: CallbackQuery):
    if call.from_user.id != ADMIN_ID:
        await call.answer("Ruxsat yo‘q.", show_alert=True)
        return
    channel = call.data.split(":", 1)[1]
    await db.remove_channel(channel)
    await call.message.answer(f"✅ {channel} o‘chirildi.")
    await call.answer()

@dp.message(AdminFlow.add_channel)
async def add_channel(message: Message, state: FSMContext, bot: Bot):
    if message.from_user.id != ADMIN_ID:
        return
    channel = message.text.strip()
    try:
        await bot.get_chat(channel)
        await db.add_channel(channel)
        await message.answer(f"✅ {channel} majburiy obuna ro‘yxatiga qo‘shildi.")
    except Exception:
        await message.answer("Kanal topilmadi yoki bot kanalni ko‘ra olmayapti. Username/chat ID ni tekshiring va botni kanalga admin qiling.")
    await state.clear()

@dp.message(AdminFlow.broadcast)
async def broadcast(message: Message, state: FSMContext, bot: Bot):
    if message.from_user.id != ADMIN_ID:
        return
    users = await db.get_all_users()
    sent = failed = 0
    status = await message.answer(f"📢 Tarqatish boshlandi: {len(users)} ta foydalanuvchi.")
    for user_id in users:
        try:
            await bot.copy_message(chat_id=user_id, from_chat_id=message.chat.id, message_id=message.message_id)
            sent += 1
        except Exception:
            failed += 1
    await status.edit_text(f"✅ Tarqatish yakunlandi.\nYetkazildi: {sent}\nYetkazilmadi: {failed}")
    await state.clear()

@dp.message(Command("cancel"))
async def cancel(message: Message, state: FSMContext):
    if message.from_user.id == ADMIN_ID:
        await state.clear()
        await message.answer("Bekor qilindi.", reply_markup=admin_menu())

@dp.message()
async def fallback(message: Message):
    await message.answer("Qo‘shiq nomini yozing yoki audio parcha/havola yuboring.")

async def main():
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN .env faylida kiritilmagan")
    await db.init()
    bot = Bot(BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
