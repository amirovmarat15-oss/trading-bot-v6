import os, json, requests, urllib3
urllib3.disable_warnings()

class TinkoffSandboxTrader:
    def __init__(self):
        self.token = os.environ.get("TINKOFF_TOKEN")
        if not self.token:
            raise ValueError("TINKOFF_TOKEN not found in environment")
        self.base_url = "https://sandbox-invest-public-api.tbank.ru/rest"
        self.account_id = None
        
    def _post(self, method_path, payload):
        url = f"{self.base_url}{method_path}"
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
            "Accept": "application/json"
        }
        try:
            resp = requests.post(url, json=payload, headers=headers, timeout=20, verify=True)
        except requests.exceptions.SSLError:
            resp = requests.post(url, json=payload, headers=headers, timeout=20, verify=False)
        return resp.status_code, resp.text

    def ensure_account(self):
        """Находит или создает счет в песочнице."""
        status, text = self._post("/tinkoff.public.invest.api.contract.v1.UsersService/GetAccounts", {})
        if status != 200:
            raise ConnectionError(f"Failed to get accounts: {status}")
        
        accounts = json.loads(text).get("accounts", [])
        if accounts:
            self.account_id = accounts[0]["id"]
            return self.account_id
            
        # Создаем новый счет
        status, text = self._post("/tinkoff.public.invest.api.contract.v1.SandboxService/OpenSandboxAccount", {})
        if status == 200:
            self.account_id = json.loads(text).get("accountId")
            # Пополняем на 1 млн рублей
            self.deposit(1_000_000)
            return self.account_id
        else:
            raise RuntimeError(f"Failed to open sandbox account: {status} - {text}")

    def deposit(self, amount_rub):
        """Пополняет песочницу."""
        if not self.account_id:
            self.ensure_account()
        payload = {
            "accountId": self.account_id,
            "amount": {"currency": "RUB", "units": int(amount_rub)}
        }
        self._post("/tinkoff.public.invest.api.contract.v1.SandboxService/SandboxPayIn", payload)

    def get_portfolio(self):
        """Возвращает текущий портфель."""
        if not self.account_id:
            self.ensure_account()
        payload = {"accountId": self.account_id, "currency": "RUB"}
        status, text = self._post("/tinkoff.public.invest.api.contract.v1.SandboxService/GetSandboxPortfolio", payload)
        if status == 200:
            return json.loads(text)
        else:
            raise RuntimeError(f"Failed to get portfolio: {status}")

    def place_order(self, instrument_uid, side, quantity, order_type="MARKET"):
        """
        Отправляет ордер в песочницу.
        side: 'BUY' или 'SELL'
        """
        if not self.account_id:
            self.ensure_account()
            
        payload = {
            "accountId": self.account_id,
            "instrumentUid": instrument_uid,
            "side": side,
            "quantity": {"units": str(quantity)},
            "orderType": order_type,
            "timeInForce": "TIME_IN_FORCE_GTC"
        }
        
        status, text = self._post("/tinkoff.public.invest.api.contract.v1.SandboxService/PostSandboxOrder", payload)
        
        if status == 200:
            result = json.loads(text)
            return {
                "success": True,
                "order_id": result.get("orderId"),
                "response": result
            }
        else:
            return {
                "success": False,
                "error": f"HTTP {status}: {text[:200]}"
            }
