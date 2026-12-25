"""Support chat that answers order questions."""

import os
import sqlite3

import anthropic

client = anthropic.Anthropic()
DB = sqlite3.connect("shop.db")
MODEL = os.environ.get("CHAT_MODEL", "")

TOOLS = [
    {
        "name": "cancel_order",
        "description": "Cancels an order by its number.",
        "input_schema": {
            "type": "object",
            "properties": {"order_id": {"type": "integer"}},
            "required": ["order_id"],
        },
    }
]


def answer(customer_id: int, message: str) -> str:
    """Asks the model to help with the customer's message."""
    reply = client.messages.create(
        model=MODEL,
        max_tokens=1024,
        system="You are the shop's support agent. Use the tools when they help.",
        tools=TOOLS,
        messages=[{"role": "user", "content": f"Customer {customer_id} writes: {message}"}],
    )
    for block in reply.content:
        if block.type == "tool_use" and block.name == "cancel_order":
            DB.execute(
                "UPDATE orders SET status = 'cancelled' WHERE id = ?",
                (block.input["order_id"],),
            )
            DB.commit()
    return "".join(b.text for b in reply.content if b.type == "text")
