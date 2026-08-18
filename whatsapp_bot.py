import requests
from groq import Groq
import os
import logging
from datetime import datetime
from flask import Flask, request, jsonify
import json
import re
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
# USER MEMORY
# ======================================================

users = {}

def save_user(phone):
    if phone not in users:
        users[phone] = {
            "state": "WAITING_NAME",
            "customer_name": "",
            "customer_location": "",
            "selected_category": "",
            "selected_size": "",
            "categories": [],
            "sizes": []
        }


def get_user(phone):
    save_user(phone)
    return users[phone]


def update_user_state(phone, state):
    save_user(phone)
    users[phone]["state"] = state


def get_user_state(phone):
    save_user(phone)
    return users[phone]["state"]


def save_customer_name(phone, name):
    save_user(phone)
    users[phone]["customer_name"] = name


def get_customer_name(phone):
    save_user(phone)
    return users[phone]["customer_name"]


def save_customer_location(phone, location):
    save_user(phone)
    users[phone]["customer_location"] = location


def get_customer_location(phone):
    save_user(phone)
    return users[phone]["customer_location"]


def save_selected_category(phone, category):
    save_user(phone)
    users[phone]["selected_category"] = category


def get_selected_category(phone):
    save_user(phone)
    return users[phone]["selected_category"]


def save_categories(phone, categories):
    save_user(phone)
    users[phone]["categories"] = categories


def get_saved_categories(phone):
    save_user(phone)
    return users[phone]["categories"]


def save_sizes(phone, sizes):
    save_user(phone)
    users[phone]["sizes"] = sizes


def get_saved_sizes(phone):
    save_user(phone)
    return users[phone]["sizes"]


def save_selected_size(phone, size):
    save_user(phone)
    users[phone]["selected_size"] = size


def get_selected_size(phone):
    save_user(phone)
    return users[phone]["selected_size"]
# ======================================================
# CUSTOMER STATES
# ======================================================

CUSTOMER_NAME = 0
CUSTOMER_LOCATION = 1

NAME = 0
PHONE = 1
TIME = 2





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
    print("=" * 60)
    print("SENDING MESSAGE")
    print("PHONE:", phone)
    print("MESSAGE:")
    print(message)
    print("=" * 60)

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
    print("META RESPONSE")
    print("Status Code:", response.status_code)
    print("Response:")
    print(response.text)
    print("=" * 60)

    print("=" * 60)
    print("Status:", response.status_code)
    print(response.text)
    print("=" * 60)

    return response

def get_products():

    try:

        response = requests.get(
            WP_PRODUCTS_API,
            timeout=20
        )

        if response.status_code == 200:
            return response.json()

        return []

    except Exception as e:

        print("Product API Error:", e)

        return []
# ==========================================
# LEAD INFO
# ==========================================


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

# ==========================================================
# WAITING FOR CUSTOMER NAME
# ==========================================================

    user = get_user(phone)
    state = user["state"]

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
            print(users)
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
# SAVE SELECTED CATEGORY
# ======================================================


# ======================================================
# VALIDATE NAME
# ======================================================

def validate_name(name):

    name = name.strip()

    if len(name.split()) >= 2:
        return "YES"

    return "NO"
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

    user_message = user_message.strip()

    # ======================================================
    # AUTO GREETING
    # ======================================================

    greeting_words = [
        "hi",
        "hii",
        "hiii",
        "hello",
        "hey",
        "hey there",
        "good morning",
        "good afternoon",
        "good evening"
    ]

    if user_message.lower() in greeting_words:

        greeting = (
            "👋 Welcome to TechHubX Digital Solutions Pvt Ltd!\n\n"
            "Thank you for contacting us. 😊\n\n"
            "👤 Please enter your *Full Name*.\n\n"
            "Example:\n"
            "Rishabh Gupta"
        )

        update_user_state(phone, "WAITING_NAME")

        send_whatsapp_message(
            phone,
            greeting
        )

        print("✅ GREETING AUTO-REPLY SENT")

        return

    state = get_user_state(phone)

    print("=" * 50)
    print("CURRENT STATE")
    print(state)
    print("=" * 50)

    print("STATE :", state)
    print("=" * 50)
    print("CURRENT STATE")
    print(state)
    print("=" * 50)

    print("STATE :", state)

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
# ======================================================
# WAITING LOCATION
# ======================================================

    if state == "WAITING_LOCATION":

        result = validate_city(user_message)

        if result != "YES":

            send_whatsapp_message(
                phone,
                "📍 Please enter a valid City.\n\nExample:\nNoida\nDelhi\nJhansi"
            )

            return

        save_customer_location(
            phone,
            user_message
        )

        update_user_state(
            phone,
            "WAITING_CATEGORY"
        )

        categories = get_categories()
        save_categories(phone, categories)
        send_categories(phone)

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
# ======================================================
# SAVE SELECTED SIZE
# ======================================================


    # ======================================================
# WAITING SIZE
# ======================================================

    if state == "WAITING_SIZE":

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

    If nothing matches return UNKNOWN.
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

        save_selected_size(phone, selected_size)

        update_user_state(phone, "PRODUCT_SENT")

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

        send_whatsapp_message(phone, reply)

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

    print("=" * 80)
    print("📩 WHATSAPP WEBHOOK RECEIVED")
    print("=" * 80)

    try:

        data = request.get_json(silent=True)

        print("WEBHOOK DATA:")
        print(json.dumps(data, indent=4))

        if not data:
            print("❌ No JSON data received")
            return "OK", 200

        # -------------------------------------------------
        # META WEBHOOK STRUCTURE
        # -------------------------------------------------

        entry = data.get("entry", [])

        if not entry:
            print("❌ No entry found")
            return "OK", 200

        changes = entry[0].get("changes", [])

        if not changes:
            print("❌ No changes found")
            return "OK", 200

        value = changes[0].get("value", {})

        # -------------------------------------------------
        # CHECK MESSAGE
        # -------------------------------------------------

        messages = value.get("messages", [])

        if not messages:
            print("ℹ️ Webhook received, but no customer message")
            return "OK", 200

        message = messages[0]

        print("MESSAGE OBJECT:")
        print(json.dumps(message, indent=4))

        # -------------------------------------------------
        # ONLY PROCESS TEXT MESSAGES
        # -------------------------------------------------

        if message.get("type") != "text":

            print("ℹ️ Message is not text")
            return "OK", 200

        phone = message.get("from")

        user_message = (
            message.get("text", {})
            .get("body", "")
            .strip()
        )

        if not phone:
            print("❌ Phone number not found")
            return "OK", 200

        if not user_message:
            print("❌ Message text not found")
            return "OK", 200

        print("=" * 80)
        print("✅ CUSTOMER MESSAGE RECEIVED")
        print("PHONE:", phone)
        print("MESSAGE:", user_message)
        print("=" * 80)

        # -------------------------------------------------
        # SEND TO AI CHAT
        # -------------------------------------------------

        print("➡️ CALLING AI_CHAT")

        ai_chat(
            phone,
            user_message
        )

        print("✅ AI_CHAT COMPLETED")

    except Exception as e:

        print("=" * 80)
        print("❌ WEBHOOK ERROR")
        print(type(e).__name__)
        print(str(e))
        logger.exception(e)
        print("=" * 80)

    return "OK", 200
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
    import os

    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)