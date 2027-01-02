"""Cited proposal qualifications prepared only from reviewed findings."""

from typing import Any

CATEGORIES = {
    "CONFLICT",
    "SPEC_DRAWING_CONFLICT",
    "DIV 01 TRAP",
    "DIV01_TRAP",
    "SCOPE_GAP_EXCLUSION",
    "EXCLUSION",
}


def custom(value: Any) -> str:
    if not isinstance(value, str) or len(value) > 420:
        raise ValueError("Proposal qualification must be 420 characters or less")
    return " ".join(value.split())


def draft(r):
    if r.get("category") not in CATEGORIES:
        return ""
    if r.get("qualification"):
        return r["qualification"]
    key = r["category"]
    if key in {"DIV 01 TRAP", "DIV01_TRAP"}:
        return f"{r['title']} — Allowances for this requirement are excluded pending written agreement on scope and responsibility."
    if key in {"CONFLICT", "SPEC_DRAWING_CONFLICT"}:
        return f"{r['title']} — Our base bid follows the drawing notes. Changes required by the conflicting specification are excluded pending written GC clarification."
    return f"{r['title']} — Excluded from the base bid unless expressly included by written clarification."


def exclusions(data):
    items = []
    for r in data["risks"]:
        if (
            r.get("state") != "approved"
            or not r.get("verified")
            or not r.get("citations")
        ):
            continue
        text = draft(r)
        if text:
            refs = ", ".join(f"{c['section']} p. {c['page']}" for c in r["citations"])
            items.append(f"{len(items) + 1}. {text} ({refs})")
    return items
