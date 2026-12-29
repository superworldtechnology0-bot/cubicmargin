"""Transactional notifications only contain escaped text and an authenticated portal link."""

import html
import os

import resend


def send(m):
    resend.api_key = os.environ["RESEND_API_KEY"]
    link = html.escape(os.environ["WEB_ORIGIN"].rstrip("/") + m.link, quote=True)
    body = f'<main style="font:16px/1.6 Arial;color:#0f172a;background:#f8fafc;padding:32px"><div style="max-width:550px;margin:auto;padding:32px;background:white;border:1px solid #e2e8f0;border-radius:14px"><h2 style="color:#1d4ed8">CubicMargin</h2><h3>{html.escape(m.subject)}</h3><p>{html.escape(m.body)}</p><a href="{link}" style="display:inline-block;border-radius:8px;padding:10px 16px;color:white;background:#1d4ed8;text-decoration:none">Open secure workspace</a><p style="font-size:12px;color:#64748b">Division 03 · Commercial concrete</p></div></main>'
    resend.Emails.send(
        {
            "from": os.environ["CM_FROM"],
            "to": [m.recipient],
            "subject": "CubicMargin · " + m.subject,
            "html": body,
        },
        {"idempotency_key": "cm-" + m.id},
    )
