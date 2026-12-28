import { test } from "node:test";
import assert from "node:assert/strict";
import { mkdtemp, readFile, unlink, rmdir } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { discover, storePublic } from "../scripts/firebase-web.mjs";
const projectId = "demo-cubicmargin";
const appId = "1:23456:web:12abcd";
const apiKey = "AIza" + "X".repeat(35);
const env = {
  FIREBASE_PROJECT_ID: projectId,
  FIREBASE_CLIENT_EMAIL: "reader@demo-cubicmargin.iam.gserviceaccount.com",
  FIREBASE_PRIVATE_KEY: "example\\nvalue",
};
test("lookup uses only the selected app, saving public configuration without credentials", async () => {
  const settings = await discover(env, (({ scopes, key }: any) => {
    assert.deepEqual(scopes, [
      "https://www.googleapis.com/auth/firebase.readonly",
    ]);
    assert.equal(key, "example\nvalue");
    return {
      request: async ({ url, method }: { url: string; method: string }) => {
        assert.equal(method, "GET");
        if (url.includes("?"))
          return {
            data: {
              apps: [
                { displayName: "Existing application", appId: "other" },
                { displayName: "CubicMargin", appId },
              ],
            },
          };
        assert.ok(url.endsWith(encodeURIComponent(appId) + "/config"));
        return { data: { apiKey, projectId, appId } };
      },
    };
  }) as any);
  const dir = await mkdtemp(join(tmpdir(), "cm-web-")),
    path = join(dir, "settings");
  try {
    await storePublic({ ...settings, ...env }, path);
    await storePublic(settings, path);
    const file = await readFile(path, "utf8");
    assert.equal(file.trim().split("\n").length, 3);
    assert.ok(
      file
        .trim()
        .split("\n")
        .every((line) => line.startsWith("NEXT_PUBLIC_FIREBASE_")),
    );
    assert.ok(
      !file.includes("PRIVATE_KEY") &&
        !file.includes("iam.gserviceaccount.com"),
    );
    await assert.rejects(
      storePublic(
        { ...settings, NEXT_PUBLIC_FIREBASE_PROJECT_ID: "other" },
        path,
      ),
      /different/,
    );
  } finally {
    await unlink(path);
    await rmdir(dir);
  }
});
test("direct setup does not need an admin key and rejects conflicting projects", async () => {
  const settings = await discover({
    FIREBASE_PROJECT_ID: projectId,
    NEXT_PUBLIC_FIREBASE_API_KEY: apiKey,
  });
  assert.equal(
    settings.NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN,
    projectId + ".firebaseapp.com",
  );
  await assert.rejects(
    discover({ ...env, NEXT_PUBLIC_FIREBASE_PROJECT_ID: "other-project" }),
    /differ/,
  );
  await assert.rejects(
    discover({ FIREBASE_PROJECT_ID: projectId }),
    /NEXT_PUBLIC_FIREBASE_API_KEY/,
  );
});
