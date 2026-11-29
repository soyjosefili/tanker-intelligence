import json
from datetime import datetime, timezone, timedelta
import yfinance as yf

def get_ticker_metrics(symbol):
    try:
        ticker = yf.Ticker(symbol)
        hist = ticker.history(period="1mo")
        if hist.empty or len(hist) < 2:
            return None
        
        latest_close = float(hist['Close'].iloc[-1])
        prev_close = float(hist['Close'].iloc[-2])
        day_pct = ((latest_close - prev_close) / prev_close) * 100

        week_idx = -6 if len(hist) >= 6 else 0
        week_close = float(hist['Close'].iloc[week_idx])
        week_pct = ((latest_close - week_close) / week_close) * 100

        month_close = float(hist['Close'].iloc[0])
        month_pct = ((latest_close - month_close) / month_close) * 100

        info = ticker.info or {}
        pe = info.get('trailingPE')
        div_yield = info.get('dividendYield')

        return {
            "price": latest_close,
            "day_pct": day_pct,
            "week_pct": week_pct,
            "month_pct": month_pct,
            "pe": f"{pe:.2f}x" if isinstance(pe, (int, float)) else None,
            "div": f"{div_yield * 100:.2f}%" if isinstance(div_yield, (int, float)) else None
        }
    except Exception as e:
        print(f"Error fetching {symbol}: {e}")
        return None

def fmt_pct(val):
    sign = "+" if val >= 0 else ""
    return f"{sign}{val:.2f}%"

def main():
    with open("data.json", "r", encoding="utf-8") as f:
        data = json.load(f)

    bj_tz = timezone(timedelta(hours=8))
    data["lastUpdated"] = datetime.now(bj_tz).strftime("%Y-%m-%d %H:%M (北京时间)")

    # 1. 更新原油大宗 (Brent & WTI)
    brent = get_ticker_metrics("BZ=F")
    if brent:
        for kpi in data["kpis"]:
            if kpi["id"] == "brent":
                kpi["value"] = f"${brent['price']:.2f}"
                kpi["sub"] = f"{fmt_pct(brent['day_pct'])} (日内)"
                kpi["subColor"] = "text-emerald-400" if brent['day_pct'] >= 0 else "text-rose-400"

    wti = get_ticker_metrics("CL=F")
    if wti:
        for kpi in data["kpis"]:
            if kpi["id"] == "wti":
                kpi["value"] = f"${wti['price']:.2f}"
                kpi["sub"] = f"{fmt_pct(wti['day_pct'])} (日内)"
                kpi["subColor"] = "text-emerald-400" if wti['day_pct'] >= 0 else "text-rose-400"

    # 2. 更新 TOP 5 油运股行情
    stock_symbols = {
        "1138": ("1138.HK", ""),
        "FRO": ("FRO", "$"),
        "DHT": ("DHT", "$"),
        "INSW": ("INSW", "$"),
        "STNG": ("STNG", "$")
    }

    for key, (sym, prefix) in stock_symbols.items():
        metrics = get_ticker_metrics(sym)
        if metrics and key in data["stocks"]:
            s = data["stocks"][key]
            s["price"] = f"{prefix}{metrics['price']:.2f}"
            s["dayChange"] = fmt_pct(metrics['day_pct'])
            s["weekChange"] = fmt_pct(metrics['week_pct'])
            s["monthChange"] = fmt_pct(metrics['month_pct'])
            s["priceChange"] = f"{s['price']} {s['currency']} ({s['dayChange']} 日内)"
            if metrics["pe"]:
                s["pe"] = metrics["pe"]
            if metrics["div"]:
                s["dividend"] = metrics["div"]

    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print("Successfully updated data.json")

if __name__ == "__main__":
    main()
