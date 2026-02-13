import asyncio
import httpx
import os
from dotenv import load_dotenv

# Load env vars
load_dotenv()

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
WEBHOOK_SECRET = os.getenv("TELEGRAM_WEBHOOK_SECRET")

async def set_webhook():
    if not BOT_TOKEN:
        print("Error: TELEGRAM_BOT_TOKEN not found in .env")
        return

    # Ask user for their public URL (e.g., ngrok)
    public_url = input("Enter your public HTTPS URL (e.g., https://1234.ngrok.io): ").strip()
    if not public_url.startswith("https://"):
        print("Error: URL must start with https://")
        return
        
    webhook_url = f"{public_url}/telegram/webhook"
    
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/setWebhook"
    params = {
        "url": webhook_url,
        "secret_token": WEBHOOK_SECRET,
        "allowed_updates": ["message", "callback_query"]
    }
    
    async with httpx.AsyncClient() as client:
        response = await client.post(url, json=params)
        print(f"Response: {response.json()}")

if __name__ == "__main__":
    asyncio.run(set_webhook())
