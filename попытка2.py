import asyncio
import random
import g4f  # Новый "мозг" бота
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command

# --- НАСТРОЙКИ ---
TELEGRAM_TOKEN = "8429568936:AAGT6KYgcSi79Pae3yu2Voy83hqCPLoeEGs"

bot = Bot(token=TELEGRAM_TOKEN)
dp = Dispatcher()

# Базы данных в памяти
BAN_WORDS = ["муалани", "шесть семь", "амлет гандон"]
stats = {}  # {user_id: [имя, кол-во сообщений]}
warns = {}  # {user_id: кол-во варнов}

# --- ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ---
async def is_admin(message: types.Message):
    member = await bot.get_chat_member(message.chat.id, message.from_user.id)
    return member.status in ["administrator", "creator"]

# --- КОМАНДЫ МОДЕРАЦИИ (ПРЕФИКС +) ---

@dp.message(Command("бан", prefix="+"))
async def ban_user(message: types.Message):
    if not await is_admin(message): return
    if message.reply_to_message:
        await bot.ban_chat_member(message.chat.id, message.reply_to_message.from_user.id)
        await message.answer(f"🔨 {message.reply_to_message.from_user.first_name} в изгнании глитча!")

@dp.message(Command("разбан", prefix="+"))
async def unban_user(message: types.Message):
    if not await is_admin(message): return
    args = message.text.split()
    user_id = int(args[1]) if len(args) > 1 and args[1].isdigit() else (message.reply_to_message.from_user.id if message.reply_to_message else None)
    if user_id:
        await bot.unban_chat_member(message.chat.id, user_id, only_if_blocked=True)
        await message.answer(f"✅ челик {user_id} больше не в чёрном списке!")

@dp.message(Command("кик", prefix="+"))
async def kick_user(message: types.Message):
    if not await is_admin(message): return
    if message.reply_to_message:
        uid = message.reply_to_message.from_user.id
        await bot.ban_chat_member(message.chat.id, uid)
        await bot.unban_chat_member(message.chat.id, uid)
        await message.answer(f"👢 {message.reply_to_message.from_user.first_name} выпнут!")

@dp.message(Command("мут", prefix="+"))
async def mute_user(message: types.Message):
    if not await is_admin(message): return
    if not message.reply_to_message: return
    args = message.text.split()
    mins = int(args[1]) if len(args) > 1 and args[1].isdigit() else 15
    await bot.restrict_chat_member(
        message.chat.id, message.reply_to_message.from_user.id,
        permissions=types.ChatPermissions(can_send_messages=False),
        until_date=int(asyncio.get_event_loop().time()) + (mins * 60)
    )
    await message.answer(f"🤐 молчишь {mins} минут.")

@dp.message(Command("размут", prefix="+"))
async def unmute_user(message: types.Message):
    if not await is_admin(message): return
    if message.reply_to_message:
        await bot.restrict_chat_member(
            message.chat.id, message.reply_to_message.from_user.id,
            permissions=types.ChatPermissions(can_send_messages=True, can_send_other_messages=True)
        )
        await message.answer("🔊 говори плебей")

@dp.message(Command("варн", prefix="+"))
async def set_warn(message: types.Message):
    if not await is_admin(message): return
    if not message.reply_to_message: return
    uid = message.reply_to_message.from_user.id
    warns[uid] = warns.get(uid, 0) + 1
    if warns[uid] >= 5:
        await bot.ban_chat_member(message.chat.id, uid)
        await message.answer(f"⛔️ {message.reply_to_message.from_user.first_name} забанен за 5 варнов!")
        warns[uid] = 0
    else:
        await message.answer(f"⚠️ не шали)) [{warns[uid]}/5]")

@dp.message(Command("разварн", prefix="+"))
async def remove_warn(message: types.Message):
    if not await is_admin(message): return
    if message.reply_to_message:
        uid = message.reply_to_message.from_user.id
        warns[uid] = max(0, warns.get(uid, 0) - 1)
        await message.answer(f"😇 Снял варн. Теперь: [{warns[uid]}/5]")

# --- РАЗВЛЕЧЕНИЯ И ИНФО ---

@dp.message(Command("инфо", prefix="."))
async def get_user_info(message: types.Message):
    target = message.reply_to_message.from_user if message.reply_to_message else message.from_user
    try:
        full_user = await bot.get_chat(target.id)
        bio = full_user.bio if full_user.bio else "Описание отсутствует"
    except:
        bio = "Не удалось загрузить описание"
    
    text = (f"👤 **Имя:** {target.first_name}\n"
            f"🆔 **ID:** `{target.id}`\n"
            f"📝 **О себе:** {bio}")
    await message.reply(text, parse_mode="Markdown")

@dp.message(Command("кубик", prefix="+"))
async def roll_dice(message: types.Message):
    await message.answer_dice(emoji="🎲")

@dp.message(Command("казик", prefix="+"))
async def play_casino(message: types.Message):
    icons = ["💎", "🎰", "🍋", "🍒", "🍎"]
    res = [random.choice(icons) for _ in range(3)]
    result_text = 'ДЖЕКПОТ БРАТИШКА! 💰' if res[0]==res[1]==res[2] else 'Проебал... 🤡'
    await message.reply(f"| {' | '.join(res)} |\n\n{result_text}")

@dp.message(Command("соо", prefix="+"))
async def get_stats(message: types.Message):
    if not stats: return await message.answer("Чатик пуст...")
    top = sorted(stats.items(), key=lambda x: x[1][1], reverse=True)[:10]
    res = "🏆 **ТОП-10 АКТИВА:**\n"
    for i, (uid, data) in enumerate(top, 1):
        res += f"{i}. {data[0]}: {data[1]} сообщ.\n"
    await message.answer(res, parse_mode="Markdown")

# --- ОСНОВНОЙ ОБРАБОТЧИК (БАНВОРДЫ, АВТООТВЕТЫ, ИИ) ---

@dp.message()
async def handle_everything(message: types.Message):
    if not message.text: return
    
    # Считаем стату
    uid = message.from_user.id
    if uid not in stats: stats[uid] = [message.from_user.first_name, 0]
    stats[uid][1] += 1

    text_lower = message.text.lower()

    # 1. Банворды
    for word in BAN_WORDS:
        if word in text_lower:
            await message.delete()
            return

    # 2. Автоответы
    responses = {
        "67": "подшарил за смешное!", 
        "кто гей": "чел ниже", 
        "окак": "ахаха бля угар ", 
        "омлет": "бог чата", 
        "жучка": "браж", 
        "газанчик": "уёбанчик", 
        "уокер": "мото таня", 
        "нурофен": "это ч5 такое", 
        "такихиро": "аниме хуйня", 
        "анел": "анал"
    }
    if text_lower in responses:
        return await message.reply(responses[text_lower])

    # 3. GPT-4 (в ЛС или через точку)
    if message.chat.type == "private" or message.text.startswith("."):
        try:
            await bot.send_chat_action(message.chat.id, "typing")
            prompt = message.text.lstrip(".")
            
            # Запрос к бесплатному ИИ (GPT-4)
            response = await g4f.ChatCompletion.create_async(
                model=g4f.models.gpt_4,
                messages=[{"role": "user", "content": prompt}],
            )
            
            await message.reply(str(response))
        except Exception as e:
            print(f"Ошибка ИИ: {e}")
            await message.reply("ИИ чет приуныл, попробуй позже.")

# --- ЗАПУСК ---
async def main():
    print("Glitch Bot готов к работе (с GPT-4)!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())