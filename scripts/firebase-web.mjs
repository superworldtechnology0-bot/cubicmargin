import { JWT } from "google-auth-library";
import { appendFile, chmod, readFile } from "node:fs/promises";
import { parseEnv } from "node:util";
import { pathToFileURL } from "node:url";

// Provisioning only. Never import this module into the app or use an Admin SDK to access scenarios.
export async function discover(env, getClient = (opts) => new JWT(opts)) {
  const project =
    env.FIREBASE_PROJECT_ID || env.NEXT_PUBLIC_FIREBASE_PROJECT_ID;
  if (!project || !/^[a-z][a-z0-9-]{4,28}[a-z0-9]$/.test(project))
    throw new Error("Set a valid FIREBASE_PROJECT_ID.");
  if (
    env.NEXT_PUBLIC_FIREBASE_PROJECT_ID &&
    env.NEXT_PUBLIC_FIREBASE_PROJECT_ID !== project
  )
    throw new Error("Firebase project IDs differ. Choose a single project.");
  let apiKey = env.NEXT_PUBLIC_FIREBASE_API_KEY;
  if (!apiKey) {
    const email = env.FIREBASE_CLIENT_EMAIL,
      key = env.FIREBASE_PRIVATE_KEY?.replaceAll("\\n", "\n");
    if (!email || !key)
      throw new Error(
        "Set NEXT_PUBLIC_FIREBASE_API_KEY from the Firebase web app settings, or provide temporary service account variables privately.",
      );
    if (!email.endsWith("@" + project + ".iam.gserviceaccount.com"))
      throw new Error("Use a service account from the selected project.");
    const client = getClient({
      email,
      key,
      scopes: ["https://www.googleapis.com/auth/firebase.readonly"],
    });
    const base =
      "https://firebase.googleapis.com/v1beta1/projects/" +
      project +
      "/webApps";
    const read = async (url) => {
      try {
        return (await client.request({ url, method: "GET", timeout: 15000 }))
          .data;
      } catch {
        throw new Error(
          "Could not read the Firebase web configuration. Check the service account permissions or use NEXT_PUBLIC_FIREBASE_API_KEY directly.",
        );
      }
    };
    let id = env.FIREBASE_WEB_APP_ID;
    if (!id) {
      const data = await read(base + "?pageSize=100");
      const apps = data.apps ?? [];
      const matching = apps.filter(
        (a) => a.displayName?.trim().toLowerCase() === "cubicmargin",
      );
      if (data.nextPageToken || matching.length !== 1)
        throw new Error(
          "Register or select a CubicMargin web app and specify FIREBASE_WEB_APP_ID.",
        );
      id = matching[0].appId;
    }
    if (!/^1:[0-9]+:web:[a-f0-9]+$/i.test(id))
      throw new Error("Invalid FIREBASE_WEB_APP_ID.");
    const config = await read(base + "/" + encodeURIComponent(id) + "/config");
    if (config.projectId !== project || config.appId !== id)
      throw new Error("Firebase returned a different project or app.");
    apiKey = config.apiKey;
  }
  if (!/^AIza[\w-]{35}$/.test(apiKey ?? ""))
    throw new Error("Missing or invalid Firebase web API key.");
  return {
    NEXT_PUBLIC_FIREBASE_PROJECT_ID: project,
    NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN:
      env.NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN || project + ".firebaseapp.com",
    NEXT_PUBLIC_FIREBASE_API_KEY: apiKey,
  };
}

export async function storePublic(settings, path = ".env.local") {
  const existing = await readFile(path, "utf8").catch((e) => {
    if (e.code !== "ENOENT") throw e;
    return "";
  });
  const values = parseEnv(existing);
  const lines = [];
  for (const field of [
    "NEXT_PUBLIC_FIREBASE_PROJECT_ID",
    "NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN",
    "NEXT_PUBLIC_FIREBASE_API_KEY",
  ]) {
    const value = settings[field];
    if (typeof value !== "string" || !value || !/^[\w.-]+$/.test(value))
      throw new Error("Invalid web configuration.");
    if (values[field] && values[field] !== value)
      throw new Error(
        "A different " +
          field +
          " exists in .env.local. Resolve it before continuing.",
      );
    if (!values[field]) lines.push(field + "=" + value);
  }
  if (lines.length)
    await appendFile(path, "\n" + lines.join("\n") + "\n", { mode: 0o600 });
  await chmod(path, 0o600);
}

if (
  process.argv[1] &&
  import.meta.url === pathToFileURL(process.argv[1]).href
) {
  try {
    await storePublic(await discover(process.env));
    console.log(
      "Firebase web settings saved in .env.local. No service-account credentials copied.",
    );
  } catch (e) {
    console.error(e.message);
    process.exitCode = 1;
  }
}
