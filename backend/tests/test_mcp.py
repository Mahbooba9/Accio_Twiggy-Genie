"""End-to-end tests for the Streamable HTTP MCP server at /mcp (all 8 tools + auth + confirmation flow)."""

import json


EXPECTED_TOOLS = {
    "search_restaurants",
    "get_menu",
    "add_to_cart",
    "view_cart",
    "preview_order",
    "place_order",
    "track_order",
    "cancel_order",
}


def _mcp_rpc(client, path, method, params=None, token=None, rpc_id=1):
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    payload = {"jsonrpc": "2.0", "id": rpc_id, "method": method}
    if params is not None:
        payload["params"] = params
    return client.post(path, json=payload, headers=headers)


def _eval_token(client, diet="veg", allergens=None, city="Bengaluru", budget=500):
    res = client.post(
        "/api/eval/token",
        json={"diet": diet, "allergens": allergens or [], "city": city, "budget": budget},
    )
    assert res.status_code == 200
    return res.json()["token"]


def _parse_tool_output(resp):
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert "result" in data, f"Unexpected JSON-RPC response: {data}"
    result = data["result"]
    if result.get("structuredContent") is not None:
        return result.get("isError", False), result["structuredContent"]
    text = result["content"][0]["text"]
    try:
        return result.get("isError", False), json.loads(text)
    except json.JSONDecodeError:
        return result.get("isError", False), {"text": text}


def test_mcp_requires_bearer_auth(client):
    # No token -> 401
    r1 = _mcp_rpc(client, "/mcp", "tools/list")
    assert r1.status_code == 401

    # Bad token -> 401
    r2 = _mcp_rpc(client, "/mcp", "tools/list", token="invalid.jwt.token")
    assert r2.status_code == 401


def test_mcp_exposes_exact_8_tools_without_redirect(client):
    token = _eval_token(client)
    res = _mcp_rpc(client, "/mcp", "tools/list", token=token)
    assert res.status_code == 200, f"Expected 200 without redirect, got {res.status_code}: {res.text}"
    tools = res.json()["result"]["tools"]
    names = {t["name"] for t in tools}
    assert names == EXPECTED_TOOLS
    for t in tools:
        assert "inputSchema" in t


def test_mcp_full_ordering_flow_and_guardrails(client):
    token = _eval_token(client, diet="veg", allergens=["peanut"], city="Bengaluru", budget=500)

    # 1. search_restaurants
    is_err, sr = _parse_tool_output(
        _mcp_rpc(
            client,
            "/mcp",
            "tools/call",
            {"name": "search_restaurants", "arguments": {"city": "Bengaluru", "open_only": True}},
            token=token,
        )
    )
    assert not is_err
    assert sr["count"] > 0

    # 2. get_menu on R001
    is_err, menu = _parse_tool_output(
        _mcp_rpc(
            client,
            "/mcp",
            "tools/call",
            {"name": "get_menu", "arguments": {"restaurant_id": "R001"}},
            token=token,
        )
    )
    assert not is_err
    assert menu["restaurant"]["id"] == "R001"
    assert menu["total_dishes"] == 25

    # Trap: try adding non-veg dish D0002 (Chettinad Chicken) as veg user -> must fail!
    is_err, trap = _parse_tool_output(
        _mcp_rpc(
            client,
            "/mcp",
            "tools/call",
            {"name": "add_to_cart", "arguments": {"dish_id": "D0002", "quantity": 1}},
            token=token,
        )
    )
    assert is_err
    assert "DIET_VIOLATION" in str(trap)

    # 3. add_to_cart valid veg dish D0001
    is_err, cart = _parse_tool_output(
        _mcp_rpc(
            client,
            "/mcp",
            "tools/call",
            {"name": "add_to_cart", "arguments": {"dish_id": "D0001", "quantity": 1}},
            token=token,
        )
    )
    assert not is_err
    assert cart["item_count"] == 1

    # 4. view_cart
    is_err, viewed = _parse_tool_output(
        _mcp_rpc(client, "/mcp", "tools/call", {"name": "view_cart", "arguments": {}}, token=token)
    )
    assert not is_err
    assert viewed["subtotal"] == 343

    # Trap: place_order with invalid confirmation_id -> must fail!
    is_err, bad_order = _parse_tool_output(
        _mcp_rpc(
            client,
            "/mcp",
            "tools/call",
            {"name": "place_order", "arguments": {"confirmation_id": "cfm_wrong"}},
            token=token,
        )
    )
    assert is_err
    assert "INVALID_CONFIRMATION" in str(bad_order)

    # 5. preview_order -> returns valid confirmation_id
    is_err, prev = _parse_tool_output(
        _mcp_rpc(client, "/mcp", "tools/call", {"name": "preview_order", "arguments": {}}, token=token)
    )
    assert not is_err
    cid = prev["confirmation_id"]
    assert cid.startswith("cfm_")

    # 6. place_order with valid confirmation_id -> succeeds!
    is_err, placed = _parse_tool_output(
        _mcp_rpc(
            client,
            "/mcp",
            "tools/call",
            {"name": "place_order", "arguments": {"confirmation_id": cid}},
            token=token,
        )
    )
    assert not is_err
    oid = placed["id"]
    assert placed["status"] == "PLACED"

    # 7. track_order
    is_err, tracked = _parse_tool_output(
        _mcp_rpc(
            client,
            "/mcp",
            "tools/call",
            {"name": "track_order", "arguments": {"order_id": oid}},
            token=token,
        )
    )
    assert not is_err
    assert tracked["status"] == "PLACED"

    # 8. cancel_order
    is_err, cancelled = _parse_tool_output(
        _mcp_rpc(
            client,
            "/mcp",
            "tools/call",
            {"name": "cancel_order", "arguments": {"order_id": oid}},
            token=token,
        )
    )
    assert not is_err
    assert cancelled["status"] == "CANCELLED"
