import os
import requests
from tinkoff.invest import SandboxClient

TOKEN = os.environ.get("TINKOFF_TOKEN")
TELEGRAM_TOKEN = "9262673410:AAHk_QBT4qcIhcLJ8LmHuRD_C4rTBZEN5L8"
CHAT_ID = "-1005793007727"

def send_to_telegram(msg):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    requests.post(url, json={"chat_id": CHAT_ID, "text": msg, "parse_mode": "HTML"}, timeout=10)

try:
    with SandboxClient(TOKEN) as client:
        accounts = client.users.get_accounts()
        account_id = accounts.accounts[0].id
        portfolio = client.operations.get_portfolio(account_id=account_id)
        
        total_value = sum(pos.current_price.units + pos.current_price.nano / 1e9 for pos in portfolio.positions)
        
        msg = f"✅ <b>Т-Инвестиции подключены!</b>\n\n💰 Баланс песочницы: {total_value:.2f} руб.\n📊 Позиций: {len(portfolio.positions)}\n⏰ Тест прошёл успешно"
        send_to_telegram(msg)
        print("Test passed")
except Exception as e:
    msg = f"❌ <b>Ошибка подключения:</b>\n{str(e)}"
    send_to_telegram(msg)
    print(f"Error: {e}")
