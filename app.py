import os
import json
import uuid
from flask import Flask, request, send_from_directory, jsonify
from dotenv import load_dotenv
import requests
from openai import OpenAI

load_dotenv()

app = Flask(__name__, static_folder="static", static_url_path="/static")

# Env vars
VERIFY_TOKEN = os.getenv("VERIFY_TOKEN")
WHATSAPP_TOKEN = os.getenv("WHATSAPP_TOKEN")
PHONE_NUMBER_ID = os.getenv("PHONE_NUMBER_ID")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
PORT = int(os.getenv("PORT", 3000))
PRODUCTS_FILE = "products.json"

openai = OpenAI(api_key=OPENAI_API_KEY)

def read_products():
    try:
        with open(PRODUCTS_FILE, "r") as f:
            return json.load(f)
    except FileNotFoundError:
        return []

def write_products(data):
    with open(PRODUCTS_FILE, "w") as f:
        json.dump(data, f, indent=2)

# ---- WhatsApp webhook verification (GET) ----
@app.route("/webhook", methods=["GET"])
def verify_webhook():
    mode = request.args.get("hub.mode")
    token = request.args.get("hub.verify_token")
    challenge = request.args.get("hub.challenge")
    if mode == "subscribe" and token == VERIFY_TOKEN:
        return challenge, 200
    return "Forbidden", 403

# ---- Webhook receiver (POST) ----
@app.route("/webhook", methods=["POST"])
def webhook_receive():
    data = request.get_json()
    app.logger.info("Webhook event: %s", data)
    # Acknowledge quickly
    if data and "entry" in data:
        for entry in data.get("entry", []):
            for change in entry.get("changes", []):
                value = change.get("value", {})
                messages = value.get("messages", [])
                if messages:
                    for message in messages:
                        sender = message.get("from")
                        mtype = message.get("type")
                        if mtype == "text":
                            user_text = message["text"]["body"]
                            app.logger.info("Message from %s: %s", sender, user_text)
                            # Ask OpenAI to parse intent
                            try:
                                intent = ask_openai_intent(user_text)
                            except Exception as e:
                                app.logger.error("OpenAI error: %s", e)
                                send_text_message(sender, "Sorry, I'm having trouble right now.")
                                continue
                            if intent.startswith("SHOW:"):
                                # get product name and try match
                                product_name = intent.split("SHOW:", 1)[1].strip()
                                product = find_product_by_name(product_name)
                                if product:
                                    send_product_message(sender, product["id"])
                                else:
                                    send_text_message(sender, "Sorry, I couldn't find that product.")
                            elif intent.startswith("REPLY:"):
                                reply = intent.split("REPLY:", 1)[1].strip()
                                send_text_message(sender, reply)
                            else:
                                send_text_message(sender, "Sorry, I didn't understand. Can you rephrase?")
    return "EVENT_RECEIVED", 200

# ---- Simple OpenAI intent parse ----
def ask_openai_intent(user_text):
    system_prompt = (
        "You are an assistant that extracts user intent for a product chat.\n"
        "If the user clearly wants to see a product, respond in the exact format: SHOW:{product_keyword}\n"
        "If the user is asking something else, respond with REPLY:{a short friendly response}\n"
        "Do not add anything else."
    )
    response = openai.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_text}
        ],
        max_tokens=120,
        temperature=0.2
    )
    out = response.choices[0].message.content.strip()
    app.logger.info("OpenAI output: %s", out)
    return out

# ---- WhatsApp send helpers ----
def send_whatsapp(payload):
    url = f"https://graph.facebook.com/v16.0/{PHONE_NUMBER_ID}/messages"
    headers = {"Authorization": f"Bearer {WHATSAPP_TOKEN}", "Content-Type": "application/json"}
    r = requests.post(url, headers=headers, json=payload)
    app.logger.info("WhatsApp send response: %s %s", r.status_code, r.text)
    return r

def send_text_message(to, text):
    payload = {"messaging_product": "whatsapp", "to": to, "type": "text", "text": {"body": text}}
    return send_whatsapp(payload)

def send_product_message(to, product_retailer_id):
    payload = {
        "messaging_product": "whatsapp",
        "to": to,
        "type": "product",
        "product": {"product_retailer_id": product_retailer_id}
    }
    return send_whatsapp(payload)

# ---- Product utilities & API for frontend ----
def find_product_by_name(name):
    products = read_products()
    name_lower = name.lower()
    # simple match: find product whose name contains the query
    for p in products:
        if name_lower in p.get("name", "").lower():
            return p
    return None

@app.route("/api/products", methods=["GET", "POST"])
def api_products():
    if request.method == "GET":
        return jsonify(read_products())
    else:
        data = request.get_json()
        products = read_products()
        new_id = data.get("id") or str(uuid.uuid4())[:12]
        product = {
            "id": new_id,
            "name": data.get("name"),
            "price": data.get("price"),
            "description": data.get("description", ""),
            "image_url": data.get("image_url", "")
        }
        products.append(product)
        write_products(products)
        return jsonify(product), 201

@app.route("/api/products/<product_id>", methods=["DELETE"])
def api_delete_product(product_id):
    products = read_products()
    products = [p for p in products if p.get("id") != product_id]
    write_products(products)
    return "", 204

# Serve frontend
@app.route("/", methods=["GET"])
def index():
    return send_from_directory("static", "index.html")

if __name__ == "__main__":
    # ensure products file exists
    if not os.path.exists(PRODUCTS_FILE):
        write_products([])
    app.run(host="0.0.0.0", port=PORT)
