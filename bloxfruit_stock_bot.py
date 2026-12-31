"""Bot gửi stock Blox Fruits lên Discord qua webhook. Chỉ cần Python 3.8+, không cài thêm gì."""
import json
import os
import time
import urllib.request
from pathlib import Path

WEBHOOK_URL = os.environ["WEBHOOK_URL"]  # lấy từ GitHub Secrets
API_URL = os.getenv("API_URL", "https://blox-fruits-stock.vercel.app/api/stock")  # API cộng đồng, không chính thức
STATE_FILE = Path(__file__).with_name("last_stock.json")
HEADERS = {"User-Agent": "BloxStockBot/1.0", "Content-Type": "application/json"}


def request(url, payload=None):
    data = json.dumps(payload).encode() if payload else None
    req = urllib.request.Request(url, data=data, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=20) as res:
        body = res.read()
    return json.loads(body) if body else None


def make_field(title, shop):
    lines = []
    for item in shop["items"]:
        price = f" - {item['price']:,} Beli" if item.get("price") else ""
        lines.append(f"{item.get('unicode') or '•'} **{item['name']}**{price}")
    if shop.get("nextChangeAt"):
        lines.append(f"Đổi stock <t:{int(shop['nextChangeAt'] // 1000)}:R>")
    return {"name": title, "value": "\n".join(lines)[:1024]}


def load_state():
    try:
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def check():
    stock = request(API_URL)
    if not any((stock.get(k) or {}).get("items") for k in ("normal", "mirage")):
        raise RuntimeError(f"API không trả về stock: {stock.get('error')}")
    state = load_state()
    for key, title in (("normal", "🏪 Normal Stock"), ("mirage", "🏝️ Mirage Stock")):
        shop = stock.get(key) or {}
        names = sorted(i["name"] for i in shop.get("items", []))
        # Bỏ qua khi API lỗi/rỗng hoặc stock chưa đổi
        if not names or state.get(key) == names:
            continue
        request(WEBHOOK_URL, {"embeds": [make_field_embed(title, shop)]})
        state[key] = names
        STATE_FILE.write_text(json.dumps(state), encoding="utf-8")
        print(time.strftime("%H:%M:%S"), "Đã gửi", title)


def make_field_embed(title, shop):
    return {"color": 0x8E44AD, "fields": [make_field(title, shop)]}


if __name__ == "__main__":
    check()
