import httpx
import os
from dotenv import load_dotenv
import json

load_dotenv()

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

def check_webhook_info():
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/getWebhookInfo"
    response = httpx.get(url)
    info = response.json()
    
    print("=" * 60)
    print("WEBHOOK CONFIGURATION:")
    print("=" * 60)
    print(json.dumps(info, indent=2))
    print("=" * 60)
    
    if info.get("result", {}).get("url"):
        print("✅ Webhook is set")
        print(f"   URL: {info['result']['url']}")
        
        allowed = info['result'].get('allowed_updates', [])
        print(f"   Allowed updates: {allowed}")
        
        if 'message' not in allowed:
            print("❌ WARNING: 'message' not in allowed_updates!")
        else:
            print("✅ 'message' updates are allowed")
            
        if 'callback_query' not in allowed:
            print("⚠️  'callback_query' not in allowed_updates")
        else:
            print("✅ 'callback_query' updates are allowed")
            
    else:
        print("❌ No webhook is set!")

if __name__ == "__main__":
    check_webhook_info()
