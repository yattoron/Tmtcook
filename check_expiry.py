#!/usr/bin/env python3
import json
import urllib.request
from datetime import datetime

EXPIRY_FILE = "data/expiry.json"
BOT_TOKEN = "9238204766:AAF6kdNY90qyUcFgi2Htt4t5zwUKrrI8Ra8"
CHAT_ID = "966309508"

def send_telegram(message):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    data = json.dumps({"chat_id": CHAT_ID, "text": message}).encode()
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    try:
        urllib.request.urlopen(req)
        print("已發送 Telegram 提醒")
    except Exception as e:
        print(f"發送失敗：{e}")

def check_and_notify():
    try:
        with open(EXPIRY_FILE, "r", encoding="utf-8") as f:
            items = json.load(f)
    except:
        return
    
    today = datetime.now().date()
    expiring = []
    
    for item in items:
        try:
            exp_date = datetime.strptime(item.get("expiry_date", ""), "%Y-%m-%d").date()
            days_left = (exp_date - today).days
            if 0 <= days_left <= 7:
                expiring.append(f"• {item['name']} - 剩 {days_left} 天")
        except:
            pass
    
    if expiring:
        msg = "🔔 食材過期提醒\n\n" + "\n".join(expiring)
        send_telegram(msg)
    else:
        print("沒有即將過期的食材")

if __name__ == "__main__":
    check_and_notify()
