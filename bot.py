import telebot
from telebot import types
import sqlite3

TOKEN = '8119130017:AAEaGRcmLx42ZFsVWNpzTdCm0AKWTwUds6I'
bot = telebot.TeleBot(TOKEN)

DB_NAME = 'darslik_bot.db'


# ================== DATABASE ==================
def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS darsliklar (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kalit_soz TEXT UNIQUE,
            nomi TEXT,
            yil INTEGER,
            file_id TEXT,
            file_type TEXT,
            qidiruv_soni INTEGER DEFAULT 0
        )
    ''')
    conn.commit()
    conn.close()

init_db()


# ================== FILE ID OLISH (ENG YUQORIDA) ==================
@bot.message_handler(content_types=['video', 'document', 'animation', 'photo'])
def get_file_id_handler(message):

    if message.video:
        bot.send_message(
            message.chat.id,
            f"🎥 VIDEO FILE ID:\n\n`{message.video.file_id}`",
            parse_mode='Markdown'
        )

    elif message.document:
        bot.send_message(
            message.chat.id,
            f"📄 FILE (DOCUMENT) ID:\n\n`{message.document.file_id}`",
            parse_mode='Markdown'
        )

    elif message.animation:
        bot.send_message(
            message.chat.id,
            f"🎞 GIF (ANIMATION) ID:\n\n`{message.animation.file_id}`",
            parse_mode='Markdown'
        )

    elif message.photo:
        bot.send_message(
            message.chat.id,
            f"🖼 RASM FILE ID:\n\n`{message.photo[-1].file_id}`",
            parse_mode='Markdown'
        )


# ================== ADD DARSLIK ==================
@bot.message_handler(commands=['add'])
def add_darslik(message):
    try:
        data = message.text.split(' ', 1)[1]
        kalit_soz, nomi, yil, file_id, file_type = data.split('|')

        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()

        cursor.execute('''
            INSERT INTO darsliklar 
            (kalit_soz, nomi, yil, file_id, file_type)
            VALUES (?, ?, ?, ?, ?)
        ''', (
            kalit_soz.lower().strip(),
            nomi.strip(),
            int(yil.strip()),
            file_id.strip(),
            file_type.strip()
        ))

        conn.commit()
        conn.close()

        bot.reply_to(message, f"✅ Darslik qo‘shildi:\n📘 {nomi}")

    except Exception as e:
        bot.reply_to(
            message,
            "❗️ Xato.\nFormat:\n"
            "/add kalit|nomi|yil|file_id|type\n\n"
            "type: video / photo / document\n\n"
            f"{e}"
        )


# ================== DELETE DARSLIK ==================
@bot.message_handler(commands=['delete'])
def delete_darslik(message):
    try:
        kalit = message.text.split(' ', 1)[1].lower().strip()

        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()

        cursor.execute(
            "DELETE FROM darsliklar WHERE kalit_soz = ?",
            (kalit,)
        )

        if cursor.rowcount > 0:
            conn.commit()
            bot.reply_to(message, "🗑 Darslik bazadan o‘chirildi.")
        else:
            bot.reply_to(message, "❌ Bunday darslik topilmadi.")

        conn.close()

    except IndexError:
        bot.reply_to(message, "❗️ Format:\n/delete kalit_soz")


# ================== TOP DARSLIKLAR ==================
@bot.message_handler(commands=['top'])
def show_top_darsliklar(message):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute('''
        SELECT nomi, qidiruv_soni
        FROM darsliklar
        ORDER BY qidiruv_soni DESC
        LIMIT 10
    ''')
    rows = cursor.fetchall()
    conn.close()

    msg = "🏆 TOP 10 eng ko‘p qidirilgan darsliklar:\n\n"

    if rows:
        for i, (nomi, soni) in enumerate(rows, 1):
            msg += f"{i}. {nomi} — {soni} marta\n"
    else:
        msg += "Hozircha statistika yo‘q."

    bot.send_message(message.chat.id, msg)


# ================== START ==================
@bot.message_handler(commands=['start'])
def start(message):
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add(types.KeyboardButton("📘 Darslik qidirish"))

    msg = "👋 Salom!\n\n📚 Mavjud darsliklar:\n"

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT nomi, yil FROM darsliklar ORDER BY yil ASC")
    rows = cursor.fetchall()
    conn.close()

    if rows:
        for i, (nomi, yil) in enumerate(rows, 1):
            msg += f"{i}. {nomi} ({yil})\n"
    else:
        msg += "❗️ Hali darsliklar qo‘shilmagan."

    bot.send_message(message.chat.id, msg, reply_markup=markup)


# ================== QIDIRUV (ENG OXIRIDA) ==================
@bot.message_handler(func=lambda m: True)
def search_darslik(message):
    text = message.text.lower().strip()

    if text == "📘 darslik qidirish":
        bot.send_message(
            message.chat.id,
            "🔎 Darslik nomini yoki kalit so‘zini kiriting:"
        )
        return

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    q = f"%{text}%"
    cursor.execute('''
        SELECT nomi, yil, file_id, file_type
        FROM darsliklar
        WHERE kalit_soz LIKE ? OR nomi LIKE ?
    ''', (q, q))

    result = cursor.fetchone()

    if result:
        nomi, yil, file_id, file_type = result

        cursor.execute(
            "UPDATE darsliklar SET qidiruv_soni = qidiruv_soni + 1 WHERE nomi = ?",
            (nomi,)
        )
        conn.commit()

        if file_type == "video":
            bot.send_video(message.chat.id, file_id, caption=f"📘 {nomi} ({yil})")

        elif file_type == "photo":
            bot.send_photo(message.chat.id, file_id, caption=f"📘 {nomi} ({yil})")

        else:
            bot.send_document(message.chat.id, file_id, caption=f"📘 {nomi} ({yil})")

    else:
        bot.send_message(
            message.chat.id,
            "❌ Darslik topilmadi. Boshqa so‘z bilan qidirib ko‘ring."
        )

    conn.close()


# ================== RUN ==================
print("✅ Darslik bot ishga tushdi...")
bot.polling(none_stop=True)
