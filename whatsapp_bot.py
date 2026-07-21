import os
import sqlite3
import logging
from datetime import datetime
from flask import Flask, request, jsonify
import requests
from groq import Groq
import os
from dotenv import load_dotenv



BASE_DIR = os.path.dirname(os.path.abspath(__file__))
dotenv_path = os.path.join(BASE_DIR, ".env")

print("Loading ENV from:", dotenv_path)

load_dotenv(dotenv_path, override=True)
print("BASE_DIR =", BASE_DIR)
print("DOTENV PATH =", dotenv_path)
print("ENV EXISTS =", os.path.exists(dotenv_path))
META_ACCESS_TOKEN = os.getenv("META_ACCESS_TOKEN")
META_PHONE_NUMBER_ID = os.getenv("META_PHONE_NUMBER_ID")
META_VERIFY_TOKEN = os.getenv("META_VERIFY_TOKEN")

print("META_ACCESS_TOKEN =", repr(META_ACCESS_TOKEN))
print("META_PHONE_NUMBER_ID =", repr(META_PHONE_NUMBER_ID))
print("META_VERIFY_TOKEN =", repr(META_VERIFY_TOKEN))
print("META_ACCESS_TOKEN =", META_ACCESS_TOKEN)
print("META_PHONE_NUMBER_ID =", META_PHONE_NUMBER_ID)
print("META_VERIFY_TOKEN =", META_VERIFY_TOKEN)

# ======================================================
# OTHER CONFIG
# ======================================================

GOOGLE_SHEET_URL = os.getenv("GOOGLE_SHEET_URL")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
WP_PRODUCTS_API = os.getenv("WP_PRODUCTS_API")
DB_PATH = os.getenv("LEADS_DB", "leads.db")

# ======================================================
# VALIDATION
# ======================================================

required = {
    "META_ACCESS_TOKEN": META_ACCESS_TOKEN,
    "META_PHONE_NUMBER_ID": META_PHONE_NUMBER_ID,
    "META_VERIFY_TOKEN": META_VERIFY_TOKEN,
    "GOOGLE_SHEET_URL": GOOGLE_SHEET_URL,
    "GROQ_API_KEY": GROQ_API_KEY,
    "WP_PRODUCTS_API": WP_PRODUCTS_API
}

print("=" * 60)
print("Environment Variables")
print("=" * 60)

for key, value in required.items():
    print(f"{key}: {'Loaded' if value else 'Missing'}")

print("=" * 60)

missing = [key for key, value in required.items() if not value]

if missing:
    raise RuntimeError(
        "Missing environment variables: " + ", ".join(missing)
    )

# ======================================================
# LOGGING
# ======================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)

# ======================================================
# GROQ CLIENT
# ======================================================

client = Groq(api_key=GROQ_API_KEY)

# ======================================================
# CUSTOMER STATES
# ======================================================

CUSTOMER_NAME = 0
CUSTOMER_LOCATION = 1

NAME = 0
PHONE = 1
TIME = 2
NOTES = 3
import sqlite3
from datetime import datetime

DB_PATH = "leads.db"

def init_db(path=DB_PATH):

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # ============================================
    # LEADS TABLE
    # ============================================

    cur.execute("""
    CREATE TABLE IF NOT EXISTS leads(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_name TEXT,
        whatsapp_number TEXT,
        city TEXT,
        preferred_time TEXT,
        notes TEXT,
        created_at TEXT
    )
    """)

    # ============================================
    # USERS TABLE
    # ============================================

    cur.execute("""
    CREATE TABLE IF NOT EXISTS users(
        whatsapp_number TEXT PRIMARY KEY,
        customer_name TEXT,
        first_seen TEXT,
        last_seen TEXT
    )
    """)

    conn.commit()
    conn.close()

    print("Database Initialized Successfully")
import sqlite3
from datetime import datetime

DB_PATH = "leads.db"


# ==========================================
# CHECK USER
# ==========================================

