"use client";
import { useState, useContext, useEffect, createContext } from "react";
import type { User } from "firebase/auth";
import { type Scenario, recordSchema } from "@/lib/margin";
import { z } from "zod";
const key = "cubicmargin:guest:v1";
const enabled = Boolean(
  process.env.NEXT_PUBLIC_FIREBASE_PROJECT_ID &&
  process.env.NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN &&
  process.env.NEXT_PUBLIC_FIREBASE_API_KEY,
);
const localSchema = recordSchema.extend({
  image: z
    .string()
    .regex(/^data:image\/jpeg;base64,[a-zA-Z0-9+/=]+$/)
    .optional(),
});
type Item = z.infer<typeof localSchema>;
function local(): Item[] {
  return z
    .array(localSchema)
    .parse(JSON.parse(localStorage.getItem(key) ?? "[]"));
}
type Store = {
  user: User | null;
  enabled: boolean;
  items: Item[];
  ready: boolean;
  error: string;
  save: (record: Scenario, image?: string | null) => Promise<void>;
  remove: (id: string) => Promise<void>;
};
const Context = createContext<Store | null>(null);
export function useWorkspace() {
  return useContext(Context)!;
}
async function photo(user: User, id: string, method: string, body?: Blob) {
  const res = await fetch("/api/photos?id=" + id, {
    method,
    headers: { Authorization: "Bearer " + (await user.getIdToken()) },
    body,
  });
  if (!res.ok)
    throw new Error(
      (await res.json().catch(() => null))?.error ??
        "Photo service unavailable.",
    );
  return res;
}
export async function readPhoto(user: User, id: string) {
  return URL.createObjectURL(await (await photo(user, id, "GET")).blob());
}
function newest(items: Item[]) {
  return [...items].sort((a, b) => b.updated - a.updated);
}
export function Workspace({ children }: { children: React.ReactNode }) {
  const [items, setItems] = useState<Item[]>([]),
    [ready, setReady] = useState(false),
    [error, fail] = useState(""),
    [user, setUser] = useState<User | null>(null);
  useEffect(() => {
    let activeUser: User | null = null;
    let closed = false,
      version = 0,
      unsubscribe: (() => void) | undefined;
    async function load(u: User | null) {
      if (closed) return;
      activeUser = u;
      const v = ++version;
      setReady(false);
      setItems([]);
      fail("");
      setUser(u);
      try {
        const data = u
          ? await (await import("@/lib/firebase")).list(u)
          : local();
        if (!closed && v === version) setItems(newest(data));
      } catch {
        if (!closed && v === version)
          fail(
            u
              ? "Could not load cloud scenarios. Check the connection and reload."
              : "Cannot access guest records. Check browser storage permissions.",
          );
      } finally {
        if (!closed && v === version) setReady(true);
      }
    }
    if (enabled)
      import("@/lib/firebase")
        .then((f) => {
          if (!closed) unsubscribe = f.observe(load);
        })
        .catch(() => {
          fail("Sign-in could not load. Please reload.");
          setReady(true);
        });
    else load(null);
    const sync = (e: StorageEvent) => {
      if ((e.key === key || e.key === null) && !activeUser) load(null);
    };
    window.addEventListener("storage", sync);
    return () => {
      closed = true;
      unsubscribe?.();
      window.removeEventListener("storage", sync);
    };
  }, []);
  async function save(s: Scenario, image?: string | null) {
    if (!ready || error)
      throw new Error("Storage is unavailable. Reload and try again.");
    const updated = recordSchema.parse(s);
    const replace = (rows: Item[], item: Item) =>
      newest([item, ...rows.filter((r) => r.id !== item.id)]);
    if (user) {
      const f = await import("@/lib/firebase");
      if (image)
        await photo(user, s.id, "POST", await (await fetch(image)).blob());
      if (image === null && items.find((i) => i.id === s.id)?.photo)
        await photo(user, s.id, "DELETE");
      try {
        await f.write(user, updated);
      } catch {
        if (image && !items.find((i) => i.id === s.id)?.photo)
          await photo(user, s.id, "DELETE").catch(() => {});
        throw new Error(
          "Could not save to Firestore. Check your connection and retry.",
        );
      }
      setItems((current) => replace(current, updated));
    } else {
      const rows = local(),
        previous = rows.find((i) => i.id === s.id);
      const data = replace(rows, {
        ...updated,
        image: image === undefined ? previous?.image : (image ?? undefined),
      });
      try {
        localStorage.setItem(key, JSON.stringify(data));
      } catch {
        throw new Error(
          "Device storage is full. Remove a photo or a saved scenario.",
        );
      }
      setItems(data);
    }
  }
  async function remove(id: string) {
    if (user) {
      if (items.find((i) => i.id === id)?.photo)
        await photo(user, id, "DELETE");
      await (await import("@/lib/firebase")).remove(user, id);
      setItems((rows) => rows.filter((i) => i.id !== id));
    } else {
      const data = local().filter((i) => i.id !== id);
      localStorage.setItem(key, JSON.stringify(data));
      setItems(data);
    }
  }
  return (
    <Context.Provider
      value={{ user, enabled, items, ready, error, save, remove }}
    >
      {error && (
        <div role="alert" className="bg-amber-50 p-3 text-center">
          {error}
        </div>
      )}
      {children}
    </Context.Provider>
  );
}
