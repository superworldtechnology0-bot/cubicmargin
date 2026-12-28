import { test } from "node:test";
import assert from "node:assert/strict";
import { Writable } from "node:stream";
import type { NextRequest } from "next/server";
import { v2 as cloudinary } from "cloudinary";
import sharp from "sharp";
import { GET, POST, DELETE } from "../app/api/photos/route.ts";

const id = crypto.randomUUID();
function request(method: string, body?: Uint8Array, authenticated = true) {
  const url = "https://example.test/api/photos?id=" + id;
  const req = new Request(url, {
    method,
    headers: {
      "Content-Type": "image/jpeg",
      ...(authenticated ? { Authorization: "Bearer test" } : {}),
    },
    body: body ? new Uint8Array(body) : undefined,
  });
  return Object.assign(req, {
    nextUrl: new URL(url),
  }) as unknown as NextRequest;
}

test("photos require authentication before processing any image", async () => {
  assert.equal((await POST(request("POST", undefined, false))).status, 401);
});
test("authenticated Cloudinary contract using in-process test doubles", async (t) => {
  Object.assign(process.env, {
    CLOUDINARY_CLOUD_NAME: "demo",
    CLOUDINARY_API_KEY: "demo",
    CLOUDINARY_API_SECRET: "demo",
    NEXT_PUBLIC_FIREBASE_API_KEY: "demo",
  });
  let emailVerified = false,
    uploaded = "",
    deleted = "",
    width = 0,
    signed = false;
  t.mock.method(globalThis, "fetch", async (url: string) => {
    if (url.startsWith("https://identitytoolkit.googleapis.com/"))
      return Response.json({
        users: [{ localId: "test-user", emailVerified }],
      });
    signed = url.startsWith(
      "https://res.cloudinary.com/demo/image/authenticated/s--",
    );
    return new Response("photo");
  });
  t.mock.method(
    cloudinary.uploader,
    "upload_stream",
    (
      options: { public_id: string; type: string },
      done: (e: unknown, v?: unknown) => void,
    ) => {
      uploaded = options.public_id;
      assert.equal(options.type, "authenticated");
      return new Writable({
        write(data, _enc, next) {
          sharp(data)
            .metadata()
            .then((result) => {
              width = result.width;
              next();
              done(null, {});
            })
            .catch(done);
        },
      });
    },
  );
  t.mock.method(cloudinary.uploader, "destroy", async (key: string) => {
    deleted = key;
  });
  assert.equal((await GET(request("GET"))).status, 403);
  emailVerified = true;
  assert.equal(
    (await POST(request("POST", new Uint8Array(512001)))).status,
    413,
  );
  assert.equal(
    (await POST(request("POST", new Uint8Array([1, 2])))).status,
    400,
  );
  const jpg = await sharp({
    create: { width: 1200, height: 800, channels: 3, background: "white" },
  })
    .jpeg()
    .toBuffer();
  assert.equal((await POST(request("POST", jpg))).status, 200);
  assert.equal(width, 640);
  assert.match(uploaded, new RegExp("^cubicmargin/[0-9a-f]{64}/" + id + "$"));
  const res = await GET(request("GET"));
  assert.equal(res.status, 200);
  assert.equal(res.headers.get("cache-control"), "private, no-store");
  assert.ok(signed);
  assert.equal((await DELETE(request("DELETE"))).status, 204);
  assert.equal(deleted, uploaded);
});
