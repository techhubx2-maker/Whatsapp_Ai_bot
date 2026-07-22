import requests
from groq import Groq
import os
import sqlite3
import logging
from datetime import datetime

from telegram import Update, Bot, ReplyKeyboardMarkup, ReplyKeyboardRemove
from telegram.ext import Updater, CommandHandler, MessageHandler, Filters, ConversationHandler, CallbackContext
from dotenv import load_dotenv
load_dotenv(override=True)


BOT_TOKEN = os.getenv("BOT_TOKEN")
GOOGLE_SHEET_URL = os.getenv("GOOGLE_SHEET_URL")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
WP_PRODUCTS_API = os.getenv("WP_PRODUCTS_API")
print("=" * 60)
print("BOT TOKEN:", BOT_TOKEN)
print("GOOGLE_SHEET_URL:", GOOGLE_SHEET_URL)
print("=" * 60)
if not BOT_TOKEN:
	raise RuntimeError("Please set BOT_TOKEN in environment or .env file")

DB_PATH = os.getenv("LEADS_DB", "leads.db")

logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)
logger = logging.getLogger(__name__)
client = Groq(api_key=GROQ_API_KEY)

# Customer Details
CUSTOMER_NAME, CUSTOMER_LOCATION = range(2)

# Lead States
NAME, PHONE, TIME, NOTES = range(4)