def is_new_user(whatsapp_number):

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute(
        """
        SELECT whatsapp_number
        FROM users
        WHERE whatsapp_number=?
        """,
        (str(whatsapp_number),)
    )

    row = cur.fetchone()

    conn.close()

    return row is None


# ==========================================
# SAVE USER
# ==========================================

def save_user(whatsapp_number, customer_name=""):

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    cur.execute(
        """
        INSERT OR IGNORE INTO users
        (
            whatsapp_number,
            customer_name,
            first_seen,
            last_seen
        )
        VALUES (?, ?, ?, ?)
        """,
        (
            str(whatsapp_number),
            customer_name,
            now,
            now
        )
    )

    conn.commit()
    conn.close()


# ==========================================
# UPDATE LAST SEEN
# ==========================================

def update_last_seen(whatsapp_number):

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute(
        """
        UPDATE users
        SET last_seen=?
        WHERE whatsapp_number=?
        """,
        (
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            str(whatsapp_number)
        )
    )

    conn.commit()
    conn.close()


# ==========================================
# ADD LEAD
# ==========================================

def add_lead(
    customer_name,
    whatsapp_number,
    city,
    preferred_time,
    notes,
    path=DB_PATH
):

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    cur.execute(
        """
        INSERT INTO leads
        (
            customer_name,
            whatsapp_number,
            city,
            preferred_time,
            notes,
            created_at
        )
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            customer_name,
            whatsapp_number,
            city,
            preferred_time,
            notes,
            datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
        )
    )

    conn.commit()

    lead_id = cur.lastrowid

    conn.close()

    return lead_id
import sqlite3

DB_PATH = "leads.db"

# ==========================================
# LIST ALL LEADS
# ==========================================

def list_leads(path=DB_PATH):

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    cur.execute("""
        SELECT
            id,
            customer_name,
            whatsapp_number,
            city,
            preferred_time,
            notes,
            created_at
        FROM leads
        ORDER BY id DESC
    """)

    rows = cur.fetchall()

    conn.close()

    return rows


# ==========================================
# GET SINGLE LEAD
# ==========================================

def get_lead(lead_id, path=DB_PATH):

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    cur.execute("""
        SELECT
            id,
            customer_name,
            whatsapp_number,
            city,
            preferred_time,
            notes,
            created_at
        FROM leads
        WHERE id=?
    """, (lead_id,))

    row = cur.fetchone()

    conn.close()

    return row
# ==========================================
# START CONVERSATION
# ==========================================

def start(phone):

    save_user(phone)

    send_whatsapp_message(
        phone,
        "👋 Welcome to TechHubX Digital Solutions Pvt Ltd.\n\n"
        "👤 Please enter your Name."
    )

    update_user_state(phone, "WAITING_NAME")

# ==========================================
# START LEAD CREATION
# ==========================================

def newlead_start(phone):

    send_whatsapp_message(
        phone,
        "👤 Please send the lead's full name."
    )

    update_user_state(phone, "WAITING_LEAD_NAME")
def send_whatsapp_message(phone, message):

    url = f"https://graph.facebook.com/v23.0/{META_PHONE_NUMBER_ID}/messages"

    headers = {
        "Authorization": f"Bearer {META_ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }

    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": phone,
        "type": "text",
        "text": {
            "preview_url": False,
            "body": message
        }
    }

    response = requests.post(
        url,
        headers=headers,
        json=payload,
        timeout=30
    )

    print("=" * 60)
    print("Status:", response.status_code)
    print(response.text)
    print("=" * 60)

    return response
# ==========================================
# LEAD NAME HANDLER
# ==========================================

def name_handler(phone, lead_name):

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute("""
        UPDATE users
        SET customer_name=?,
            state='WAITING_LEAD_PHONE'
        WHERE whatsapp_number=?
    """, (lead_name.strip(), phone))

    conn.commit()
    conn.close()

    send_whatsapp_message(
        phone,
        "📞 Please enter the customer's phone number."
    )


# ==========================================
# LEAD PHONE HANDLER
# ==========================================

def phone_handler(phone, lead_phone):

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute("""
        UPDATE users
        SET lead_phone=?,
            state='WAITING_TIME'
        WHERE whatsapp_number=?
    """, (lead_phone.strip(), phone))

    conn.commit()
    conn.close()

    send_whatsapp_message(
        phone,
        "⏰ Please enter the preferred call time.\n\nExample:\nTomorrow 3 PM\n\nReply 'skip' if not applicable."
    )


# ==========================================
# LEAD TIME HANDLER
# ==========================================

def time_handler(phone, preferred_time):

    if preferred_time.lower() == "skip":
        preferred_time = ""

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute("""
        UPDATE users
        SET preferred_time=?,
            state='WAITING_NOTES'
        WHERE whatsapp_number=?
    """, (preferred_time, phone))

    conn.commit()
    conn.close()

    send_whatsapp_message(
        phone,
        "📝 Please enter any notes.\n\nReply 'skip' if there are no notes."
    )

# ==========================================
# NOTES HANDLER
# ==========================================

def notes_handler(phone, notes):

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    # Save notes
    cur.execute("""
        UPDATE users
        SET notes=?,
            state='COMPLETED'
        WHERE whatsapp_number=?
    """, (notes, phone))

    conn.commit()

    # Get user details
    cur.execute("""
        SELECT
            customer_name,
            lead_phone,
            preferred_time,
            notes
        FROM users
        WHERE whatsapp_number=?
    """, (phone,))

    row = cur.fetchone()

    conn.close()

    if not row:
        send_whatsapp_message(
            phone,
            "Something went wrong. Please start again."
        )
        return

    customer_name = row[0]
    lead_phone = row[1]
    preferred_time = row[2]
    notes = row[3]

    lead_id = add_lead(
        customer_name=customer_name,
        whatsapp_number=lead_phone,
        city="",
        preferred_time=preferred_time,
        notes=notes
    )

    send_whatsapp_message(
        phone,
        f"""✅ Thank you!

Your enquiry has been saved successfully.

Lead ID : {lead_id}

Our team will contact you shortly."""
    )
# ==========================================
# SKIP TIME
# ==========================================

def skip_time(phone):

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute("""
        UPDATE users
        SET preferred_time='',
            state='WAITING_NOTES'
        WHERE whatsapp_number=?
    """, (phone,))

    conn.commit()
    conn.close()

    send_whatsapp_message(
        phone,
        "📝 Please enter your requirement or notes."
    )


# ==========================================
# SKIP NOTES
# ==========================================

def skip_notes(phone):

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    # Save empty notes
    cur.execute("""
        UPDATE users
        SET notes='',
            state='COMPLETED'
        WHERE whatsapp_number=?
    """, (phone,))

    conn.commit()

    # Get user details
    cur.execute("""
        SELECT
            customer_name,
            lead_phone,
            preferred_time,
            notes
        FROM users
        WHERE whatsapp_number=?
    """, (phone,))

    row = cur.fetchone()

    conn.close()

    if not row:
        send_whatsapp_message(
            phone,
            "❌ User not found."
        )
        return

    customer_name = row[0]
    lead_phone = row[1]
    preferred_time = row[2]
    notes = row[3]

    lead_id = add_lead(
        customer_name=customer_name,
        whatsapp_number=lead_phone,
        city="",
        preferred_time=preferred_time,
        notes=notes
    )

    send_whatsapp_message(
        phone,
        f"""✅ Lead Saved Successfully

Lead ID : {lead_id}

Thank you for contacting TechHubX.
Our team will contact you shortly."""
    )
# ==========================================
# CANCEL
# ==========================================

def cancel(phone):

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute("""
        UPDATE users
        SET state='START'
        WHERE whatsapp_number=?
    """, (phone,))

    conn.commit()
    conn.close()

    send_whatsapp_message(
        phone,
        "❌ Lead creation cancelled.\n\nYou can type *Hi* anytime to start again."
    )

# ==========================================
# LIST LEADS
# ==========================================

def listleads(phone):

    rows = list_leads()

    if not rows:

        send_whatsapp_message(
            phone,
            "📋 No leads found."
        )

        return

    message = "📋 *Latest Leads*\n\n"

    for row in rows[:20]:

        message += (
            f"🆔 {row[0]}\n"
            f"👤 {row[1]}\n"
            f"📱 {row[2]}\n"
            f"🏙️ {row[3]}\n"
            f"🕒 {row[4]}\n"
            f"📝 {row[5]}\n"
            f"📅 {row[6]}\n"
            f"------------------------\n"
        )

    send_whatsapp_message(
        phone,
        message
    )

# ==========================================
# LEAD INFO
# ==========================================

def lead_info(phone, lead_id):

    try:
        lead_id = int(lead_id)

    except ValueError:

        send_whatsapp_message(
            phone,
            "❌ Invalid Lead ID.\n\nExample:\nlead 5"
        )

        return

    row = get_lead(lead_id)

    if not row:

        send_whatsapp_message(
            phone,
            "❌ Lead not found."
        )

        return

    text = (
        f"📋 *Lead Details*\n\n"
        f"🆔 ID: {row[0]}\n"
        f"👤 Name: {row[1]}\n"
        f"📱 WhatsApp: {row[2]}\n"
        f"🏙️ City: {row[3]}\n"
        f"🕒 Preferred Time: {row[4]}\n"
        f"📝 Notes: {row[5]}\n"
        f"📅 Created: {row[6]}"
    )

    send_whatsapp_message(
        phone,
        text
    )

def check_whatsapp_config():

    required = [
        "META_ACCESS_TOKEN",
        "META_PHONE_NUMBER_ID",
        "META_VERIFY_TOKEN"
    ]

    missing = []

    for key in required:

        if not os.getenv(key):
            missing.append(key)

    if missing:

        raise RuntimeError(
            "Missing Environment Variables:\n"
            + "\n".join(missing)
        )

    print("✅ Meta WhatsApp Configuration Loaded")

    missing = []

    for key in required:

        if not os.getenv(key):
            missing.append(key)

    if missing:

        raise RuntimeError(
            "Missing Environment Variables:\n"
            + "\n".join(missing)
        )

    print("✅ WhatsApp Configuration Loaded")


# ==========================================================
# SEND WHATSAPP MESSAGE TO LEAD
# ==========================================================

def send_message_to_lead(lead_id, message):

    row = get_lead(lead_id)

    if not row:
        return "Lead not found."

    lead_name = row[1]
    lead_phone = row[2]

    try:

        send_whatsapp_message(
            lead_phone,
            message
        )

        return f"""✅ WhatsApp message sent successfully.

Lead ID : {lead_id}
Name : {lead_name}
Phone : {lead_phone}
"""

    except Exception as e:

        print(e)

        return f"❌ Failed to send WhatsApp message.\n\n{e}"
    

def whatsapp_lead(phone, lead_id, message_text=None):

    try:
        lead_id = int(lead_id)

    except ValueError:

        send_whatsapp_message(
            phone,
            "❌ Invalid Lead ID."
        )

        return

    row = get_lead(lead_id)

    if not row:

        send_whatsapp_message(
            phone,
            "❌ Lead not found."
        )

        return

    customer_name = row[1]
    customer_phone = row[2]

    if not message_text:

        message_text = (
            f"Hello {customer_name},\n\n"
            "Thank you for contacting TechHubX.\n"
            "Our team will contact you shortly."
        )

    try:

        response = send_whatsapp_message(
            customer_phone,
            message_text
        )

        send_whatsapp_message(
            phone,
            "✅ WhatsApp message sent successfully."
        )

        print(response)

    except Exception as e:

        send_whatsapp_message(
            phone,
            f"❌ Failed to send message.\n\n{e}"
        )

# ======================================================
# GET ALL CATEGORIES
# ======================================================

def get_categories():

    products = get_products()

    categories = set()

    for product in products:

        product_categories = product.get("category", [])

        if isinstance(product_categories, list):

            for cat in product_categories:

                if cat:
                    categories.add(cat.strip())

        elif isinstance(product_categories, str):

            categories.add(product_categories.strip())

    categories = sorted(list(categories))

    print("=" * 60)
    print("CATEGORIES")
    print(categories)
    print("=" * 60)

    return categories
def send_categories(phone):

    categories = get_categories()

    if not categories:

        send_whatsapp_message(
            phone,
            "❌ No product categories found."
        )

        return

    message = "📋 *Available Categories*\n\n"

    for i, category in enumerate(categories, start=1):

        message += f"{i}. {category}\n"

    message += "\nReply with the category name."

    send_whatsapp_message(
        phone,
        message
    )

    return sorted(categories)
import re

# ======================================================
# GET AVAILABLE SIZES
# ======================================================

def get_sizes(category):

    products = get_products()

    sizes = set()

    for product in products:

        product_categories = product.get("category", [])

        if isinstance(product_categories, str):
            product_categories = [product_categories]

        if category in product_categories:

            name = product.get("name", "")

            match = re.search(
                r'(\d+)\s*(?:Inch|")',
                name,
                re.IGNORECASE
            )

            if match:

                sizes.add(f"{match.group(1)} Inch")

    return sorted(
        sizes,
        key=lambda x: int(x.split()[0])
    )
# ======================================================
# SEND AVAILABLE SIZES
# ======================================================

def send_sizes(phone, category):

    sizes = get_sizes(category)

    if not sizes:

        send_whatsapp_message(
            phone,
            f"❌ No sizes available for {category}."
        )

        return

    message = f"📏 *Available Sizes for {category}*\n\n"

    for i, size in enumerate(sizes, 1):

        message += f"{i}. {size}\n"

    message += "\nReply with the size."

    send_whatsapp_message(
        phone,
        message
    )
# ======================================================
# SAVE CHAT TO GOOGLE SHEET
# ======================================================

def save_chat(
    whatsapp_number,
    customer_name,
    phone,
    location,
    user_message,
    bot_reply
):

    data = {
        "datetime": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "whatsapp_number": str(whatsapp_number),
        "customer_name": customer_name or "",
        "phone": phone or "",
        "location": location or "",
        "customer_message": user_message or "",
        "bot_reply": bot_reply or ""
    }

    print("\n" + "=" * 80)
    print("GOOGLE SHEET DATA")
    print(data)
    print("=" * 80)

    try:

        response = requests.post(
            GOOGLE_SHEET_URL,
            json=data,
            timeout=20
        )

        if response.status_code == 200:

            print("✅ Chat Saved Successfully")

        else:

            print("❌ Google Sheet Error")
            print(response.status_code)
            print(response.text)

    except Exception as e:

        print("❌ ERROR SAVING CHAT")
        print(e)
# ======================================================
# VALIDATE CUSTOMER CITY
# ======================================================

def validate_city(city):

    try:

        completion = client.chat.completions.create(

            model="llama-3.3-70b-versatile",

            temperature=0,

            messages=[
                {
                    "role": "system",
                    "content": """
You are a city validator.

Determine whether the user's message is a valid city or location.

Accept:

Noida
Delhi
New Delhi
Mumbai
Pune
Hyderabad
Bangalore
Chennai
Kolkata
Ahmedabad
Lucknow
Jhansi
Sector 62 Noida
Greater Noida
Gurgaon
Gurugram
Indore
Bhopal
Jaipur
Patna
Kanpur

Reject:

hello
hi
hey
ok
yes
no
thanks
digital board
interactive panel
camera
ptz camera
55 inch
65 inch
price
quotation
need digital board
abc123
12345
???

Reply ONLY with

YES

or

NO
"""
                },
                {
                    "role": "user",
                    "content": city
                }
            ]
        )

        result = completion.choices[0].message.content.strip().upper()

        return result

    except Exception as e:

        print("City Validation Error:", e)

        return "NO"
# ==========================================================
# WAITING FOR CUSTOMER NAME
# ==========================================================

    state = get_user_state(phone)

    if state == "WAITING_NAME":

        result = validate_name(user_message)

        if result == "YES":

            # Save customer name
            save_customer_name(
                phone,
                user_message.strip()
            )

            # Update user state
            update_user_state(
                phone,
                "WAITING_LOCATION"
            )

            # Ask for location
            send_whatsapp_message(
                phone,
                f"""😊 Nice to meet you, {user_message.strip()}!

    📍 Please enter your City / Location.

    Examples:
    • Noida
    • Delhi
    • Mumbai
    • Sector 62 Noida"""
            )

        else:

            send_whatsapp_message(
                phone,
                """❌ Please enter your full name.

    Example:
    Rishabh Gupta"""
            )

        return
# ======================================================
# VALIDATE CITY
# ======================================================

def validate_city(city):

    try:

        completion = client.chat.completions.create(

            model="llama-3.3-70b-versatile",

            temperature=0,

            messages=[
                {
                    "role": "system",
                    "content": """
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
Gurugram -> YES
Pune -> YES
Hyderabad -> YES
Bangalore -> YES
Ahmedabad -> YES
Jaipur -> YES

digital board -> NO
camera -> NO
interactive panel -> NO
hello -> NO
hi -> NO
price -> NO
quotation -> NO
need smart board -> NO
75 inch -> NO
panel -> NO
ok -> NO
yes -> NO
no -> NO

Reply ONLY with

YES

or

NO
"""
                },
                {
                    "role": "user",
                    "content": city
                }
            ]
        )

        result = completion.choices[0].message.content.strip().upper()

        if result not in ["YES", "NO"]:
            return "NO"

        return result

    except Exception as e:

        print("City Validation Error:", e)

        return "NO"
# ======================================================
# DETECT PRODUCT CATEGORY
# ======================================================

def detect_category(message):

    try:

        completion = client.chat.completions.create(

            model="llama-3.3-70b-versatile",

            temperature=0,

            messages=[
                {
                    "role": "system",
                    "content": """
You are TechHubX Product Classifier.

Available Categories:

1. Digital Boards
2. PTZ Cameras
3. LED Lights
4. Microphones
5. Studio Setup
6. Accessories

Understand synonyms.

Examples

Digital Panel -> Digital Boards
Interactive Board -> Digital Boards
Interactive Display -> Digital Boards
Smart Board -> Digital Boards

Camera -> PTZ Cameras
PTZ -> PTZ Cameras

Mic -> Microphones
Microphone -> Microphones

Light -> LED Lights
LED -> LED Lights

Studio -> Studio Setup

Cable -> Accessories
Stand -> Accessories

Return ONLY JSON.

Example

{
    "category":"Digital Boards",
    "next_step":"size"
}

Unknown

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

        return json.loads(
            completion.choices[0].message.content
        )

    except Exception as e:

        print(e)

        return {
            "category": "unknown"
        }
# ======================================================
# AI PRODUCT SEARCH
# ======================================================

def ask_ai(question):

    products = get_products()

    try:

        completion = client.chat.completions.create(

            model="llama-3.3-70b-versatile",

            temperature=0.3,

            messages=[
                {
                    "role": "system",
                    "content": f"""
You are TechHubX AI Assistant.

Website Products

{products}

Rules

1. Answer ONLY using products from the website.

2. Never invent products.

3. Show only matching products.

4. For every product include

• Product Name
• Price
• Short Description
• Product Link

5. If available also include

• Image URL

6. Keep the reply short.

7. If no product exists simply say

Sorry, we currently don't have that product.
"""
                },
                {
                    "role": "user",
                    "content": question
                }
            ]
        )

        return completion.choices[0].message.content

    except Exception as e:

        print(e)

        return (
            "Sorry, I'm unable to answer right now. "
            "Please try again later."
        )
# ======================================================
# CATEGORY NEXT STEP
# ======================================================

def category_next_step(category):

    try:

        completion = client.chat.completions.create(

            model="llama-3.3-70b-versatile",

            temperature=0,

            messages=[
                {
                    "role": "system",
                    "content": """
You are deciding the next conversation step.

Rules

Digital Boards -> SIZE

PTZ Cameras -> PRODUCT

LED Lights -> PRODUCT

Microphones -> PRODUCT

Studio Setup -> PRODUCT

Accessories -> PRODUCT

Reply ONLY with one word.

SIZE

or

PRODUCT

Never explain.
Never add punctuation.
"""
                },
                {
                    "role": "user",
                    "content": category
                }
            ]
        )

        result = completion.choices[0].message.content.strip().upper()

        if result not in ["SIZE", "PRODUCT"]:
            return "PRODUCT"

        return result

    except Exception as e:

        print("Category Next Step Error:", e)

        return "PRODUCT"
    
# ======================================================
# AI GREETING MESSAGE
# ======================================================
def generate_greeting():

    try:

        print("Generating AI Greeting...")

        completion = client.chat.completions.create(

            model="llama-3.3-70b-versatile",

            temperature=0.9,

            messages=[
                {
                    "role":"system",
                    "content":"""
You are the AI Receptionist of TechHubX Digital Solutions Pvt Ltd.

Generate a different WhatsApp greeting every time.

Welcome the customer warmly.

Ask for their full name.

Maximum 60 words.

Return ONLY the greeting.
"""
                }
            ]
        )

        greeting = completion.choices[0].message.content

        print("AI RESPONSE:")
        print(greeting)

        return greeting

    except Exception as e:

        print("="*80)
        print("GROQ ERROR")
        print(type(e))
        print(e)
        print("="*80)

        raise
# ======================================================
# AI CHAT START
# ======================================================

def ai_chat(phone, user_message):

    print("=" * 80)
    print("INSIDE AI_CHAT")
    print("PHONE :", phone)
    print("MESSAGE :", user_message)
    print("=" * 80)
    state = get_user_state(phone)

    print("STATE :", state)


    return

    # Get current user state
    state = get_user_state(phone)

    # Waiting for Name
    if state == "WAITING_NAME":

        result = validate_name(user_message)

        if result != "YES":

            send_whatsapp_message(
                phone,
                "❌ Please enter your *Full Name*.\n\n"
                "Example:\n"
                "Rishabh Gupta"
            )

            return

        # Save Name
        save_customer_name(
            phone,
            user_message
        )

        update_user_state(
            phone,
            "WAITING_LOCATION"
        )

        send_whatsapp_message(
            phone,
            "📍 Please enter your *City / Location*."
        )

        return

    # ======================================================
    # HANDLE CUSTOMER NAME
    # ======================================================

    if get_user_state(phone) == "WAITING_NAME":

        result = validate_name(user_message)

        print(result)

        if result != "YES":

            send_whatsapp_message(
                phone,
                "❌ Please enter your *Full Name*.\n\n"
                "Example:\n"
                "Rishabh Gupta"
            )

            return

        # Save Customer Name
        save_customer_name(
            phone,
            user_message
        )

        # Update State
        update_user_state(
            phone,
            "WAITING_LOCATION"
        )

        # Ask Location
        send_whatsapp_message(
            phone,
            "📍 Please enter your *City / Location*."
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

    # ======================================================
    # CUSTOMER SELECTED CATEGORY
    # ======================================================

    if get_user_state(phone) == "WAITING_CATEGORY":

        categories = get_saved_categories(phone)

        prompt = f"""
    Available Categories

    {categories}

    Customer Message:
    {user_message}

    Match the customer's message with ONE category.

    Examples

    1 -> Digital Boards
    Digital Board -> Digital Boards
    Smart Board -> Digital Boards
    Interactive Panel -> Digital Boards

    Camera -> PTZ Cameras
    PTZ -> PTZ Cameras

    LED -> LED Lights
    Light -> LED Lights

    Microphone -> Microphones
    Mic -> Microphones

    Studio -> Studio Setup

    Cable -> Accessories
    Stand -> Accessories

    Return ONLY the category name.

    If no category matches return

    UNKNOWN
    """

        try:

            result = client.chat.completions.create(

                model="llama-3.3-70b-versatile",

                temperature=0,

                messages=[
                    {
                        "role": "system",
                        "content": prompt
                    },
                    {
                        "role": "user",
                        "content": user_message
                    }
                ]
            )

            category = result.choices[0].message.content.strip()

            print("Selected Category :", category)

        except Exception as e:

            print(e)

            send_whatsapp_message(
                phone,
                "❌ Unable to identify category. Please try again."
            )

            return

        if category.upper() == "UNKNOWN":

            send_whatsapp_message(
                phone,
                "❌ Please select a valid category from the list."
            )

            return

        # Save selected category
        save_selected_category(
            phone,
            category
        )

        next_step = category_next_step(category)

        if next_step == "SIZE":

            sizes = get_sizes(category)

            save_sizes(phone, sizes)

            update_user_state(
                phone,
                "WAITING_SIZE"
            )

            size_text = "\n".join(
                f"{i}. {size}"
                for i, size in enumerate(sizes, start=1)
            )

            send_whatsapp_message(
                phone,
                f"📏 Available Sizes\n\n{size_text}\n\nReply with Size."
            )

        else:

            update_user_state(
                phone,
                "WAITING_PRODUCT"
            )

            reply = ask_ai(category)

            send_whatsapp_message(
                phone,
                reply
            )

        return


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
        

    # ======================================================
    # CUSTOMER SELECTED SIZE
    # ======================================================

    if get_user_state(phone) == "WAITING_SIZE":

        sizes = get_saved_sizes(phone)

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

If nothing matches return

UNKNOWN
"""

        try:

            result = client.chat.completions.create(

                model="llama-3.3-70b-versatile",

                temperature=0,

                messages=[
                    {
                        "role": "system",
                        "content": prompt
                    },
                    {
                        "role": "user",
                        "content": user_message
                    }
                ]
            )

            selected_size = result.choices[0].message.content.strip()

        except Exception as e:

            print("Size Detection Error:", e)

            send_whatsapp_message(
                phone,
                "❌ Unable to process your request."
            )
            return

        if selected_size.upper() == "UNKNOWN":

            send_whatsapp_message(
                phone,
                "❌ Please select a valid size.\n\nExample:\n55 Inch"
            )
            return

        # Save Selected Size
        save_selected_size(
            phone,
            selected_size
        )

        # Change User State
        update_user_state(
            phone,
            "PRODUCT_SENT"
        )

        category = get_selected_category(phone)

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

Do not show unrelated products.
"""

        reply = ask_ai(question)

        send_whatsapp_message(
            phone,
            reply
        )

        save_chat(
            whatsapp_number=phone,
            customer_name=get_customer_name(phone),
            phone=phone,
            location=get_customer_location(phone),
            user_message=user_message,
            bot_reply=reply
        )

        return
# =====================================================
# FLASK APP
# =====================================================

app = Flask(__name__)

# =====================================================
# INITIALIZE DATABASE
# =====================================================

init_db()

# =====================================================
# META WEBHOOK VERIFICATION
# =====================================================

@app.route("/")
def home():
    return {
        "status": "running",
        "message": "TechHubX WhatsApp Bot is Live"
    }, 200
@app.route("/webhook", methods=["GET"])
def verify():

    mode = request.args.get("hub.mode")
    token = request.args.get("hub.verify_token")
    challenge = request.args.get("hub.challenge")

    if mode == "subscribe" and token == META_VERIFY_TOKEN:
        return challenge, 200

    return "Verification Failed", 403

@app.route("/webhook", methods=["POST"])
def webhook():

    data = request.get_json()

    print(data)

    try:

        value = data["entry"][0]["changes"][0]["value"]

        if "messages" not in value:
            return "OK",200

        phone = value["messages"][0]["from"]

        message = value["messages"][0]["text"]["body"]

        print("PHONE :", phone)
        print("MESSAGE :", message)

        ai_chat(phone, message)

    except Exception as e:

        print(e)

    return "OK",200


# =====================================================
# ERROR HANDLER
# =====================================================

@app.errorhandler(Exception)
def error_handler(error):

    logger.exception(error)

    return "Internal Server Error", 500


# =====================================================
# MAIN
# =====================================================
if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
        debug=False
    )