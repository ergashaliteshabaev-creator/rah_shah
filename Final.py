import os
import asyncio
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart, StateFilter
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.state import StatesGroup, State
from aiogram.fsm.context import FSMContext

# -------------------------
# 1. Настройка окружения
# -------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
env_path = os.path.join(BASE_DIR, ".env")
if os.path.exists(env_path):
    load_dotenv(dotenv_path=env_path)
    print(".env найден и загружен!")
else:
    print("⚠️ Файл .env не найден по пути:", env_path)

API_TOKEN = os.getenv("API_TOKEN")
GROUP_CHAT_ID = int(os.getenv("GROUP_CHAT_ID", 0))

bot = Bot(token=API_TOKEN)
dp = Dispatcher()

# -------------------------
# 2. Пути к файлам
# -------------------------
NEWS_FILE = os.path.join(BASE_DIR, "news.txt")
USEFUL_FILE = os.path.join(BASE_DIR, "useful.txt")
TARIFF_FILE = os.path.join(BASE_DIR, "tariffs.txt")

# -------------------------
# 3. Админ ID
# -------------------------
ADMIN_ID = 7158749509

# -------------------------
# 4. Состояния
# -------------------------
class EditFile(StatesGroup):
    waiting_for_news = State()
    waiting_for_useful = State()
    waiting_for_tariff = State()

class Payment(StatesGroup):
    waiting_for_screenshot = State()
    waiting_for_address = State()

# -------------------------
# 5. Клавиатуры
# -------------------------
def main_menu(user_id=None):
    buttons = [
        [InlineKeyboardButton(text="📰 Новости", callback_data="news")],
        [InlineKeyboardButton(text="📘 Полезное", callback_data="useful")],
        [InlineKeyboardButton(text="💼 Тарифы", callback_data="tariffs")],
        [InlineKeyboardButton(text="💳 Оплатить", callback_data="pay")],
        [InlineKeyboardButton(text="📞 Связаться с нами", callback_data="contact_us")]
    ]
    if user_id == ADMIN_ID:
        buttons.append([InlineKeyboardButton(text="⚙️ Админ", callback_data="admin_panel")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def admin_menu():
    buttons = [
        [InlineKeyboardButton(text="📰 Редактировать новости", callback_data="edit_news")],
        [InlineKeyboardButton(text="📘 Редактировать полезное", callback_data="edit_useful")],
        [InlineKeyboardButton(text="💼 Редактировать тарифы", callback_data="edit_tariffs")],
        [InlineKeyboardButton(text="🏠 Главное меню", callback_data="back_to_menu")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def back_button():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🏠 Главное меню", callback_data="back_to_menu")]
    ])

def repeat_or_menu_buttons():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔁 Повторить оплату", callback_data="pay")],
        [InlineKeyboardButton(text="🏠 Главное меню", callback_data="back_to_menu")]
    ])

# -------------------------
# 6. /start
# -------------------------
@dp.message(CommandStart())
async def start(message: types.Message, state: FSMContext):
    await state.clear()
    await message.answer("👋 Добро пожаловать!\nВыберите действие:", reply_markup=main_menu(user_id=message.from_user.id))

# -------------------------
# 7. Проверка файлов
# -------------------------
def ensure_file(path, default_text=""):
    if not os.path.exists(path):
        with open(path, "w", encoding="utf-8") as f:
            f.write(default_text)

# -------------------------
# 8. Разделы
# -------------------------
@dp.callback_query(F.data == "news")
async def show_news(callback: types.CallbackQuery):
    ensure_file(NEWS_FILE, "Новости пока пусты.")
    with open(NEWS_FILE, "r", encoding="utf-8") as f:
        await callback.message.answer(f"📰 Новости:\n{f.read()}", reply_markup=back_button())

@dp.callback_query(F.data == "useful")
async def show_useful(callback: types.CallbackQuery):
    ensure_file(USEFUL_FILE, "Полезное пока пусто.")
    with open(USEFUL_FILE, "r", encoding="utf-8") as f:
        await callback.message.answer(f"📘 Полезное:\n{f.read()}", reply_markup=back_button())

@dp.callback_query(F.data == "tariffs")
async def show_tariffs(callback: types.CallbackQuery):
    ensure_file(TARIFF_FILE, "Тарифы пока пусты.")
    with open(TARIFF_FILE, "r", encoding="utf-8") as f:
        await callback.message.answer(f"💼 Тарифы:\n{f.read()}", reply_markup=back_button())

# -------------------------
# 9. Оплата
# -------------------------
@dp.callback_query(F.data == "pay")
async def pay_start(callback: types.CallbackQuery, state: FSMContext):
    text = (
        "💳 Для оплаты используйте следующие реквизиты:\n\n"
        "🏦 <b>Карта:</b> 9860 1234 5678 9012\n"
        "👤 <b>Получатель:</b> Рахимов Ш.\n\n"
        "После оплаты — отправьте скриншот чека сюда 📸"
    )
    await callback.message.answer(text, parse_mode="HTML")
    await state.set_state(Payment.waiting_for_screenshot)

