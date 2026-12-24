"""Build the policy's goal dict from the visible instruction text.

The UI lets a shopper type a goal sentence. Everything the policy uses must come from that
sentence via ``parse_goal`` — not from the simulator's pre-parsed goal record. Until parser
part 2 lands, ``product_type`` and ``attributes`` are read with ``getattr`` so the adapter picks
them up as soon as ``Checklist`` grows those fields.
"""

from __future__ import annotations

from shopnavigator.constraints.parser import parse_goal


def goal_from_text(text: str) -> dict:
    """Return the policy's goal dict for an instruction sentence (parser only)."""
    checklist = parse_goal(text)
    budget = checklist.budget
    return {
        "source": "text",
        "instruction_text": text,
        "query": str(getattr(checklist, "product_type", "") or ""),
        "attributes": list(getattr(checklist, "attributes", []) or []),
        "goal_options": dict(checklist.required),
        "price_upper": float(budget) if budget is not None else 0.0,
        "description": checklist.description,
        "missing": list(checklist.missing),
    }
