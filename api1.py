import telebot
import requests
import json
import os
import base64
from datetime import datetime, timedelta
from telebot import types

# --- CONFIGURATION ---
API_TOKEN = '8523478504:AAGJ3Oygw_yYTPubUYyivOGyx2rm8zmnWKE'
ADMIN_ID = 8136495141
bot = telebot.TeleBot(API_TOKEN)

# --- DATABASE FILES ---
AUTH_FILE = 'auth_users.json'
DATA_FILE = 'user_accounts.json'

def load_data(file):
    if os.path.exists(file):
        try:
            with open(file, 'r') as f: return json.load(f)
        except: return {}
    return {}

def save_data(file, data):
    with open(file, 'w') as f: json.dump(data, f, indent=4)

auth_users = load_data(AUTH_FILE)
user_accounts = load_data(DATA_FILE)

# --- KEYBOARDS ---

def get_unauth_keyboard():
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("Authorize Request", callback_data="req_auth"))
    return markup

def get_admin_panel():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add("👥 Total Users", "📜 List Users")
    markup.add("➕ Add User", "➖ Remove User")
    markup.add("🏠 User Menu")
    return markup

def get_main_menu(chat_id):
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add("📝 Login Account", "🔄 New Generate")
    markup.add("🚪 Logout")
    if chat_id == ADMIN_ID:
        markup.add("⚙️ Admin Panel")
    return markup

# --- JWT DECODER ---
def get_expiry(token):
    try:
        payload = json.loads(base64.b64decode(token.split('.')[1] + "==").decode('utf-8'))
        exp = datetime.fromtimestamp(payload['exp']) + timedelta(hours=5, minutes=30)
        return exp.strftime('%d %b, %I:%M %p')
    except: return "N/A"

# --- START COMMAND ---

@bot.message_handler(commands=['start'])
def start(message):
    uid = str(message.chat.id)
    if message.chat.id == ADMIN_ID or uid in auth_users:
        bot.send_message(message.chat.id, "👋 **Welcome to MNIT Token Bot!**\n\nNiche diye gaye buttons ka use karein.", 
                         reply_markup=get_main_menu(message.chat.id), parse_mode="Markdown")
    else:
        bot.send_message(message.chat.id, "⚠️ **Access Denied!**\nYou are not an authorized admin.", 
                         reply_markup=get_unauth_keyboard())

# --- AUTHORIZATION SYSTEM (Bada Page For Admin) ---

@bot.callback_query_handler(func=lambda call: True)
def callback_query(call):
    if call.data == "req_auth":
        bot.answer_callback_query(call.id, "Request Sent Successfully!")
        
        # Admin ke liye bada message detail mein
        admin_msg = (
            "🔔 **NEW AUTHORIZATION REQUEST**\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            f"👤 **Name:** {call.from_user.first_name}\n"
            f"🆔 **User ID:** `{call.message.chat.id}`\n"
            f"🏷 **Username:** @{call.from_user.username if call.from_user.username else 'N/A'}\n"
            f"📅 **Time:** {datetime.now().strftime('%I:%M %p')}\n"
            "━━━━━━━━━━━━━━━━━━━━"
        )
        
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("✅ Approve User", callback_data=f"app_{call.message.chat.id}"),
                   types.InlineKeyboardButton("❌ Reject User", callback_data=f"rej_{call.message.chat.id}"))
        
        bot.send_message(ADMIN_ID, admin_msg, reply_markup=markup, parse_mode="Markdown")
        bot.edit_message_text("⏳ Request sent! Wait for Admin to approve.", call.message.chat.id, call.message.message_id)

    elif call.data.startswith("app_"):
        tid = call.data.split("_")[1]
        auth_users[tid] = True
        save_data(AUTH_FILE, auth_users)
        bot.send_message(tid, "🎉 **Congratulations!**\nAdmin has approved your request. Use /start to begin.")
        bot.edit_message_text(f"✅ User `{tid}` has been approved!", ADMIN_ID, call.message.message_id, parse_mode="Markdown")

    elif call.data.startswith("rej_"):
        tid = call.data.split("_")[1]
        bot.send_message(tid, "❌ Sorry, your authorization request was rejected.")
        bot.edit_message_text(f"❌ User `{tid}` was rejected.", ADMIN_ID, call.message.message_id, parse_mode="Markdown")

