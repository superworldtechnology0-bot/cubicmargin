"use client";
import { useState } from "react";
import Link from "next/link";
import {
  Download,
  Plus,
  GitCompare,
  PackageOpen,
  Copy,
  Trash2,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  Dialog,
  DialogContent,
  DialogTitle,
  DialogDescription,
} from "@/components/ui/dialog";
import { Thumbnail } from "@/components/photo";
import { useWorkspace } from "@/components/workspace";
import {
  type Scenario,
  estimate,
  units,
  dollars,
  percent,
  csv,
} from "@/lib/margin";
function download(rows: Scenario[]) {
  const url = URL.createObjectURL(
    new Blob([csv(rows)], { type: "text/csv;charset=utf-8;" }),
  );
  const a = document.createElement("a");
  a.href = url;
  a.download = "cubicmargin.csv";
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 5000);
}
export default function Library() {
  const { user, items, ready, error, remove } = useWorkspace();
  const [query, set] = useState(""),
    [sort, order] = useState("newest"),
    [selected, select] = useState<Scenario | null>(null);
  const [issue, report] = useState(""),
    [busy, wait] = useState(false);
  const filtered = items.filter((i) =>
    i.name.toLowerCase().includes(query.trim().toLowerCase()),
  );
  if (sort === "margin")
    filtered.sort((a, b) => estimate(b.spec).margin - estimate(a.spec).margin);
  if (sort === "name") filtered.sort((a, b) => a.name.localeCompare(b.name));
  return (
    <div className="wrap py-12">
      <div className="mb-8 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="heading">Saved scenarios</h1>
          <p className="sub mt-2">
            {!ready
              ? "Loading…"
              : user
                ? "Synced with your account."
                : "Saved in this browser only."}
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          {items.length >= 2 && (
            <Button asChild variant="outline">
              <Link href="/compare">
                <GitCompare />
                Compare
              </Link>
            </Button>
          )}
          <Button asChild>
            <Link href="/calculator">
              <Plus />
              New scenario
            </Link>
          </Button>
        </div>
      </div>
      {ready &&
        !error &&
        (items.length === 0 ? (
          <div className="panel flex flex-col items-center gap-4 py-16 text-center md:py-24">
            <PackageOpen className="size-12 text-primary" />
            <h2 className="text-2xl">Save your first scenario</h2>
            <p className="sub max-w-sm">
              Enter your costs and box dimensions in the calculator, then choose
              Save scenario to keep them here.
            </p>
            <Button asChild>
              <Link href="/calculator">Open calculator</Link>
            </Button>
          </div>
        ) : (
          <>
            <div className="mb-5 flex flex-wrap gap-2">
              <Input
                type="search"
                name="search"
                autoComplete="off"
                placeholder="Search by name…"
                aria-label="Search scenarios"
                className="w-full bg-white sm:mr-auto sm:w-72"
                value={query}
                onChange={(e) => set(e.target.value)}
              />
              <select
                aria-label="Sort scenarios"
                className="rounded-lg border bg-white px-3 text-sm"
                value={sort}
                onChange={(e) => order(e.target.value)}
              >
                <option value="newest">Most recent</option>
                <option value="margin">Highest margin</option>
                <option value="name">Name</option>
              </select>
              <Button
                variant="outline"
                onClick={() => download(filtered)}
                disabled={!filtered.length}
              >
                <Download />
                Export CSV
              </Button>
            </div>
            {!filtered.length && <p>No matching scenarios.</p>}
            <ul className="grid gap-4">
              {filtered.map((item) => {
                const { id, name, spec: s, updated } = item,
                  r = estimate(s),
                  href = "/calculator?id=" + id;
                return (
                  <li
                    className="panel grid items-center gap-5 md:p-5 lg:grid-cols-[1fr_1fr_auto]"
                    key={id}
                  >
                    <Link
                      href={href}
                      className="flex min-w-0 items-center gap-4 hover:text-primary"
                    >
                      <Thumbnail {...item} key={updated} />
                      <div className="min-w-0">
                        <h2 className="truncate text-lg tracking-tight">
                          {name}
                        </h2>
                        <p className="sub mt-1">
                          {s.length} × {s.width} × {s.height} {units(s).size} ·{" "}
                          {new Date(updated).toLocaleDateString()}
                        </p>
                      </div>
                    </Link>
                    <dl className="grid grid-cols-3 gap-3">
                      {[
                        ["Shipping", dollars(r.shipping)],
                        ["Profit", dollars(r.net)],
                        ["Margin", percent(r.margin)],
                      ].map(([label, v]) => (
                        <div key={label}>
                          <dt className="sub">{label}</dt>
                          <dd className="num font-semibold">{v}</dd>
                        </div>
                      ))}
                    </dl>
                    <div className="flex gap-2">
                      <Button variant="outline" asChild>
                        <Link href={href}>Edit</Link>
                      </Button>
                      <Button variant="ghost" asChild>
                        <Link href={href + "&copy=1"}>
                          <Copy />
                          Duplicate
                        </Link>
                      </Button>
                      <Button
                        variant="ghost"
                        aria-label={"Delete " + name}
                        className="text-destructive"
                        size="icon"
                        onClick={() => {
                          select(item);
                          report("");
                        }}
                      >
                        <Trash2 />
                      </Button>
                    </div>
                  </li>
                );
              })}
            </ul>
          </>
        ))}
      <Dialog
        open={!!selected}
        onOpenChange={(v) => {
          if (!v && !busy) select(null);
        }}
      >
        <DialogContent>
          <DialogTitle>Delete this scenario?</DialogTitle>
          <DialogDescription className="break-words">
            This permanently removes {selected?.name} and its attached photo.
          </DialogDescription>
          {issue && <p role="alert">{issue}</p>}
          <div className="flex justify-end gap-2">
            <Button
              variant="outline"
              disabled={busy}
              onClick={() => select(null)}
            >
              Cancel
            </Button>
            <Button
              variant="destructive"
              disabled={busy}
              onClick={async () => {
                if (!selected) return;
                wait(true);
                try {
                  await remove(selected.id);
                  select(null);
                } catch {
                  report("Could not delete this scenario. Please try again.");
                } finally {
                  wait(false);
                }
              }}
            >
              Delete
            </Button>
          </div>
        </DialogContent>
      </Dialog>
    </div>
  );
}
