import os, json, warnings, requests
warnings.filterwarnings("ignore")
import urllib3
urllib3.disable_warnings()

TELEGRAM_TOKEN = "9262673410:AAHk_QBT4qcIhcLJ8LmHuRD_C4rTBZEN5L8"
CHAT_ID = "-1005793007727"
TOKEN = os.environ.get("TINKOFF_TOKEN")

def send(msg):
    requests.post(f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage",
                  json={"chat_id": CHAT_ID, "text": msg, "parse_mode": "HTML"}, timeout=15)

def rest_post(base, method, body):
    url = f"{base}/tinkoff/invest/openapi/{method}"
    h = {"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json", "Accept": "application/json"}
    try:
        r = requests.post(url, json=body, headers=h, timeout=20, verify=True)
    except requests.exceptions.SSLError:
        r = requests.post(url, json=body, headers=h, timeout=20, verify=False)
    return r.status_code, r.text

def money(m):
    if not m: return 0.0
    return float(m.get("units",0)) + float(m.get("nano",0))/1e9

try:
    if not TOKEN:
        raise Exception("TINKOFF_TOKEN пуст")
    errors = []
    for base in [
        "https://sandbox-invest-public-api.tbank.ru/rest",
        "https://sandbox-invest-public-api.tinkoff.ru/rest",
        "https://invest-public-api.tinkoff.ru",
    ]:
        host = base.split("//")[1].split("/")[0]
        try:
            st, txt = rest_post(base, "GetAccounts", {})
            if st != 200:
                errors.append(f"{host} GetAccounts → {st}"); continue
            accounts = json.loads(txt).get("payload", {}).get("accounts", [])
            if not accounts:
                errors.append(f"{host} → 200, счетов нет"); continue
            acc = accounts[0]["id"]
            st2, txt2 = rest_post(base, "GetSandboxPortfolio", {"accountId": acc, "currency": "rub"})
            if st2 != 200:
                errors.append(f"{host} GetSandboxPortfolio → {st2}"); continue
            p = json.loads(txt2).get("payload", {})
            send(f"✅ T-Инвестиции подключены!\n\n"
                 f"💰 Свободные средства: {money(p.get('cash')):.2f} ₽\n"
                 f"📊 Позиций: {len(p.get('positions', []))}\n"
                 f"🆔 Счёт: {acc}\n🌐 {host}")
            break
        except Exception as e:
            errors.append(f"{host} → {type(e).__name__}: {str(e)[:120]}")
    else:
        send("❌ Ни один хост не сработал:\n" + "\n".join(errors))
except Exception as e:
    send(f"❌ Исключение: {e}")