# --- MAIN BUTTON LOGIC ---

@bot.message_handler(func=lambda m: True)
def handle_all(message):
    uid = str(message.chat.id)
    if uid not in auth_users and message.chat.id != ADMIN_ID:
        return

    if message.text == "📝 Login Account":
        msg = bot.send_message(uid, "📧 **Email:Password** format mein details bhejein:")
        bot.register_next_step_handler(msg, process_manual_input)
    
    elif message.text == "🔄 New Generate":
        if uid in user_accounts:
            acc = user_accounts[uid]
            process_mnit_login(message, acc['email'], acc['password'])
        else:
            bot.send_message(uid, "❌ Pehle account login karein!")

    elif message.text == "🚪 Logout":
        if uid in user_accounts:
            del user_accounts[uid]
            save_data(DATA_FILE, user_accounts)
            bot.reply_to(message, "✅ Account successfully logged out!")
        else:
            bot.reply_to(message, "No account to logout.")

    elif message.chat.id == ADMIN_ID:
        if message.text == "⚙️ Admin Panel":
            bot.send_message(ADMIN_ID, "🛠 **Admin Settings Panel**", reply_markup=get_admin_panel())
        elif message.text == "👥 Total Users":
            bot.reply_to(message, f"Total Users: {len(auth_users)}")
        elif message.text == "📜 List Users":
            lst = "\n".join([f"`{u}`" for u in auth_users.keys()])
            bot.reply_to(message, f"Approved IDs:\n{lst if lst else 'None'}")
        elif message.text == "➕ Add User":
            msg = bot.reply_to(message, "Enter ID to Approve:")
            bot.register_next_step_handler(msg, lambda m: (auth_users.update({m.text: True}), save_data(AUTH_FILE, auth_users), bot.reply_to(m, "Done!")))
        elif message.text == "➖ Remove User":
            msg = bot.reply_to(message, "Enter ID to Remove:")
            bot.register_next_step_handler(msg, lambda m: (auth_users.pop(m.text, None), save_data(AUTH_FILE, auth_users), bot.reply_to(m, "Removed!")))
        elif message.text == "🏠 User Menu":
            bot.send_message(ADMIN_ID, "Switching to User View...", reply_markup=get_main_menu(ADMIN_ID))

def process_manual_input(message):
    if ":" in message.text:
        email, pwd = message.text.split(":", 1)
        user_accounts[str(message.chat.id)] = {'email': email.strip(), 'password': pwd.strip()}
        save_data(DATA_FILE, user_accounts)
        process_mnit_login(message, email.strip(), pwd.strip())
    else:
        bot.reply_to(message, "❌ Invalid format. Login cancel.")

def process_mnit_login(message, email, password):
    sent = bot.send_message(message.chat.id, "🔄 **Connecting to MNIT Network...**")
    try:
        url = "https://x.mnitnetwork.com/mapi/v1/mauth/login"
        # Browser-like Headers to fix API Error
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/plain, */*",
            "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
            "Origin": "https://x.mnitnetwork.com",
            "Referer": "https://x.mnitnetwork.com/"
        }
        payload = {"email": email, "password": password}
        
        response = requests.post(url, json=payload, headers=headers, timeout=20)
        
        if response.status_code == 200:
            res_data = response.json()
            if res_data.get("meta", {}).get("status") == "success":
                tk = res_data["data"]["token"]
                bot.edit_message_text(f"✅ **Token Extracted!**\n\n🔑 **Token:**\n```\n{tk}\n```\n📅 **Expiry:** `{get_expiry(tk)}`", 
                                      message.chat.id, sent.message_id, parse_mode="Markdown")
            else:
                bot.edit_message_text(f"❌ **Login Fail:** {res_data.get('message')}", message.chat.id, sent.message_id)
        else:
            bot.edit_message_text(f"❌ **Server Error:** {response.status_code}\nTry again later.", message.chat.id, sent.message_id)
            
    except Exception as e:
        bot.edit_message_text(f"⚠️ **Network Timeout!** API is not responding.", message.chat.id, sent.message_id)

print("Bot is Live...")
bot.infinity_polling()
