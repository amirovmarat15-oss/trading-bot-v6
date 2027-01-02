import requests
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from trader import TinkoffSandboxTrader

# --- Конфигурация ---
TOKEN = "9262673410:AAHk_QBT4qcIhcLJ8LmHuRD_C4rTBZEN5L8"
CHAT_ID = "-1005793007727"

TICKERS = ['SBER', 'PLZL', 'VTBR', 'YDEX', 'ROSN', 
           'IMOEXF', 'GLDRUBF', 'GAZPF', 'SBERF', 'S1H7']
FUTURES = ['IMOEXF', 'GLDRUBF', 'GAZPF', 'SBERF', 'S1H7']

# Маппинг тикеров на UID инструментов Т-Инвестиций
# ВАЖНО: Это тестовые значения. Реальные UID нужно получить через API /Instruments/InstrumentInfo
INSTRUMENT_UID_MAP = {
    'SBER': 'e8f8a9f8-1234-5678-9abc-def012345678',  # ЗАМЕНИТЬ НА РЕАЛЬНЫЙ UID
    'PLZL': '...', 
    'VTBR': '...',
    'YDEX': '...',
    'ROSN': '...',
    'IMOEXF': '...',
    'GLDRUBF': '...',
    'GAZPF': '...',
    'SBERF': '...',
    'S1H7': '...'
}

def get_moex_h4_data(ticker):
    start_date = (datetime.now() - timedelta(days=240)).strftime('%Y-%m-%d')
    end_date = datetime.now().strftime('%Y-%m-%d')
    
    url = f"https://iss.moex.com/iss/engines/futures/markets/forts/securities/{ticker}/candles.json"
    try:
        r = requests.get(url, params={'from': start_date, 'till': end_date, 'interval': 60}, timeout=15)
        data = r.json()
        if r.status_code == 200 and 'candles' in data and len(data['candles']['data']) > 0:
            df = pd.DataFrame(data['candles']['data'], columns=data['candles']['columns'])
            df['begin'] = pd.to_datetime(df['begin'])
            df = df.set_index('begin').rename(columns={'open':'Open', 'close':'Close', 'high':'High', 'low':'Low'})
            return df.resample('4H').agg({'Open':'first', 'High':'max', 'Low':'min', 'Close':'last'}).dropna()
    except:
        pass
    
    url = f"https://iss.moex.com/iss/engines/stock/markets/shares/securities/{ticker}/candles.json"
    try:
        r = requests.get(url, params={'from': start_date, 'till': end_date, 'interval': 60}, timeout=15)
        data = r.json()
        df = pd.DataFrame(data['candles']['data'], columns=data['candles']['columns'])
        df['begin'] = pd.to_datetime(df['begin'])
        df = df.set_index('begin').rename(columns={'open':'Open', 'close':'Close', 'high':'High', 'low':'Low'})
        return df.resample('4H').agg({'Open':'first', 'High':'max', 'Low':'min', 'Close':'last'}).dropna()
    except:
        return None

def calculate_indicators(df):
    df['SMA18'] = df['Close'].rolling(window=18).mean()
    df['EMA50'] = df['Close'].ewm(span=50, adjust=False).mean()
    median = (df['High'] + df['Low']) / 2
    df['AO'] = median.rolling(window=5).mean() - median.rolling(window=34).mean()
    df['AO_color'] = np.where(df['AO'] > df['AO'].shift(1), 'green', 'red')
    return df

def check_signal(df):
    if len(df) < 50:
        return None
    i = len(df) - 2
    curr = df['AO_color'].iloc[i]
    prev1 = df['AO_color'].iloc[i-1]
    prev2 = df['AO_color'].iloc[i-2]
    ao_val = df['AO'].iloc[i]
    
    direction = None
    if curr == 'red' and prev1 == 'green' and prev2 == 'green' and ao_val > 0:
        direction = 'LONG'
    elif curr == 'green' and prev1 == 'red' and prev2 == 'red' and ao_val < 0:
        direction = 'SHORT'
    
    if not direction:
        return None
        
    max_val, max_ao = -np.inf, -np.inf
    for j in range(i-1, max(0, i-50), -1):
        if df['Close'].iloc[j] > df['Open'].iloc[j]:
            val = df['Close'].iloc[j] if direction == 'LONG' else df['Open'].iloc[j]
            if val > max_val:
                max_val = val
            if df['AO'].iloc[j] > max_ao:
                max_ao = df['AO'].iloc[j]
        else:
            break
            
    if max_val == -np.inf or max_ao == -np.inf:
        return None
    tvx = max_val - max_ao
    
    stop = None
    for j in range(i-1, max(0, i-40), -1):
        if direction == 'LONG':
            if df['Low'].iloc[j] < df['EMA50'].iloc[j] and df['Low'].iloc[j] < tvx:
                stop = df['Low'].iloc[j]
                break
        else:
            if df['High'].iloc[j] > df['EMA50'].iloc[j] and df['High'].iloc[j] > tvx:
                stop = df['High'].iloc[j]
                break
                
    if not stop:
        return None 
    return {'direction': direction, 'tvx': tvx, 'stop': stop, 'risk': abs(tvx - stop), 'price': df['Close'].iloc[i+1]}

def send_to_telegram(msg):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    requests.post(url, json={"chat_id": CHAT_ID, "text": msg, "parse_mode": "HTML"}, timeout=10)

# Инициализация трейдера
try:
    trader = TinkoffSandboxTrader()
    account_id = trader.ensure_account()
    print(f"Sandbox account ready: {account_id}")
except Exception as e:
    print(f"Failed to init trader: {e}")
    trader = None

for ticker in TICKERS:
    df = get_moex_h4_data(ticker)
    if df is None or len(df) < 50:
        continue
    df = calculate_indicators(df)
    signal = check_signal(df)
    
    if signal:
        dir_emoji = "🟢 ЛОНГ" if signal['direction'] == 'LONG' else "🔴 ШОРТ"
        risk_note = "пунктов" if ticker in FUTURES else "руб."
        
        # Формируем базовое сообщение
        msg = (f"🚨 <b>СИГНАЛ v6.0</b> 🚨\n\n"
               f"📊 {ticker} (H4) | {dir_emoji}\n\n"
               f"🎯 Твх: {signal['tvx']:.2f}\n"
               f"🛑 Стоп: {signal['stop']:.2f}\n"
               f"📏 Риск: {signal['risk']:.2f} {risk_note}\n\n"
               f"💡 Цена: {signal['price']:.2f}\n"
               f"⏰ {datetime.now().strftime('%d.%m.%Y %H:%M')} МСК")
        
        trade_result = ""
        if trader and ticker in INSTRUMENT_UID_MAP:
            uid = INSTRUMENT_UID_MAP[ticker]
            if uid != "...":  # Проверяем, что UID заполнен
                side = "BUY" if signal['direction'] == 'LONG' else "SELL"
                qty = 1  # Тестируем с 1 лотом/штук
                
                result = trader.place_order(uid, side, qty)
                
                if result['success']:
                    trade_result = f"\n✅ <b>СДЕЛКА ОТКРЫТА</b>\nОрдер ID: <code>{result['order_id']}</code>"
                else:
                    trade_result = f"\n❌ <b>ОШИБКА СДЕЛКИ</b>\n{result['error']}"
            else:
                trade_result = "\n⚠️ UID инструмента не настроен (заглушка)"
        elif trader:
            trade_result = f"\n⚠️ Инструмент {ticker} отсутствует в маппинге UID"
            
        send_to_telegram(msg + trade_result)
        print(f"Signal processed for {ticker}: {trade_result.strip()}")
