import { v2 as cloudinary } from "cloudinary";
import { z } from "zod";
import sharp from "sharp";
import type { NextRequest } from "next/server";
import { createHash } from "node:crypto";
export const runtime = "nodejs";
const fail = (error: string, status: number) =>
  Response.json({ error }, { status });
async function handler(request: NextRequest) {
  const id = request.nextUrl.searchParams.get("id");
  if (!z.string().uuid().safeParse(id).success)
    return fail("Invalid record.", 400);
  const auth = request.headers.get("authorization");
  if (!auth?.startsWith("Bearer "))
    return fail("Sign in to manage photos.", 401);
  const {
    CLOUDINARY_CLOUD_NAME: cloud_name,
    CLOUDINARY_API_KEY: api_key,
    CLOUDINARY_API_SECRET: api_secret,
    NEXT_PUBLIC_FIREBASE_API_KEY: key,
  } = process.env;
  if (!key || !cloud_name || !api_key || !api_secret)
    return fail("Cloud photos are unavailable. Save without an image.", 503);
  try {
    const response = await fetch(
      "https://identitytoolkit.googleapis.com/v1/accounts:lookup?key=" +
        encodeURIComponent(key),
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ idToken: auth.slice(7) }),
        cache: "no-store",
        signal: AbortSignal.timeout(8000),
      },
    );
    const user = response.ok && (await response.json()).users?.[0];
    if (!user?.localId || user.disabled)
      return fail("Please sign in again.", 401);
    if (!user.emailVerified)
      return fail(
        "Verify your email under Account before uploading photos.",
        403,
      );
    cloudinary.config({ cloud_name, api_key, api_secret, secure: true });
    const public_id =
      "cubicmargin/" +
      createHash("sha256").update(user.localId).digest("hex") +
      "/" +
      id;
    if (request.method === "DELETE") {
      await cloudinary.uploader.destroy(public_id, {
        type: "authenticated",
        invalidate: true,
      });
      return new Response(null, { status: 204 });
    }
    if (request.method === "GET") {
      const url = cloudinary.url(public_id, {
        type: "authenticated",
        sign_url: true,
        secure: true,
        format: "jpg",
        version: Math.floor(Date.now() / 1000),
      });
      const result = await fetch(url, {
        cache: "no-store",
        signal: AbortSignal.timeout(10000),
      });
      if (!result.ok) return fail("Photo unavailable.", 404);
      return new Response(result.body, {
        headers: {
          "Content-Type": "image/jpeg",
          "Cache-Control": "private, no-store",
        },
      });
    }
    if (request.headers.get("content-type") !== "image/jpeg")
      return fail("JPEG required.", 415);
    const limit = 512000;
    if (!request.body || Number(request.headers.get("content-length")) > limit)
      return fail("File too large.", 413);
    const reader = request.body.getReader(),
      chunks: Uint8Array[] = [];
    let bytes = 0;
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      bytes += value.byteLength;
      if (bytes > limit) {
        await reader.cancel();
        return fail("File too large.", 413);
      }
      chunks.push(value);
    }
    const raw = Buffer.concat(chunks);
    if (raw[0] !== 255 || raw[1] !== 216) return fail("Invalid photo.", 400);
    const image = await sharp(raw, { limitInputPixels: 4000000 })
      .resize(640, 640, { fit: "inside", withoutEnlargement: true })
      .jpeg()
      .toBuffer()
      .catch(() => null);
    if (!image) return fail("Invalid photo.", 400);
    await new Promise((resolve, reject) =>
      cloudinary.uploader
        .upload_stream(
          {
            public_id,
            type: "authenticated",
            resource_type: "image",
            overwrite: true,
            invalidate: true,
          },
          (e, v) => (e ? reject(e) : resolve(v)),
        )
        .end(image),
    );
    return Response.json({ saved: true });
  } catch {
    return fail("Could not reach the photo service. Try again later.", 502);
  }
}
export { handler as GET, handler as POST, handler as DELETE };
