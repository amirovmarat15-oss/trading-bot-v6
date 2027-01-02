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
    url = f"{base}{method}"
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
    
    base = "https://sandbox-invest-public-api.tbank.ru/rest"
    host = "tbank.ru (песочница)"
    
    # 1. Проверяем наличие счетов
    st, txt = rest_post(base, "/tinkoff.public.invest.api.contract.v1.UsersService/GetAccounts", {})
    accounts = json.loads(txt).get("accounts", [])
    
    acc_id = None
    
    # 2. Если счетов нет - создаем новый
    if not accounts:
        st_create, txt_create = rest_post(base, "/tinkoff.public.invest.api.contract.v1.SandboxService/OpenSandboxAccount", {})
        if st_create == 200:
            acc_id = json.loads(txt_create).get("account", {}).get("id")
        else:
            raise Exception(f"Не удалось создать счет: {st_create}")
    else:
        acc_id = accounts[0]["id"]
        
    if not acc_id:
         raise Exception("ID аккаунта получен пустым")

    # 3. Пополняем счет на 1 млн (если там пусто)
    st_bal, _ = rest_post(base, "/tinkoff.public.invest.api.contract.v1.SandboxService/GetSandboxPortfolio", {"accountId": acc_id})
    bal_data = json.loads(st_bal) if isinstance(st_bal, str) else {}
    
    current_cash = money(bal_data.get("money"))
    if current_cash < 1000:
        rest_post(base, "/tinkoff.public.invest.api.contract.v1.SandboxService/SandboxPayIn", 
                  {"accountId": acc_id, "amount": {"currency": "RUB", "units": 1000000}})
        
    # 4. Финальная проверка портфеля
    st_final, txt_final = rest_post(base, "/tinkoff.public.invest.api.contract.v1.SandboxService/GetSandboxPortfolio", {"accountId": acc_id})
    p = json.loads(txt_final)
    
    final_cash = money(p.get("money"))
    positions_count = len(p.get("positions", []))
    
    send(f"✅ T-Инвестиции подключены!\n\n"
         f"💰 Баланс песочницы: <b>{final_cash:.2f} ₽</b>\n"
         f"📊 Открытых позиций: {positions_count}\n"
         f"🆔 ID Счета: <code>{acc_id}</code>\n"
         f"🌐 Хост: {host}")
         
except Exception as e:
    send(f"❌ Ошибка: {str(e)[:300]}")
