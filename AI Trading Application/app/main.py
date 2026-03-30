from fastapi import FastAPI
from app.db.database import init_db
from app.services.market import get_price
from app.services.portfolio import execute_trade, portfolio_summary
from app.services.strategy import strategy_advice

app = FastAPI()

@app.on_event("startup")
async def startup():
    await init_db()

@app.get("/")
def health():
    return {"status": "AI Trading Assistant running"}

@app.get("/price/{asset}")
async def price(asset: str):
    return {"asset": asset, "price": await get_price(asset)}

@app.post("/trade")
async def trade(payload: dict):
    return await execute_trade(
        payload["asset"],
        payload["quantity"],
        payload["side"]
    )

@app.get("/portfolio")
async def portfolio():
    return await portfolio_summary()

@app.get("/strategy/{asset}")
async def strategy(asset: str):
    return await strategy_advice(asset)

@app.get("/.well-known/oauth-protected-resource")
def oauth_resource():
    return {}

@app.get("/.well-known/oauth-authorization-server")
def oauth_auth():
    return {}

@app.post("/register")
def register():
    return {"status": "ok"}

from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse
import json
import asyncio


@app.get("/sse")
async def sse_endpoint(request: Request):
    async def event_stream():
        # Send the endpoint event so Claude knows where to POST
        yield f"event: endpoint\ndata: {json.dumps({'uri': '/messages'})}\n\n"

        # Keep connection alive
        while True:
            if await request.is_disconnected():
                break
            await asyncio.sleep(15)
            yield ": ping\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@app.post("/messages")
async def messages(payload: dict):
    method = payload.get("method")
    request_id = payload.get("id", 1)

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "ai-trading-assistant", "version": "1.0.0"}
            }
        }

    elif method == "tools/list":
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "result": {
                "tools": [
                    {
                        "name": "get_price",
                        "description": "Get crypto price",
                        "input_schema": {
                            "type": "object",
                            "properties": {"asset": {"type": "string"}},
                            "required": ["asset"]
                        }
                    },
                    {
                        "name": "trade",
                        "description": "Execute trade",
                        "input_schema": {
                            "type": "object",
                            "properties": {
                                "asset": {"type": "string"},
                                "quantity": {"type": "number"},
                                "side": {"type": "string"}
                            },
                            "required": ["asset", "quantity", "side"]
                        }
                    }
                ]
            }
        }

    elif method == "tools/call":
        params = payload.get("params", {})
        name = params.get("name")
        args = params.get("arguments", {})

        if name == "get_price":
            result = await price(args["asset"])
        elif name == "trade":
            result = await trade(args)
        else:
            result = {"error": "Unknown tool"}

        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "result": {
                "content": [{"type": "text", "text": str(result)}]
            }
        }

    return {
        "jsonrpc": "2.0",
        "id": request_id,
        "error": {"code": -32601, "message": "Method not found"}
    }

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
import uuid

app = FastAPI()

# In-memory session store
sessions = {}

@app.head("/")
async def head_root():
    return JSONResponse(
        content={},
        headers={"MCP-Protocol-Version": "2025-06-18"}
    )

@app.get("/.well-known/oauth-protected-resource")
def oauth_resource():
    return {}

@app.get("/.well-known/oauth-authorization-server")
def oauth_auth():
    return {}

@app.post("/register")
def register():
    return {"status": "ok"}

@app.get("/")
def health():
    # Return 405 with Allow header so Claude knows POST-only is intentional
    return JSONResponse(
        status_code=405,
        content={"detail": "Method Not Allowed"},
        headers={"Allow": "POST, HEAD"}
    )

@app.post("/")
async def root_handler(request: Request, payload: dict):
    method = payload.get("method")
    request_id = payload.get("id", 1)

    # Create or retrieve session
    session_id = request.headers.get("Mcp-Session-Id")
    if not session_id:
        session_id = str(uuid.uuid4())

    if method == "initialize":
        sessions[session_id] = {"initialized": True}
        return JSONResponse(
            content={
                "jsonrpc": "2.0",
                "id": request_id,
                "result": {
                    "protocolVersion": "2025-06-18",
                    "capabilities": {"tools": {}},
                    "serverInfo": {
                        "name": "ai-trading-assistant",
                        "version": "1.0.0"
                    }
                }
            },
            headers={"Mcp-Session-Id": session_id}
        )

    elif method == "notifications/initialized":
        return JSONResponse(
            content={"jsonrpc": "2.0", "id": request_id, "result": {}},
            headers={"Mcp-Session-Id": session_id}
        )

    elif method == "tools/list":
        return JSONResponse(
            content={
                "jsonrpc": "2.0",
                "id": request_id,
                "result": {
                    "tools": [
                        {
                            "name": "get_price",
                            "description": "Get the current price of a crypto asset",
                            "inputSchema": {
                                "type": "object",
                                "properties": {
                                    "asset": {"type": "string", "description": "e.g. BTC, ETH"}
                                },
                                "required": ["asset"]
                            }
                        },
                        {
                            "name": "trade",
                            "description": "Execute a buy or sell trade",
                            "inputSchema": {
                                "type": "object",
                                "properties": {
                                    "asset": {"type": "string"},
                                    "quantity": {"type": "number"},
                                    "side": {"type": "string", "enum": ["buy", "sell"]}
                                },
                                "required": ["asset", "quantity", "side"]
                            }
                        }
                    ]
                }
            },
            headers={"Mcp-Session-Id": session_id}
        )

    elif method == "tools/call":
        params = payload.get("params", {})
        name = params.get("name")
        args = params.get("arguments", {})

        if name == "get_price":
            result = await get_price(args["asset"])
        elif name == "trade":
            result = await execute_trade(args["asset"], args["quantity"], args["side"])
        else:
            result = {"error": "Unknown tool"}

        return JSONResponse(
            content={
                "jsonrpc": "2.0",
                "id": request_id,
                "result": {
                    "content": [{"type": "text", "text": str(result)}]
                }
            },
            headers={"Mcp-Session-Id": session_id}
        )

    return JSONResponse(
        content={
            "jsonrpc": "2.0",
            "id": request_id,
            "error": {"code": -32601, "message": "Method not found"}
        },
        headers={"Mcp-Session-Id": session_id}
    )
