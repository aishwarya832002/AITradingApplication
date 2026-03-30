import httpx

BASE_URL = "https://api.coingecko.com/api/v3"

SYMBOL_MAP = {
    "BTC": "bitcoin",
    "ETH": "ethereum",
    "SOL": "solana",
    "USDT": "tether",
    "BNB": "binancecoin",
    "XRP": "ripple",
    "ADA": "cardano",
    "DOGE": "dogecoin",
    "AVAX": "avalanche-2",
    "MATIC": "matic-network",
}

def resolve_id(asset: str) -> str:
    return SYMBOL_MAP.get(asset.upper(), asset.lower())

async def get_price(asset: str):
    coin_id = resolve_id(asset)
    async with httpx.AsyncClient() as client:
        res = await client.get(
            f"{BASE_URL}/simple/price",
            params={"ids": coin_id, "vs_currencies": "usd"}
        )
        return res.json().get(coin_id, {}).get("usd")

async def get_historical(asset: str, days=30):
    coin_id = resolve_id(asset)
    async with httpx.AsyncClient() as client:
        res = await client.get(
            f"{BASE_URL}/coins/{coin_id}/market_chart",
            params={"vs_currency": "usd", "days": days}
        )
        prices = res.json()["prices"]
        return [p[1] for p in prices]