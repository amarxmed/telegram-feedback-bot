import os
import telebot
from flask import Flask
from threading import Thread

# Создаем Flask приложение для здоровья Railway
app = Flask('')

@app.route('/')
def home():
    return "Бот работает!"

def run():
    app.run(host='0.0.0.0', port=8080)

# Запускаем Flask в отдельном потоке
t = Thread(target=run)
t.start()

# Настройки бота
BOT_TOKEN = os.environ.get('BOT_TOKEN')
ADMIN_CHAT_ID = os.environ.get('ADMIN_CHAT_ID', '').split(',')

bot = telebot.TeleBot(BOT_TOKEN)

# Храним состояния для ответов
admin_states = {}

@bot.message_handler(commands=['start', 'help'])
def send_welcome(message):
    welcome_text = """
🤖 Добро пожаловать в бот обратной связи!

Просто напишите ваш вопрос, отзыв или предложение, и администраторы обязательно ответят вам!
    """
    bot.reply_to(message, welcome_text)

@bot.message_handler(func=lambda message: True)
def handle_message(message):
    user_id = message.from_user.id
    user_name = message.from_user.first_name
    user_text = message.text
    
    # Если сообщение от пользователя (не админа)
    if str(user_id) not in ADMIN_CHAT_ID:
        # Создаем клавиатуру для ответа
        keyboard = telebot.types.InlineKeyboardMarkup()
        reply_btn = telebot.types.InlineKeyboardButton(
            "📨 Ответить", 
            callback_data=f"reply_{user_id}"
        )
        keyboard.add(reply_btn)
        
        # Формируем сообщение для админов
        admin_msg = f"📬 *Новое сообщение*\n\n"
        admin_msg += f"👤 *Имя:* {user_name}\n"
        admin_msg += f"🆔 *ID:* `{user_id}`\n"
        admin_msg += f"💬 *Текст:* {user_text}"
        
        # Отправляем всем админам
        for admin_id in ADMIN_CHAT_ID:
            if admin_id.strip():
                try:
                    bot.send_message(
                        admin_id.strip(), 
                        admin_msg, 
                        parse_mode='Markdown',
                        reply_markup=keyboard
                    )
                except Exception as e:
                    print(f"Ошибка отправки админу {admin_id}: {e}")
        
        # Подтверждаем пользователю
        bot.reply_to(message, "✅ Ваше сообщение отправлено администраторам!")

# Обработка кнопки "Ответить"
@bot.callback_query_handler(func=lambda call: call.data.startswith('reply_'))
def handle_reply_callback(call):
    user_id = call.data.split('_')[1]
    admin_states[call.from_user.id] = user_id
    
    bot.send_message(
        call.from_user.id,
        f"Введите ответ для пользователя {user_id}:"
    )

# Обработка ответов от админов
@bot.message_handler(func=lambda message: message.from_user.id in admin_states)
def handle_admin_reply(message):
    admin_id = message.from_user.id
    target_user_id = admin_states[admin_id]
    
    try:
        # Отправляем ответ пользователю
        bot.send_message(
            target_user_id, 
            f"📩 *Ответ от администратора:*\n\n{message.text}",
            parse_mode='Markdown'
        )
        bot.reply_to(message, "✅ Ответ отправлен пользователю!")
        
        # Удаляем состояние
        del admin_states[admin_id]
    except Exception as e:
        bot.reply_to(message, f"❌ Ошибка: {e}")

print("🚀 Бот запущен на Railway!")
bot.polling()