@dp.message(Payment.waiting_for_screenshot, F.photo)
async def get_screenshot(message: types.Message, state: FSMContext):
    await state.update_data(photo=message.photo[-1].file_id)
    await message.answer("📍 Введите адрес:")
    await state.set_state(Payment.waiting_for_address)

@dp.message(Payment.waiting_for_address)
async def get_address(message: types.Message, state: FSMContext):
    data = await state.get_data()
    photo = data["photo"]

    user = message.from_user
    user_link = f"tg://user?id={user.id}"
    username = f"@{user.username}" if user.username else "—"

    caption = (
        f"📩 <b>Новый платёж!</b>\n\n"
        f"👤 Имя: <b>{user.full_name}</b>\n"
        f"🆔 ID: <code>{user.id}</code>\n"
        f"🔗 <a href='{user_link}'>Открыть чат</a>\n"
        f"📛 Username: {username}\n"
        f"🏠 Адрес: {message.text}"
    )

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Подтвердить", callback_data=f"confirm_{user.id}"),
            InlineKeyboardButton(text="❌ Отказать", callback_data=f"decline_{user.id}")
        ]
    ])

    await bot.send_photo(
        GROUP_CHAT_ID,
        photo=photo,
        caption=caption,
        parse_mode="HTML",
        reply_markup=keyboard
    )
    await message.answer("⏳ Ожидайте подтверждения администратора.")
    await state.clear()

# -------------------------
# 10. Подтверждение / отказ
# -------------------------
@dp.callback_query(F.data.startswith("confirm_"))
async def confirm(callback: types.CallbackQuery):
    user_id = int(callback.data.split("_")[1])
    await bot.send_message(
        user_id,
        "✅ Ваш платёж подтверждён! Спасибо ❤️",
        reply_markup=back_button()
    )
    await callback.message.reply("✅ Подтверждено админом.", parse_mode="HTML")

@dp.callback_query(F.data.startswith("decline_"))
async def decline(callback: types.CallbackQuery):
    user_id = int(callback.data.split("_")[1])
    await bot.send_message(
        user_id,
        "❌ Ваш платёж отклонён.\nПроверьте данные и попробуйте снова 🔁",
        reply_markup=repeat_or_menu_buttons()
    )
    await callback.message.reply("❌ Отказано админом.", parse_mode="HTML")

# -------------------------
# 11. Контакты
# -------------------------
@dp.callback_query(F.data == "contact_us")
async def contact(callback: types.CallbackQuery):
    await callback.message.answer("📞 Связаться с нами можно по номеру: +998732262432", reply_markup=back_button())

# -------------------------
# 12. Админ панель
# -------------------------
@dp.callback_query(F.data == "admin_panel")
async def admin_panel(callback: types.CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.answer("⚙️ Панель администратора:", reply_markup=admin_menu())

@dp.callback_query(F.data == "edit_news", StateFilter(None))
async def edit_news(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.answer("✏️ Отправьте новый текст для раздела 'Новости':")
    await state.set_state(EditFile.waiting_for_news)

@dp.callback_query(F.data == "edit_useful", StateFilter(None))
async def edit_useful(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.answer("✏️ Отправьте новый текст для раздела 'Полезное':")
    await state.set_state(EditFile.waiting_for_useful)

@dp.callback_query(F.data == "edit_tariffs", StateFilter(None))
async def edit_tariffs(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.answer("✏️ Отправьте новый текст для раздела 'Тарифы':")
    await state.set_state(EditFile.waiting_for_tariff)

# ---- Сохранение текстов ----
@dp.message(EditFile.waiting_for_news)
async def save_news(message: types.Message, state: FSMContext):
    with open(NEWS_FILE, "w", encoding="utf-8") as f:
        f.write(message.text)
    await message.answer("✅ Новости обновлены!", reply_markup=admin_menu())
    await state.clear()

@dp.message(EditFile.waiting_for_useful)
async def save_useful(message: types.Message, state: FSMContext):
    with open(USEFUL_FILE, "w", encoding="utf-8") as f:
        f.write(message.text)
    await message.answer("✅ Полезное обновлено!", reply_markup=admin_menu())
    await state.clear()

@dp.message(EditFile.waiting_for_tariff)
async def save_tariff(message: types.Message, state: FSMContext):
    with open(TARIFF_FILE, "w", encoding="utf-8") as f:
        f.write(message.text)
    await message.answer("✅ Тарифы обновлены!", reply_markup=admin_menu())
    await state.clear()

@dp.callback_query(F.data == "back_to_menu")
async def back(callback: types.CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.answer("🏠 Главное меню:", reply_markup=main_menu(user_id=callback.from_user.id))

# -------------------------
# 13. Запуск
# -------------------------
async def main():
    print("🤖 Бот запущен...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())