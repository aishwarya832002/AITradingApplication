import aiosqlite
from app.db.database import DB_PATH
from app.services.market import get_price

async def execute_trade(asset, qty, side):
    price = await get_price(asset)

    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "SELECT quantity, avg_price FROM portfolio WHERE asset=?",
            (asset,)
        )
        row = await cur.fetchone()

        if side == "buy":
            if row:
                old_qty, old_price = row
                new_qty = old_qty + qty
                new_avg = ((old_qty * old_price) + (qty * price)) / new_qty
                await db.execute(
                    "UPDATE portfolio SET quantity=?, avg_price=? WHERE asset=?",
                    (new_qty, new_avg, asset)
                )
            else:
                await db.execute(
                    "INSERT INTO portfolio VALUES (?, ?, ?)",
                    (asset, qty, price)
                )

        elif side == "sell" and row:
            new_qty = max(0, row[0] - qty)
            await db.execute(
                "UPDATE portfolio SET quantity=? WHERE asset=?",
                (new_qty, asset)
            )

        await db.commit()

    return {"status": "success", "price": price}

async def portfolio_summary():
    result = {}

    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT asset, quantity, avg_price FROM portfolio") as cur:
            async for asset, qty, avg in cur:
                price = await get_price(asset)
                pnl = (price - avg) * qty
                result[asset] = {
                    "qty": qty,
                    "price": price,
                    "pnl": pnl
                }

    return result