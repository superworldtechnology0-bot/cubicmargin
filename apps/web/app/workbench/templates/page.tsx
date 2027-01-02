"use client";
import { Card } from "@/components/ui/card";
import { Label } from "@/components/ui/label";
import {
  Table,
  TableHeader,
  TableRow,
  TableHead,
  TableBody,
  TableCell,
} from "@/components/ui/table";
import { Choice, Option } from "@/components/choice";
import { Input } from "@/components/ui/input";

import { useState } from "react";
import { DryTable, Dry, flash } from "@/components/release";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api, message, useData, Template, Tools } from "@/lib/api";
import { Button } from "@/components/ui/button";
import {
  Meter,
  upload,
  trainingUpload,
  type Progress,
} from "@/components/upload";
import Link from "next/link";
type Preview = { sheets: Record<string, string[][]>; keys: string[] };
export default function Templates() {
  const cache = useQueryClient(),
    { data: tools } = useData<Tools>("/tools"),
    { data: templates } = useData<Template[]>("/templates");
  const [progress, report] = useState<Progress>(null);
  const [original, store] = useState<File>();
  const [handle, remember] = useState("");
  const [preview, set] = useState<Preview>(),
    [sheet, choose] = useState(""),
    [error, warn] = useState(""),
    [success, notify] = useState(""),
    [active, select] = useState("SOG_CY"),
    [mapping, map] = useState<Record<string, string>>({}),
    [busy, wait] = useState(false);
  const test = useQuery({
    queryKey: [
      "mapping",
      handle,
      original?.name,
      original?.lastModified,
      sheet,
      mapping,
    ],
    enabled: !!preview && !!original && !!Object.keys(mapping).length,
    queryFn: () => {
      const f = new FormData();
      if (original) f.set("file", original);
      f.set("sheet", sheet);
      f.set("mapping", JSON.stringify(mapping));
      return api<Dry>(
        "/templates/dry-run",
        tools?.direct ? { file_id: handle, sheet, mapping } : f,
      );
    },
  });
  return (
    <div className="wrap-app">
      <Link href="/workbench" className="link mb-4 text-sm">
        ← QA queue
      </Link>
      <h1>Client Excel templates</h1>
      <p className="muted mt-2 mb-6">
        Select an input cell for each quantity. Formula cells are protected
        during mapping and compilation.
      </p>
      <form
        className="grid gap-6 lg:grid-cols-[330px_1fr] items-start"
        onSubmit={async (e) => {
          e.preventDefault();
          const form = new FormData(e.currentTarget);
          form.set("mapping", JSON.stringify(mapping));
          warn("");
          wait(true);
          try {
            await api(
              "/templates",
              tools?.direct ? { sheet, mapping, file_id: handle } : form,
            );
            notify("Template mapped and saved.");
            flash("Template saved");
            await cache.invalidateQueries({ queryKey: ["/templates"] });
          } catch (ex) {
            warn(message(ex));
          } finally {
            wait(false);
          }
        }}
      >
        <Card variant="panel" className="stack">
          <Label nested>
            Client organization
            <Choice name="org" required>
              {tools?.clients.map((c) => (
                <Option key={c}>{c}</Option>
              ))}
            </Choice>
          </Label>
          <Label nested>
            Excel workbook (.xlsx)
            <Input
              type="file"
              name="file"
              accept=".xlsx"
              className="block w-full text-sm file:text-primary file:mr-2"
              required
              disabled={busy || !tools}
              onChange={async (e) => {
                const file = e.target.files?.[0];
                store(file);
                set(undefined);
                warn("");
                notify("");
                map({});
                if (!file) return;
                const data = new FormData();
                data.set("file", file);
                wait(true);
                try {
                  const ticket = tools?.direct
                    ? await upload(file, "CLIENT_TEMPLATE", report)
                    : null;
                  remember(ticket?.file_id || "");
                  const p = ticket
                    ? await api<Preview>("/preview", {
                        file_id: ticket.file_id,
                      })
                    : await trainingUpload<Preview>("/preview", data, report);
                  set(p);
                  choose(Object.keys(p.sheets)[0]);
                } catch (ex) {
                  warn(message(ex));
                } finally {
                  wait(false);
                }
              }}
            />
          </Label>
          <Meter value={progress} />
          {preview && (
            <>
              <Label nested>
                Worksheet
                <Choice
                  name="sheet"
                  value={sheet}
                  onValueChange={(value) => {
                    choose(value);
                    map({});
                  }}
                >
                  {Object.keys(preview.sheets).map((k) => (
                    <Option key={k}>{k}</Option>
                  ))}
                </Choice>
              </Label>
              <Label nested>
                Quantity key
                <Choice
                  value={active}
                  className="mono"
                  onValueChange={(value) => select(value)}
                >
                  {preview.keys.map((k) => (
                    <Option key={k}>{k}</Option>
                  ))}
                </Choice>
              </Label>
              <Label nested>
                Target cell
                <Input
                  className="mono"
                  placeholder="C12"
                  value={mapping[active] || ""}
                  onChange={(e) =>
                    map({ ...mapping, [active]: e.target.value.toUpperCase() })
                  }
                />
              </Label>
              {Object.entries(mapping).map(([k, v]) => (
                <div key={k} className="between">
                  <code className="text-xs">
                    {k} → {v}
                  </code>
                  <Button
                    variant="ghost"
                    size="plain"
                    type="button"
                    className="link text-sm"
                    onClick={() =>
                      map(
                        Object.fromEntries(
                          Object.entries(mapping).filter(([key]) => key !== k),
                        ),
                      )
                    }
                  >
                    Remove
                  </Button>
                </div>
              ))}
              <Button
                disabled={
                  !Object.keys(mapping).length || busy || !test.data?.safe
                }
              >
                Save template
              </Button>
            </>
          )}
          {error && <p className="error">{error}</p>}
          {success && <p className="note">{success}</p>}
        </Card>
        {preview ? (
          <div className="stack">
            {Object.keys(mapping).length > 0 && (
              <DryTable value={test.data} error={test.error} />
            )}
            <p className="muted text-xs">
              Preview shows the first 60 rows and 10 columns. Select a cell or
              enter its full address. Shaded formulas are protected.
            </p>
            <div
              className="table-scroll max-h-[65vh] workbook"
              tabIndex={0}
              aria-label="Worksheet preview"
            >
              <Table className="mono text-xs">
                <TableHeader className="sticky top-0">
                  <TableRow>
                    <TableHead />{" "}
                    {preview.sheets[sheet][0]?.map((_, i) => (
                      <TableHead key={i}>
                        {String.fromCharCode(65 + i)}
                      </TableHead>
                    ))}
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {preview.sheets[sheet].map((row, i) => (
                    <TableRow key={i}>
                      <TableHead className="p-2 sticky left-0">
                        {i + 1}
                      </TableHead>
                      {row.map((cell, j) => {
                        const ref = String.fromCharCode(65 + j) + (i + 1);
                        return (
                          <TableCell key={j} className="p-0! border">
                            <Button
                              variant="ghost"
                              size="plain"
                              title={ref}
                              aria-label={ref}
                              type="button"
                              disabled={cell.startsWith("=")}
                              className={
                                "text-left p-2 min-w-16 w-full min-h-9 whitespace-normal break-words hover:bg-blue-50 disabled:bg-slate-100 disabled:text-slate-500 " +
                                (Object.values(mapping).includes(ref)
                                  ? "bg-blue-100"
                                  : "")
                              }
                              onClick={() => map({ ...mapping, [active]: ref })}
                            >
                              {cell || " "}
                            </Button>
                          </TableCell>
                        );
                      })}
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
          </div>
        ) : (
          <Card variant="panel">
            <h2>Mapped workbooks</h2>
            {!templates && (
              <div
                className="mt-4 h-16 bg-slate-100 animate-pulse rounded"
                role="status"
                aria-label="Loading templates"
              />
            )}
            {templates?.length === 0 && (
              <p className="muted mt-3">
                Choose a client workbook to map your first quantity.
              </p>
            )}
            {templates?.map((t) => (
              <div key={t.id} className="border-t mt-5 pt-4">
                <p className="font-semibold">{t.name}</p>
                <p className="muted">{t.org}</p>
                <code className="text-xs">
                  {Object.entries(t.mapping)
                    .map((k) => k.join(" → "))
                    .join("  ·  ")}
                </code>
              </div>
            ))}
          </Card>
        )}
      </form>
    </div>
  );
}