def init_db(path=DB_PATH):

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS leads(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        phone TEXT,
        preferred_time TEXT,
        notes TEXT,
        created_at TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS users(
        chat_id TEXT PRIMARY KEY,
        first_seen TEXT
    )
    """)

    conn.commit()
    conn.close()

def is_new_user(chat_id):

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute(
        "SELECT chat_id FROM users WHERE chat_id=?",
        (str(chat_id),)
    )

    row = cur.fetchone()

    conn.close()

    return row is None


def save_user(chat_id):

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute(
        "INSERT OR IGNORE INTO users(chat_id, first_seen) VALUES(?,?)",
        (
            str(chat_id),
            datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        )
    )

    conn.commit()
    conn.close()
def add_lead(name, phone, preferred_time, notes, path=DB_PATH):
	conn = sqlite3.connect(path)
	cur = conn.cursor()
	cur.execute(
		"INSERT INTO leads (name, phone, preferred_time, notes, created_at) VALUES (?, ?, ?, ?, ?)",
		(name, phone, preferred_time, notes, datetime.utcnow().isoformat()),
	)
	conn.commit()
	lead_id = cur.lastrowid
	conn.close()
	return lead_id


def list_leads(path=DB_PATH):
	conn = sqlite3.connect(path)
	cur = conn.cursor()
	cur.execute("SELECT id, name, phone, preferred_time, notes, created_at FROM leads ORDER BY id DESC")
	rows = cur.fetchall()
	conn.close()
	return rows


def get_lead(lead_id, path=DB_PATH):
	conn = sqlite3.connect(path)
	cur = conn.cursor()
	cur.execute("SELECT id, name, phone, preferred_time, notes, created_at FROM leads WHERE id = ?", (lead_id,))
	row = cur.fetchone()
	conn.close()
	return row

def start(update: Update, context: CallbackContext):

    context.user_data.clear()

    update.message.reply_text(
        "👋 Welcome to TechHubX Digital Solutions Pvt Ltd.\n\n"
        "👤 Please enter your Name."
    )

    context.user_data["waiting_name"] = True
    context.user_data["customer_name"] = ""

def newlead_start(update: Update, context: CallbackContext):
	update.message.reply_text("Please send the lead's full name:")
	return NAME


def name_handler(update: Update, context: CallbackContext):
	context.user_data['lead_name'] = update.message.text.strip()
	update.message.reply_text("Send the phone number:")
	return PHONE


def phone_handler(update: Update, context: CallbackContext):
	context.user_data['lead_phone'] = update.message.text.strip()
	update.message.reply_text("Preferred call time (optional, e.g. 'Tomorrow 3pm') or send /skip:")
	return TIME


def time_handler(update: Update, context: CallbackContext):
	context.user_data['lead_time'] = update.message.text.strip()
	update.message.reply_text("Any notes? Send text or /skip:")
	return NOTES


def notes_handler(update: Update, context: CallbackContext):
	context.user_data['lead_notes'] = update.message.text.strip()
	name = context.user_data.get('lead_name')
	phone = context.user_data.get('lead_phone')
	time_pref = context.user_data.get('lead_time')
	notes = context.user_data.get('lead_notes')
	lead_id = add_lead(name, phone, time_pref, notes)
	update.message.reply_text(f"Lead saved with id {lead_id}.")
	context.user_data.clear()
	return ConversationHandler.END


def skip_time(update: Update, context: CallbackContext):
	context.user_data['lead_time'] = ''
	update.message.reply_text("Any notes? Send text or /skip:")
	return NOTES


def skip_notes(update: Update, context: CallbackContext):
	context.user_data['lead_notes'] = ''
	name = context.user_data.get('lead_name')
	phone = context.user_data.get('lead_phone')
	time_pref = context.user_data.get('lead_time')
	notes = context.user_data.get('lead_notes')
	lead_id = add_lead(name, phone, time_pref, notes)
	update.message.reply_text(f"Lead saved with id {lead_id}.")
	context.user_data.clear()
	return ConversationHandler.END


def cancel(update: Update, context: CallbackContext):
	update.message.reply_text('Lead creation cancelled.', reply_markup=ReplyKeyboardRemove())
	context.user_data.clear()
	return ConversationHandler.END


def listleads(update: Update, context: CallbackContext):
	rows = list_leads()
	if not rows:
		update.message.reply_text("No leads yet.")
		return
	lines = []
	for r in rows[:50]:
		lines.append(f"{r[0]}: {r[1]} | {r[2]} | {r[3]} | {r[4]}")
	text = "\n".join(lines)
	update.message.reply_text(text)


def export_csv(update: Update, context: CallbackContext):
	import csv
	rows = list_leads()
	if not rows:
		update.message.reply_text("No leads to export.")
		return
	fname = f"leads_export_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}.csv"
	with open(fname, 'w', newline='', encoding='utf-8') as f:
		writer = csv.writer(f)
		writer.writerow(['id', 'name', 'phone', 'preferred_time', 'notes', 'created_at'])
		writer.writerows(rows)
	with open(fname, 'rb') as f:
		update.message.reply_document(document=f, filename=fname)


def lead_info(update: Update, context: CallbackContext):
	args = context.args
	if not args:
		update.message.reply_text('Usage: /lead <id>')
		return
	try:
		lead_id = int(args[0])
	except ValueError:
		update.message.reply_text('Invalid id')
		return
	row = get_lead(lead_id)
	if not row:
		update.message.reply_text('Lead not found')
		return
	text = f"ID: {row[0]}\nName: {row[1]}\nPhone: {row[2]}\nTime: {row[3]}\nNotes: {row[4]}\nCreated: {row[5]}"
	update.message.reply_text(text)


def make_twilio_client():
	try:
		from twilio.rest import Client
	except Exception:
		return None
	sid = os.getenv('TWILIO_ACCOUNT_SID')
	token = os.getenv('TWILIO_AUTH_TOKEN')
	if not sid or not token:
		return None
	return Client(sid, token)


def call_lead(update: Update, context: CallbackContext):
	client = make_twilio_client()
	if not client:
		update.message.reply_text('Twilio not configured. Set TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN.')
		return
	args = context.args
	if not args:
		update.message.reply_text('Usage: /call <lead_id>')
		return
	try:
		lead_id = int(args[0])
	except ValueError:
		update.message.reply_text('Invalid id')
		return
	row = get_lead(lead_id)
	if not row:
		update.message.reply_text('Lead not found')
		return
	to_number = row[2]
	from_number = os.getenv('TWILIO_FROM_NUMBER')
	if not from_number:
		update.message.reply_text('Set TWILIO_FROM_NUMBER in environment.')
		return
	try:
		call = client.calls.create(to=to_number, from_=from_number, url=os.getenv('TWILIO_CALL_URL', 'http://demo.twilio.com/docs/voice.xml'))
		update.message.reply_text(f'Call initiated, SID: {call.sid}')
	except Exception as e:
		update.message.reply_text(f'Call failed: {e}')


def sms_lead(update: Update, context: CallbackContext):
	client = make_twilio_client()
	if not client:
		update.message.reply_text('Twilio not configured. Set TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN.')
		return
	args = context.args
	if not args:
		update.message.reply_text('Usage: /sms <lead_id> <message>')
		return
	try:
		lead_id = int(args[0])
	except ValueError:
		update.message.reply_text('Invalid id')
		return
	row = get_lead(lead_id)
	if not row:
		update.message.reply_text('Lead not found')
		return
	to_number = row[2]
	from_number = os.getenv('TWILIO_FROM_NUMBER')
	if not from_number:
		update.message.reply_text('Set TWILIO_FROM_NUMBER in environment.')
		return
	message_text = ' '.join(context.args[1:]) or f"Hello {row[1]}, regarding your interest at techhubx.in"
	try:
		msg = client.messages.create(body=message_text, from_=from_number, to=to_number)
		update.message.reply_text(f'SMS sent, SID: {msg.sid}')
	except Exception as e:
		update.message.reply_text(f'SMS failed: {e}')
def get_products():
    try:
        response = requests.get(WP_PRODUCTS_API, timeout=10)

        if response.status_code == 200:

            products = response.json()

            print("=" * 80)
            print("WORDPRESS PRODUCTS")
            print(products[0].keys())   # Print only the first product
            print("=" * 80)

            return products

    except Exception as e:
        print("WordPress Error:", e)

    return []
def get_categories():

    products = get_products()

    categories = set()

    for product in products:

        # category is now a LIST from WordPress
        for cat in product.get("category", []):

            categories.add(cat)

    print("=" * 80)
    print("CATEGORIES")
    print(categories)
    print("=" * 80)

    return sorted(categories)
def get_sizes(category):

    products = get_products()

    sizes = set()

    for product in products:

        if category in product.get("category", []):

            name = product["name"]

            import re

            match = re.search(r'(\d+)\s*Inch', name, re.I)

            if match:

                sizes.add(match.group(1) + " Inch")

    return sorted(sizes)
def save_chat(
    chat_id,
    username,
    customer_name,
    phone,
    location,
    user_message,
    bot_reply
):

    data = {
        "datetime": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "chat_id": str(chat_id),
        "username": username or "",
        "customer_name": customer_name,
        "phone": phone,
        "location": location,
        "customer_message": user_message,
        "bot_reply": bot_reply
    }

    print("\n" + "="*80)
    print("STEP 1 : PREPARING DATA")
    print(data)
    print("="*80)

    try:

        print("STEP 2 : Sending POST Request...")
        print("URL :", GOOGLE_SHEET_URL)

        response = requests.post(
            GOOGLE_SHEET_URL,
            json=data,
            timeout=20
        )

        print("="*80)
        print("STEP 3 : RESPONSE RECEIVED")
        print("Status Code :", response.status_code)
        print("Headers :", response.headers)
        print("Body :", response.text)
        print("="*80)

        if response.status_code == 200:
            print("✅ Data Successfully Sent")

        else:
            print("❌ Google returned error")

    except Exception as e:

        print("="*80)
        print("❌ EXCEPTION")
        print(type(e))
        print(e)
        print("="*80)
def validate_name(name):

    completion = client.chat.completions.create(

        model="llama-3.3-70b-versatile",

        messages=[
            {
                "role": "system",
                "content": """
You are a name validator.

Determine whether the user's message is a real person's name.

Examples

Rishabh Gupta -> YES
Rahul -> YES
Amit Kumar -> YES

hello -> NO
hi -> NO
digital board -> NO
smart panel -> NO
camera -> NO
55 inch -> NO
price -> NO
need digital board -> NO
any -> NO
ok -> NO

Reply ONLY with

YES

or

NO
"""
            },
            {
                "role":"user",
                "content":name
            }
        ]
    )

    return completion.choices[0].message.content.strip().upper()
def validate_city(city):

    completion = client.chat.completions.create(

        model="llama-3.3-70b-versatile",

        messages=[
            {
                "role":"system",
                "content":"""
You are a city validator.

Determine whether the user's message is a valid city, district, state or location.

Examples

Jhansi -> YES
Delhi -> YES
Noida -> YES
Mumbai -> YES
Lucknow -> YES
Sector 63 Noida -> YES
Bhopal -> YES

digital board -> NO
camera -> NO
hello -> NO
hi -> NO
price -> NO
need smart board -> NO
75 inch -> NO
panel -> NO

Reply ONLY

YES

or

NO
"""
            },
            {
                "role":"user",
                "content":city
            }
        ]
    )

    return completion.choices[0].message.content.strip().upper()
def detect_category(message):

    completion = client.chat.completions.create(

        model="llama-3.3-70b-versatile",

        messages=[
            {
                "role": "system",
                "content": """
You are a product classifier.

Available Categories:

1. Digital Boards
2. PTZ Cameras
3. LED Lights
4. Microphones
5. Studio Setup
6. Accessories

Return ONLY JSON.

Example:

{
 "category":"Digital Boards",
 "next_step":"size"
}

If you don't know the category return:

{
 "category":"unknown"
}
"""
            },
            {
                "role": "user",
                "content": message
            }
        ]
    )

    return completion.choices[0].message.content
def ask_ai(question):

    products = get_products()

    completion = client.chat.completions.create(

        model="llama-3.3-70b-versatile",

        messages=[
            {
                "role": "system",
                "content": f"""
You are TechHubX AI Assistant.

Website Products:

{products}

Rules:

1. Answer ONLY using the website products.

2. Show only matching products.

3. Never invent products.

4. Include:
- Product Name
- Price
- Short Description
- Product Link

5. If image exists include Image URL.

6. Keep answers short.
"""
            },
            {
                "role": "user",
                "content": question
            }
        ]
    )

    return completion.choices[0].message.content
def category_next_step(category):

    completion = client.chat.completions.create(

        model="llama-3.3-70b-versatile",

        messages=[
            {
                "role": "system",
                "content": """
You are deciding the next conversation step.

Rules:

Digital Board -> SIZE -> PRODUCT

PTZ Camera -> PRODUCT

Light -> PRODUCT

Microphone -> PRODUCT

Studio Setup -> PRODUCT

Accessories -> PRODUCT

Return ONLY one word.

SIZE

or

PRODUCT
"""
            },
            {
                "role": "user",
                "content": category
            }
        ]
    )

    return completion.choices[0].message.content.strip().upper()
def ai_chat(update: Update, context: CallbackContext):

    chat_id = update.effective_chat.id
    user_message = update.message.text.strip()

    # Ask for customer name
    if "customer_name" not in context.user_data:

        context.user_data["waiting_name"] = True
        context.user_data["customer_name"] = ""

        update.message.reply_text(
            "👋 Welcome to TechHubX Digital Solutions Pvt Ltd.\n\n"
            "👤 Please enter your Name."
        )

        return

    # Save customer name
    if context.user_data.get("waiting_name"):

        result = validate_name(user_message)

        print(result)

        if result != "YES":

            update.message.reply_text(
                "❌ Please enter your full name.\n\nExample:\nRishabh Gupta"
            )

            return

        context.user_data["customer_name"] = user_message

        context.user_data["waiting_name"] = False
        context.user_data["waiting_location"] = True

        update.message.reply_text(
            "📍 Please enter your City / Location."
        )

        return

    # Save customer location
    if context.user_data.get("waiting_location"):

        result = validate_city(user_message)

        print(result)

        if result != "YES":

            update.message.reply_text(
                "📍 Please enter your City or Location.\n\nExample:\nNoida\nDelhi\nJhansi"
            )

            return


        context.user_data["customer_location"] = user_message

        context.user_data["waiting_location"] = False

        categories = get_categories()

        # Save categories for later
        context.user_data["categories"] = categories
        context.user_data["waiting_category"] = True

        category_text = "\n".join(
            f"{i}. {category}"
            for i, category in enumerate(categories, start=1)
        )

        update.message.reply_text(
            f"😊 Thank you {context.user_data['customer_name']} from {context.user_data['customer_location']}.\n\n"
            "We offer the following product categories:\n\n"
            f"{category_text}\n\n"
            "👉 Please tell me which category you're interested in."
        )

        return

    if is_new_user(chat_id):
        save_user(chat_id)
##########################################################
    # Customer selected category
    ##########################################################

    if context.user_data.get("waiting_category"):

        categories = context.user_data["categories"]

        prompt = f"""
    Available Categories

    {categories}

    Customer Message:
    {user_message}

    Match the customer's message with one category.

    Examples

    1 -> Digital Board
    Digital Board -> Digital Board
    Smart Board -> Digital Board
    Interactive Panel -> Digital Board

    Camera -> PTZ Camera
    PTZ -> PTZ Camera

    Light -> Light
    LED -> Light

    Return ONLY category name.

    If no category matches return UNKNOWN.
    """

        result = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {
                    "role":"system",
                    "content":prompt
                }
            ]
        )

        selected_category = result.choices[0].message.content.strip()

        if selected_category == "UNKNOWN":

            update.message.reply_text(
                "Please select a valid category."
            )

            return

        context.user_data["selected_category"] = selected_category

        context.user_data["waiting_category"] = False
        next_step = category_next_step(selected_category)
        if next_step == "SIZE":

            sizes = get_sizes(selected_category)

            context.user_data["sizes"] = sizes
            context.user_data["waiting_size"] = True

            size_text = "\n".join(
                f"{i}. {size}"
                for i, size in enumerate(sizes, start=1)
            )

            update.message.reply_text(
                f"We have these {selected_category} sizes:\n\n"
                f"{size_text}\n\n"
                "Which size are you looking for?"
            )

            return


        prompt = f"""
        Website Products:

        {get_products()}

        Customer selected category:

        {selected_category}

        Show ONLY matching products.

        Include

        • Product Name
        • Price
        • Description
        • Product Link
        """

        reply = ask_ai(prompt)

        update.message.reply_text(reply)

        return
        

    ##########################################################
    # Customer selected size
    ##########################################################

    if context.user_data.get("waiting_size"):

        sizes = context.user_data["sizes"]

        prompt = f"""
    Available Sizes

    {sizes}

    Customer Message:
    {user_message}

    The customer can reply using:

    1
    2
    3
    4
    5

    or

    55
    55 inch
    65
    65 inch
    75
    75 inch
    86
    86 inch
    98
    98 inch

    Mapping

    1 = 55 Inch
    2 = 65 Inch
    3 = 75 Inch
    4 = 86 Inch
    5 = 98 Inch

    Return ONLY one of:

    55 Inch
    65 Inch
    75 Inch
    86 Inch
    98 Inch

    If nothing matches return:

    UNKNOWN
    """

        result = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {
                    "role": "system",
                    "content": prompt
                }
            ]
        )

        selected_size = result.choices[0].message.content.strip()

        if selected_size == "UNKNOWN":

            update.message.reply_text(
                "Please select a valid size."
            )

            return

        context.user_data["waiting_size"] = False

        category = context.user_data["selected_category"]

        question = f"""
    Category:
    {category}

    Size:
    {selected_size}

    Show ONLY matching products.

    Include:
    • Product Name
    • Price
    • Description
    • Product Link
    """

        reply = ask_ai(question)

        update.message.reply_text(reply)

        save_chat(
            chat_id=chat_id,
            username=update.effective_user.username or "",
            customer_name=context.user_data.get("customer_name",""),
            phone=context.user_data.get("customer_phone",""),
            location=context.user_data.get("customer_location",""),
            user_message=user_message,
            bot_reply=reply
        )

        return
def error_handler(update: object, context: CallbackContext) -> None:
	logger.error(msg="Exception while handling an update:", exc_info=context.error)


def main():
    init_db()

    updater = Updater(BOT_TOKEN, use_context=True)
    dp = updater.dispatcher

    conv = ConversationHandler(
        entry_points=[CommandHandler('newlead', newlead_start)],
        states={
            NAME: [MessageHandler(Filters.text & ~Filters.command, name_handler)],
            PHONE: [MessageHandler(Filters.text & ~Filters.command, phone_handler)],
            TIME: [
                MessageHandler(Filters.text & ~Filters.command, time_handler),
                CommandHandler('skip', skip_time)
            ],
            NOTES: [
                MessageHandler(Filters.text & ~Filters.command, notes_handler),
                CommandHandler('skip', skip_notes)
            ],
        },
        fallbacks=[CommandHandler('cancel', cancel)],
    )

    dp.add_handler(CommandHandler('start', start))
    dp.add_handler(conv)
    dp.add_handler(CommandHandler('listleads', listleads))
    dp.add_handler(CommandHandler('export', export_csv))
    dp.add_handler(CommandHandler('lead', lead_info))
    dp.add_handler(CommandHandler('call', call_lead))
    dp.add_handler(CommandHandler('sms', sms_lead))

    dp.add_handler(
        MessageHandler(
            Filters.text & ~Filters.command,
            ai_chat
        )
    )

    dp.add_error_handler(error_handler)

    updater.start_polling()
    updater.idle()

if __name__ == '__main__':
	main()
