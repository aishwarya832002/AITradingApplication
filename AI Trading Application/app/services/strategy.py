from app.services.market import get_historical
from app.services.indicators import rsi

async def strategy_advice(asset):
    prices = await get_historical(asset)
    current_rsi = rsi(prices)

    if current_rsi < 30:
        return {"advice": "BUY", "reason": "Oversold"}
    elif current_rsi > 70:
        return {"advice": "SELL", "reason": "Overbought"}
    else:
        return {"advice": "HOLD", "reason": "Neutral"}