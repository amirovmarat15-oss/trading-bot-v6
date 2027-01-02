import os
import requests

TELEGRAM_TOKEN = "9262673410:AAHk_QBT4qcIhcLJ8LmHuRD_C4rTBZEN5L8"
CHAT_ID = "-1005793007727"

def send(msg):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    requests.post(url, json={"chat_id": CHAT_ID, "text": msg, "parse_mode": "HTML"}, timeout=10)

try:
    from tinkoff.invest.sandbox.client import SandboxClient
    from tinkoff.invest.utils import quotation_to_decimal

    TOKEN = os.environ.get("TINKOFF_TOKEN")
    if not TOKEN:
        raise Exception("Токен TINKOFF_TOKEN не найден в secrets")

    with SandboxClient(TOKEN) as client:
        accounts = client.users.get_accounts()
        if not accounts.accounts:
            raise Exception("В песочнице нет ни одного счёта")

        account_id = accounts.accounts[0].id
        positions = client.operations.get_positions(account_id=account_id)

        money_rub = 0
        for m in positions.money:
            if m.currency == "rub":
                money_rub = float(quotation_to_decimal(m))

        positions_count = len(positions.positions)

        msg = (
            f"✅ <b>T-Инвестиции подключены!</b>\n\n"
            f"💰 Баланс песочницы: <b>{money_rub:.2f} ₽</b>\n"
            f"📊 Открытых позиций: {positions_count}\n"
            f"🆔 Счёт: <code>{account_id}</code>\n\n"
            f"⚙️ SDK: tinkoff-investments (официальный)"
        )
        send(msg)
        print("OK")

except Exception as e:
    send(f"❌ <b>Ошибка подключения T-Инвестиции:</b>\n\n<code>{str(e)}</code>")
    print(f"ERROR: {e}")
