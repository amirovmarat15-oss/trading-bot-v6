import os, json, requests

TELEGRAM_TOKEN = "9262673410:AAHk_QBT4qcIhcLJ8LmHuRD_C4rTBZEN5L8"
CHAT_ID = "-1005793007727"
TOKEN = os.environ.get("TINKOFF_TOKEN")

def send(msg):
    requests.post(f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage",
                  json={"chat_id": CHAT_ID, "text": msg, "parse_mode": "HTML"}, timeout=15)

def rest_post(base, method, body):
    url = f"{base}/tinkoff/invest/openapi/{method}"
    r = requests.post(url, json=body, headers={
        "Authorization": f"Bearer {TOKEN}",
        "Content-Type": "application/json",
        "Accept": "application/json"}, timeout=20)
    return r.status_code, r.text

BASES = [
    "https://sandbox-invest-public-api.tbank.ru/rest",
    "https://sandbox-invest-public-api.tinkoff.ru/rest",
    "https://invest-public-api.tinkoff.ru/rest",
]

def money(m):
    if not m: return 0.0
    return float(m.get("units", 0)) + float(m.get("nano", 0)) / 1e9

try:
    if not TOKEN:
        raise Exception("TINKOFF_TOKEN пуст — секрет не подхватился")
    errors = []
    for base in BASES:
        st, txt = rest_post(base, "GetAccounts", {})
        host = base.split("//")[1].split("/")[0]
        if st != 200:
            errors.append(f"{host} → {st}")
            continue
        accounts = json.loads(txt).get("payload", {}).get("accounts", [])
        if not accounts:
            errors.append(f"{host} → 200, но счетов нет")
            continue
        acc = accounts[0]["id"]
        st2, txt2 = rest_post(base, "GetSandboxPortfolio", {"accountId": acc, "currency": "rub"})
        if st2 != 200:
            errors.append(f"{host} GetSandboxPortfolio → {st2}")
            continue
        p = json.loads(txt2).get("payload", {})
        cash = money(p.get("cash"))
        pos = p.get("positions", [])
        send(f"✅ <b>T-Инвестиции подключены!</b>\n\n"
             f"💰 Свободные средства: <b>{cash:.2f} ₽</b>\n"
             f"📊 Позиций: {len(pos)}\n"
             f"🆔 Счёт: <code>{acc}</code>\n"
             f"🌐 Хост: {host}")
        break
    else:
        send("❌ Ни один хост не подошёл:\n" + "\n".join(errors))
except Exception as e:
    send(f"❌ <b>Исключение:</b>\n{e}")
