import { lead } from "@/lib/lead";
export async function POST(req: Request) {
  const parsed = lead.safeParse(await req.json().catch(() => null));
  if (!parsed.success)
    return Response.json(
      { error: "Review your bid details." },
      { status: 422 },
    );
  if (process.env.NEXT_PUBLIC_CM_DEMO === "1")
    return Response.json({ demo: true });
  try {
    const r = await fetch(
      (process.env.CM_API_URL || "http://127.0.0.1:8123") + "/lead",
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(parsed.data),
      },
    );
    if (r.status === 429)
      return Response.json(
        { error: "Too many requests. Try again later." },
        { status: 429 },
      );
    if (r.ok) return Response.json({ ok: true });
  } catch {}
  return Response.json(
    { error: "Request could not be saved. Try again." },
    { status: 503 },
  );
}
