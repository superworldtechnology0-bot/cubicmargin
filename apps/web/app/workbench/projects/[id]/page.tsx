"use client";
import { Kbd } from "@/components/ui/kbd";
import { Card } from "@/components/ui/card";
import { Badge as StatusBadge } from "@/components/ui/badge";
import { Label } from "@/components/ui/label";
import { Table, TableBody, TableRow, TableCell } from "@/components/ui/table";
import { Choice, Option } from "@/components/choice";
import { Checkbox } from "@/components/ui/checkbox";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";

import { Loading } from "@/components/loading";
import {
  Impacts,
  Readiness,
  RFIs,
  flash,
  Dry,
  DryTable,
} from "@/components/release";
import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import {
  CheckCircle2,
  ArrowLeft,
  Plus,
  Lock,
  FileCheck2,
  Download,
} from "lucide-react";
import {
  api,
  Project,
  Sheet,
  Schedule,
  Risk,
  Template,
  Tools,
  Person,
  message,
  fileUrl,
  useData,
} from "@/lib/api";
import {
  Meter,
  upload,
  trainingUpload,
  type Progress,
} from "@/components/upload";
import { Viewer, Position } from "@/components/viewer";
import { Finding } from "@/components/risks";
import { Badge } from "@/components/shell";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogTitle,
  DialogDescription,
  DialogTrigger,
} from "@/components/ui/dialog";
type Action = (
  verb: string,
  data: FormData | Record<string, unknown>,
) => Promise<boolean>;
type Props = { p: Project; act: Action; jump: (pos: Position) => void };
function SheetRow({ s, i, p, act, jump }: Props & { s: Sheet; i: number }) {
  const [edit, set] = useState(s);
  const locked = p.status === "DELIVERED";
  return (
    <Card variant="panel" className="stack gap-3">
      <div className="between">
        <Button
          variant="ghost"
          size="plain"
          onClick={() => jump(s)}
          className="link mono text-sm"
        >
          {s.number} · p. {s.page}
        </Button>
        <StatusBadge
          variant="status"
          className={s.type === "RASTER" ? "warn" : ""}
        >
          {s.type}
        </StatusBadge>
        <a
          href={fileUrl(p.id, s.split)}
          target="_blank"
          className="link text-xs"
        >
          <Download size={14} />
          Sheet PDF
        </a>
      </div>
      {s.type === "RASTER" && (
        <img
          src={fileUrl(p.id, s.block)}
          alt="Sheet title block"
          className="w-full border"
        />
      )}
      <fieldset
        disabled={locked}
        className="grid grid-cols-2 gap-2 sm:grid-cols-[.8fr_1.45fr_1fr]"
      >
        {(["number", "title", "scale"] as const).map((k, n) => (
          <Label nested key={k}>
            {["Sheet #", "Title", "Scale"][n]}
            <Input
              className={n === 1 ? "" : "mono"}
              value={edit[k]}
              onChange={(e) => set({ ...edit, [k]: e.target.value })}
            />
          </Label>
        ))}
      </fieldset>
      {p.direct && (
        <Label nested>
          Calibration note
          <Input
            value={edit.note || ""}
            disabled={locked}
            onChange={(e) => set({ ...edit, note: e.target.value })}
            placeholder="Known grid or dimension"
          />
        </Label>
      )}
      {s.vertical && (
        <a
          className="link text-xs"
          target="_blank"
          href={fileUrl(p.id, s.vertical)}
        >
          Inspect vertical title strip
        </a>
      )}
      <div className="between">
        {(["relevant", "calibrated"] as const).map((k, n) => (
          <Label nested key={k} className="side">
            <Checkbox
              disabled={locked}
              checked={edit[k]}
              onCheckedChange={(checked) =>
                set({ ...edit, [k]: checked === true })
              }
            />
            {n ? "Scale calibrated" : "In scope"}
          </Label>
        ))}
        {!locked && (
          <Button
            variant="outline"
            disabled={JSON.stringify(edit) === JSON.stringify(s)}
            onClick={() => act("sheet", { ...edit, index: i })}
          >
            Save sheet
          </Button>
        )}
      </div>
    </Card>
  );
}
function RiskDialog({ p, act, r }: { p: Project; act: Action; r?: Risk }) {
  const [open, toggle] = useState(false),
    empty = { file: p.docs[0].id, page: 1, quote: "", section: "" };
  const [sources, change] = useState(r?.citations || [empty]);
  const [issue, say] = useState("");
  return (
    <Dialog
      open={open}
      onOpenChange={(v) => {
        toggle(v);
        if (v) {
          change(r?.citations || [empty]);
          say("");
        }
      }}
    >
      <DialogTrigger asChild>
        <Button variant="outline">
          {r ? (
            "Edit"
          ) : (
            <>
              <Plus />
              Add risk
            </>
          )}
        </Button>
      </DialogTrigger>
      <DialogContent className="max-h-[90vh] overflow-auto">
        <DialogTitle>{r ? "Edit finding" : "Add risk"}</DialogTitle>
        <DialogDescription>
          Copy the exact source text, section and physical page. Saving resets
          the decision.
        </DialogDescription>
        <form
          className="stack"
          onSubmit={async (e) => {
            e.preventDefault();
            const b = Object.fromEntries(new FormData(e.currentTarget));
            if (await act("risk", { ...b, id: r?.id, citations: sources }))
              toggle(false);
            else say("Review all fields before saving.");
          }}
        >
          <Label nested>
            Finding
            <Textarea name="title" required rows={2} defaultValue={r?.title} />
          </Label>
          <div className="grid grid-cols-2 gap-3">
            <Label nested>
              Severity
              <Choice name="severity" defaultValue={r?.severity}>
                {["CRITICAL", "HIGH", "MEDIUM", "INFO"].map((s) => (
                  <Option key={s}>{s}</Option>
                ))}
              </Choice>
            </Label>
            <Label nested>
              Category
              <Choice name="category" defaultValue={r?.category || "PARAMETER"}>
                {[
                  "PARAMETER",
                  "CONFLICT",
                  "DIV 01 TRAP",
                  "ADDENDUM",
                  "EXCLUSION",
                ].map((v) => (
                  <Option key={v}>{v}</Option>
                ))}
              </Choice>
            </Label>
          </div>
          {p.direct && (
            <>
              <Label nested>
                Scope impact
                <Input name="impact" defaultValue={r?.impact} maxLength={500} />
              </Label>
              <Label nested>
                Requirement or revision
                <Textarea
                  name="description"
                  defaultValue={r?.description}
                  maxLength={800}
                />
              </Label>
            </>
          )}
          {sources.map((c, i) => {
            const update = (delta: Partial<typeof c>) =>
              change(sources.map((s, j) => (i === j ? { ...s, ...delta } : s)));
            return (
              <div className="bg-slate-50 p-3 rounded-lg stack gap-2" key={i}>
                <Label nested>
                  Source PDF
                  <Choice
                    value={c.file}
                    onValueChange={(value) => update({ file: value })}
                  >
                    {p.docs.map((d) => (
                      <Option key={d.id} value={d.id}>
                        {d.name}
                      </Option>
                    ))}
                  </Choice>
                </Label>
                <div className="grid grid-cols-[2fr_1fr] gap-3">
                  <Label nested>
                    CSI or sheet #
                    <Input
                      required
                      className="mono"
                      value={c.section}
                      onChange={(e) => update({ section: e.target.value })}
                    />
                  </Label>
                  <Label nested>
                    Page
                    <Input
                      type="number"
                      min={1}
                      value={c.page || ""}
                      required
                      onChange={(e) => update({ page: Number(e.target.value) })}
                    />
                  </Label>
                </div>
                <Label nested>
                  Verbatim quote
                  <Textarea
                    required
                    value={c.quote}
                    onChange={(e) => update({ quote: e.target.value })}
                  />
                </Label>
                {sources.length > 1 && (
                  <Button
                    variant="ghost"
                    size="plain"
                    className="link text-xs"
                    type="button"
                    onClick={() => change(sources.filter((_, j) => i !== j))}
                  >
                    Remove source
                  </Button>
                )}
              </div>
            );
          })}
          <Button
            variant="outline"
            type="button"
            onClick={() => change([...sources, empty])}
          >
            Add another citation
          </Button>
          <Label nested>
            Draft RFI
            <Textarea required name="rfi" defaultValue={r?.rfi} />
          </Label>
          <Label nested>
            Proposal qualification (optional)
            <Textarea
              name="qualification"
              maxLength={420}
              defaultValue={r?.qualification}
              placeholder="Leave blank for standard wording. Applies to conflicts, Division 01 traps and scope gaps."
            />
          </Label>
          {issue && <p className="error">{issue}</p>}
          <Button>Save &amp; verify citations</Button>
        </form>
      </DialogContent>
    </Dialog>
  );
}
function Shield({ p, act, jump }: Props) {
  const [filter, set] = useState("");
  const [focus, choose] = useState(0);
  useEffect(() => {
    function key(e: KeyboardEvent) {
      if (
        e.metaKey ||
        e.ctrlKey ||
        e.altKey ||
        e.repeat ||
        document.querySelector('[role="dialog"]') ||
        (e.target instanceof Element &&
          e.target.closest(
            "input,textarea,select,[role=combobox],[role=option],[contenteditable=true]",
          )) ||
        document.querySelector("fieldset:disabled")
      )
        return;
      const shown = p.risks.filter((r) => !filter || filter === r.category);
      const item = shown[focus];
      if (!item) return;
      const k = e.key.toLowerCase();
      if (k === "j" || k === "k") {
        e.preventDefault();
        const i = (focus + (k === "j" ? 1 : -1) + shown.length) % shown.length;
        choose(i);
        document
          .getElementById("finding-" + i)
          ?.scrollIntoView({ block: "center" });
        return;
      }
      if (
        k === "enter" &&
        !(e.target instanceof Element && e.target.closest("button,a"))
      ) {
        e.preventDefault();
        jump(item.citations[0]);
        return;
      }
      if (
        p.status !== "DELIVERED" &&
        ((k === "a" && item.verified && item.state !== "approved") ||
          (k === "d" && item.state !== "dismissed"))
      ) {
        e.preventDefault();
        void act("risk", {
          id: item.id,
          decision: k === "a" ? "approved" : "dismissed",
        });
      }
    }
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  }, [focus, p, act, jump, filter]);
  const locked = p.status === "DELIVERED";
  return (
    <div className="stack">
      <div className="between">
        <Choice
          aria-label="Risk category"
          className="w-auto!"
          value={filter}
          onValueChange={(value) => {
            set(value);
            choose(0);
          }}
        >
          <Option value="">All findings</Option>
          {Array.from(new Set(p.risks.map((r) => r.category))).map((v) => (
            <Option key={v}>{v}</Option>
          ))}
        </Choice>
        {!locked && <RiskDialog p={p} act={act} />}
      </div>
      <div className="flex flex-wrap gap-2 text-xs items-center text-slate-600">
        <Kbd>J</Kbd>
        <Kbd>K</Kbd> navigate <Kbd>Enter</Kbd> source{" "}
        {!locked && (
          <>
            <Kbd>A</Kbd> approve <Kbd>D</Kbd> dismiss
          </>
        )}
      </div>
      <div className="table-scroll">
        <Table>
          <caption className="p-3 text-sm text-left font-semibold">
            Spec parameter matrix
          </caption>
          <TableBody>
            {p.risks.map((r) => (
              <TableRow key={r.id}>
                <TableCell className="p-2! text-xs">
                  <span className="over">{r.category}</span>
                  <p className="mt-1 font-medium break-words">{r.title}</p>
                </TableCell>
                <TableCell className="p-2!">
                  <Button
                    variant="ghost"
                    size="plain"
                    className="link mono text-xs"
                    onClick={() => jump(r.citations[0])}
                  >
                    {r.citations[0].section}
                  </Button>
                </TableCell>
                <TableCell className="p-2! text-xs!">{r.state}</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>
      {!p.risks.length && (
        <p className="note">
          No automatic findings. Review all source documents before compiling.
        </p>
      )}
      {p.risks
        .filter((r) => !filter || r.category === filter)
        .map((r, i) => (
          <div
            className={
              "panel stack " + (focus === i ? "ring-2 ring-blue-500/30" : "")
            }
            key={r.id}
            id={"finding-" + i}
            onFocus={() => choose(i)}
            onPointerDown={() => choose(i)}
          >
            <Finding p={p} r={r} jump={jump} />
            <div className="flex flex-wrap gap-2">
              <Button variant="outline" onClick={() => jump(r.citations[0])}>
                Jump to page
              </Button>
              {!locked && (
                <>
                  <Button
                    disabled={!r.verified || r.state === "approved"}
                    onClick={() =>
                      act("risk", { id: r.id, decision: "approved" })
                    }
                  >
                    Approve
                  </Button>
                  <RiskDialog p={p} act={act} r={r} />
                  <Button
                    variant="ghost"
                    disabled={r.state === "dismissed"}
                    onClick={() =>
                      act("risk", { id: r.id, decision: "dismissed" })
                    }
                  >
                    Dismiss
                  </Button>
                </>
              )}
            </div>
          </div>
        ))}
    </div>
  );
}
function ScheduleRow({
  p,
  act,
  jump,
  s,
  i,
}: Props & { s: Schedule; i: number }) {
  const [row, set] = useState(s);
  const { data, error } = useQuery({
    queryKey: ["measure", row],
    queryFn: () =>
      api<{ net: string; form: string; gross: string }>("/measure", row),
  });
  return (
    <div className={"panel stack " + (s.crop ? "schedule-pair" : "")}>
      {s.crop && (
        <Button
          variant="ghost"
          size="plain"
          type="button"
          className="text-left"
          onClick={() => jump(s)}
        >
          <span className="link mono text-xs mb-2">
            {s.mark} · p. {s.page}
          </span>
          <img
            className="w-full border"
            alt="Structural schedule crop"
            src={fileUrl(p.id, s.crop)}
          />
        </Button>
      )}
      <fieldset
        disabled={p.status === "DELIVERED"}
        className="grid grid-cols-2 gap-3 sm:grid-cols-3"
      >
        {i === -1 && p.direct && (
          <Label nested>
            Source sheet
            <Choice
              value={row.sheet_id || ""}
              onValueChange={(value) => set({ ...row, sheet_id: value })}
            >
              <Option value="">Select sheet</Option>
              {p.sheets.map((x) => (
                <Option key={x.id} value={x.id}>
                  {x.number}
                </Option>
              ))}
            </Choice>
          </Label>
        )}
        <Label nested>
          Shape
          <Choice
            value={row.shape}
            onValueChange={(value) => set({ ...row, shape: value })}
          >
            {[
              "Spread footing",
              "Wall footing",
              "Square pier",
              "Round pier",
              "Wall",
              "Rectangular pier",
              "Grade beam",
              "Slab edge",
              "Slab",
            ].map((k) => (
              <Option key={k}>{k}</Option>
            ))}
          </Choice>
        </Label>
        {(["mark", "length", "width", "depth", "rebar"] as const).map((k) => (
          <Label nested key={k} className="capitalize">
            {k === "width" && row.shape === "Round pier" ? "Diameter" : k}
            <Input
              className="mono"
              value={row[k]}
              onChange={(e) => set({ ...row, [k]: e.target.value })}
            />
          </Label>
        ))}
      </fieldset>
      {error && <p className="error">{error.message}</p>}
      <div className="between">
        {data && (
          <code className="text-primary text-sm">
            {data.net} CY · {data.form} SFCA / unit
          </code>
        )}
        {p.status !== "DELIVERED" && (
          <Button
            disabled={
              !data ||
              !row.mark.trim() ||
              !row.rebar.trim() ||
              (i === -1 && !!p.direct && !row.sheet_id)
            }
            onClick={() => act("schedule", { ...row, index: i })}
          >
            {i === -1
              ? "Add schedule row"
              : p.direct
                ? s.verified
                  ? "Verified · Save edits"
                  : "Verify schedule row"
                : "Save row"}
          </Button>
        )}
      </div>
    </div>
  );
}
function Compile({ p, act }: { p: Project; act: Action }) {
  const { data } = useData<Template[]>("/templates");
  const [id, set] = useState(p.template),
    [review, write] = useState("");
  const locked = p.status === "DELIVERED";
  const dry = useQuery({
    queryKey: ["dry", p.id, id, p.revision],
    queryFn: () => api<Dry>("/projects/" + p.id + "/dry-run", { template: id }),
  });
  const ok = p.risks.every(
    (r) => r.state === "dismissed" || (r.state === "approved" && r.verified),
  );
  const empty = p.risks.every((r) => r.state === "dismissed");
  return (
    <div className="stack">
      <form
        className="panel stack"
        onSubmit={async (e) => {
          e.preventDefault();
          const form = new FormData(e.currentTarget);
          for (const k of ["marked", "export"])
            if (!(form.get(k) as File)?.size) form.delete(k);
          await act("upload", form);
        }}
      >
        <h3>Bluebeam Revu measurements</h3>
        <p className="muted">
          Use Subject, Measurement, Unit, Sheet, Thickness and Bar columns.{" "}
          <a
            href="/samples/Bluebeam.csv"
            download="Bluebeam.csv"
            className="link"
          >
            Sample CSV
          </a>
          {" · "}
          <a className="link" href="/div03_taxonomy.json" download>
            Division 03 label guide
          </a>
        </p>
        {!locked && (
          <>
            <Label nested>
              Markup export (.csv or .xfdf) {p.export && "· Loaded"}
              <Input
                type="file"
                name="export"
                accept=".csv,.xfdf"
                className="block w-full file:text-primary file:mr-2"
              />
            </Label>
            <Label nested>
              Marked-up PDF {p.marked && "· Loaded"}
              <Input
                type="file"
                name="marked"
                accept=".pdf"
                className="block w-full file:text-primary file:mr-2"
              />
            </Label>
            {!!p.impacts?.length && (
              <Label nested>
                Measurement revision
                <Choice
                  name="revision_label"
                  defaultValue={p.roll?.source || ""}
                >
                  <Option value="">Rev 0 · Original set</Option>
                  {p.impacts.map((a) => (
                    <Option key={a.id} value={a.id}>
                      {a.name}
                    </Option>
                  ))}
                </Choice>
                <span className="muted">
                  Import a complete revised export to compare with Rev 0.
                  Replacing Rev 0 clears prior comparisons.
                </span>
              </Label>
            )}
            <div className="grid grid-cols-2 gap-3">
              <Label nested>
                Concrete waste %
                <Input
                  type="number"
                  min={0}
                  max={100}
                  step=".01"
                  name="waste"
                  placeholder={p.direct ? "5 slabs / 3 walls" : undefined}
                  defaultValue={p.waste || (p.direct ? "" : "0")}
                />
              </Label>
              <Label nested>
                Bar lap % (LF only)
                <Input
                  type="number"
                  min={0}
                  max={100}
                  step=".01"
                  name="lap"
                  defaultValue={p.lap || (p.direct ? "12" : "0")}
                />
              </Label>
            </div>
            <Button variant="outline">Upload &amp; recalculate</Button>
          </>
        )}
        <div className="flex gap-4 text-sm">
          {p.marked && (
            <a className="link" href={fileUrl(p.id, "marked")}>
              Marked plans
            </a>
          )}
          {p.export && (
            <a
              download="Measurements.csv"
              className="link"
              href={fileUrl(p.id, "export")}
            >
              Markup export
            </a>
          )}
        </div>
      </form>
      {p.roll && (
        <Card variant="panel" className="stack">
          <h3>Imperial quantity rollup</h3>
          {Object.entries(p.roll.totals).map(([k, v]) => (
            <div className="between mono text-sm border-b pb-2" key={k}>
              {k}
              <b>
                {v} {k.split("_").at(-1)}
              </b>
            </div>
          ))}
          {p.roll.warnings.map((t) => (
            <p className="error" key={t}>
              {t}
            </p>
          ))}
        </Card>
      )}
      <Card variant="panel" className="stack">
        <Label nested>
          Client Excel template
          <Choice
            value={id}
            onValueChange={(value) => set(value)}
            disabled={locked}
          >
            {data
              ?.filter((t) => p.org === t.org)
              .map((t) => (
                <Option key={t.id} value={t.id}>
                  {t.name}
                </Option>
              ))}
          </Choice>
        </Label>
        <a
          className="link text-xs"
          download="Template.xlsx"
          href={fileUrl(p.id, "template")}
        >
          Download project template
        </a>
        <DryTable value={dry.data} error={dry.error} />
        {empty && (
          <Label nested>
            No-findings review
            <Textarea value={review} onChange={(e) => write(e.target.value)} />
          </Label>
        )}
        {!ok && (
          <p className="note">
            Review and approve or dismiss each Margin Shield item before
            compiling.
          </p>
        )}
        {!locked && (
          <Button
            disabled={
              !dry.data?.safe ||
              !p.roll ||
              !p.marked ||
              p.roll.warnings.length > 0 ||
              !ok ||
              (empty && !review.trim())
            }
            onClick={() =>
              act("compile", { template: id, no_findings: review })
            }
          >
            Compile Deliverables
          </Button>
        )}
        {p.formula && (
          <>
            <StatusBadge variant="status" className="ok w-fit">
              Formulas intact
            </StatusBadge>
            <div className="side text-sm">
              <a className="link" href={fileUrl(p.id, "excel")}>
                Review Excel
              </a>
              <a className="link" href={fileUrl(p.id, "report")}>
                Review report
              </a>
            </div>
          </>
        )}
      </Card>
      <RFIs p={p} />
    </div>
  );
}
function Sign({
  p,
  act,
  checks,
  mark,
  grid,
  set,
}: {
  p: Project;
  act: Action;
  grid: string;
  set: (value: string) => void;
  checks: boolean[];
  mark: (v: boolean[]) => void;
}) {
  const { data } = useData<Tools>("/tools"),
    { data: user } = useData<Person>("/me");

  const calibrated =
    p.sheets.some((s) => s.relevant) &&
    p.sheets.every(
      (s) => !s.relevant || (s.calibrated && s.scale && s.title && s.number),
    );
  const verified = p.risks.every(
    (r) => r.state === "dismissed" || (r.state === "approved" && r.verified),
  );
  const pass =
    p.status === "QA_VERIFICATION" &&
    calibrated &&
    verified &&
    p.formula &&
    p.marked &&
    p.export &&
    p.roll &&
    !p.roll.warnings.length &&
    checks.length === 8 &&
    checks.every(Boolean) &&
    user?.role === "QA_ENGINEER" &&
    (!p.direct || p.schedules.every((s) => s.verified)) &&
    /^.+?=\s*\S/.test(grid);
  if (p.status === "DELIVERED")
    return (
      <Card variant="panel" className="stack">
        <h2 className="side text-emerald-700">
          <CheckCircle2 />
          Delivered
        </h2>
        <p>Signed by {p.signer} · 8/8 QA checks</p>
        <code>{grid}</code>
        <a className="link" href={fileUrl(p.id, "bundle")}>
          Download ZIP bundle
        </a>
      </Card>
    );
  return (
    <Card variant="panel" className="stack">
      <h2>8-point QA sign-off</h2>
      <p className="muted">
        Signing as {user?.name}. Editing project inputs invalidates the compiled
        files.
      </p>
      <Label nested>
        Calibration reference grid
        <Input
          placeholder={"S1.01 Grid A-B = 28'-0\""}
          className="mono"
          value={grid}
          onChange={(e) => set(e.target.value)}
        />
      </Label>
      {data?.checks.map((v, i) => (
        <Label nested key={v} className="side pb-3 border-b">
          <Checkbox
            checked={checks[i]}
            onCheckedChange={(checked) =>
              mark(checks.map((c, j) => (i === j ? checked === true : c)))
            }
          />
          <code className="text-xs text-slate-500">0{i + 1}</code> {v}
        </Label>
      ))}
      {p.direct && user?.role !== "QA_ENGINEER" && (
        <p className="note">A senior QA engineer must sign this bid.</p>
      )}
      {p.direct && p.schedules.some((s) => !s.verified) && (
        <p className="note">Verify every row in Schedules.</p>
      )}
      {!calibrated && (
        <p className="note">Save calibration for all relevant sheets.</p>
      )}
      {!verified && (
        <p className="note">Resolve all findings and verify their citations.</p>
      )}
      {!p.formula && (
        <p className="note">
          Compile the marked plans, workbook and risk report first.
        </p>
      )}
      <Button disabled={!pass} onClick={() => act("deliver", { checks, grid })}>
        {pass ? <FileCheck2 /> : <Lock />}Sign &amp; deliver ·{" "}
        {checks.filter(Boolean).length}/8
      </Button>
    </Card>
  );
}
function Workspace({ p }: { p: Project }) {
  const [progress, report] = useState<Progress>(null);
  const [checks, mark] = useState<boolean[]>(Array(8).fill(false));
  const [grid, setGrid] = useState(p.grid || "");
  const [at, move] = useState<Position>({ file: p.docs[0].id, page: 1 }),
    [error, warn] = useState(""),
    [busy, wait] = useState(false),
    [tab, open] = useState("Sheets");
  const cache = useQueryClient(),
    path = "/projects/" + p.id;
  function jump(c: Position) {
    move({ file: c.file, page: c.page });
    if (innerWidth < 1024) document.getElementById("viewer")?.scrollIntoView();
  }
  useEffect(() => {
    function select(e: Event) {
      const { tab, source } = (e as CustomEvent).detail;
      open(tab);
      if (source) jump(source);
    }
    window.addEventListener("cm:jump", select);
    return () => window.removeEventListener("cm:jump", select);
  }, []);
  const act: Action = async (verb, b) => {
    wait(true);
    warn("");
    try {
      if (b instanceof FormData && p.direct) {
        let revision = p.revision;
        for (const key of ["marked", "export"]) {
          const f = b.get(key);
          if (f instanceof File && f.size) {
            const category =
              key === "marked"
                ? "QA_MARKED_PDF"
                : f.name.toLowerCase().endsWith(".xfdf")
                  ? "BLUEBEAM_XFDF"
                  : "BLUEBEAM_CSV";
            const confirmed = await upload(
              f,
              category,
              report,
              p.id,
              key === "export" ? String(b.get("revision_label") || "") : "",
            );
            revision = confirmed.revision ?? revision;
          }
        }
        b = {
          revision,
          waste: b.get("waste") || null,
          lap: b.get("lap") || "12",
        };
      } else if (b instanceof FormData) b.set("revision", String(p.revision));
      else b = { ...b, revision: p.revision };
      const route =
        path +
        (verb === "deliver" && p.direct ? "/deliver" : "/action/" + verb);
      const updated =
        b instanceof FormData
          ? await trainingUpload<Project>(route, b, report)
          : await api<Project>(route, b);
      await cache.cancelQueries({ queryKey: [path], exact: true });
      setGrid(updated.grid || "");
      cache.setQueryData([path], updated);
      mark(Array(8).fill(false));
      flash(
        verb === "compile"
          ? "Deliverables compiled"
          : verb === "deliver"
            ? "Bid released"
            : verb === "risk"
              ? "Finding updated"
              : "Changes saved",
      );
      await cache.invalidateQueries({ queryKey: ["/projects"] });
      if (verb === "compile" || verb === "deliver") open("QA Sign-Off");
      return true;
    } catch (e) {
      if (message(e).includes("Project changed")) {
        mark(Array(8).fill(false));
        setGrid("");
        await cache.invalidateQueries({ queryKey: [path], exact: true });
      }
      warn(message(e));
      flash(message(e), true);
      return false;
    } finally {
      wait(false);
    }
  };
  const props = { p, act, jump };
  return (
    <div className="bench w-[95%] mx-auto py-5">
      <div className="between mb-5">
        <div>
          <Link href="/workbench" className="side text-xs text-primary mb-2">
            <ArrowLeft size={14} />
            QA queue
          </Link>
          <h1 className="text-2xl">{p.title}</h1>
          <div className="muted">
            {p.org} · {p.gc} · {p.location}
          </div>
        </div>
        <Badge value={p.status} />
      </div>
      <Readiness
        p={p}
        checks={p.status === "DELIVERED" ? 8 : checks.filter(Boolean).length}
      />
      <Impacts p={p} />
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5 items-start">
        <div id="viewer" className="min-w-0 lg:sticky lg:top-3">
          <Viewer p={p} at={at} jump={jump} />
          {p.notes && <p className="muted mt-3 break-words">{p.notes}</p>}
        </div>
        <Tabs
          value={tab}
          onValueChange={(v) => {
            open(v);
            warn("");
          }}
          className="min-w-0 gap-4"
        >
          <div className="qa-tabs sticky top-2 z-10 overflow-x-auto rounded-lg border bg-white/90 backdrop-blur-xl">
            <TabsList className="w-full min-w-max h-11">
              {[
                "Sheets",
                "Margin Shield",
                "Schedules",
                "Bluebeam & Excel",
                "QA Sign-Off",
              ].map((n) => (
                <TabsTrigger
                  key={n}
                  value={n}
                  className="text-[13px] data-[state=active]:text-primary"
                >
                  {n}
                </TabsTrigger>
              ))}
            </TabsList>
          </div>
          <Meter value={progress} />
          {error && (
            <p role="alert" className="error sticky top-2 z-10">
              {error}
            </p>
          )}
          <fieldset disabled={busy} className="min-w-0">
            <TabsContent value="Sheets" className="stack">
              <div className="between">
                <h3>Sheet index</h3>
                <code className="text-sm text-primary">
                  {p.sheets.filter((s) => s.calibrated).length} /{" "}
                  {p.sheets.length} calibrated
                </code>
              </div>
              {p.sheets.map((s, i) => (
                <SheetRow
                  key={i + "-" + JSON.stringify(s)}
                  {...props}
                  i={i}
                  s={s}
                />
              ))}
            </TabsContent>
            <TabsContent value="Margin Shield">
              <RFIs p={p} />
              <Shield {...props} />
            </TabsContent>
            <TabsContent value="Schedules" className="stack">
              <p className="muted">
                Quantities per unit. Width sets the pier side or diameter.
                Confirm against the original schedule.
              </p>
              {p.schedules.map((s, i) => (
                <ScheduleRow
                  key={i + "-" + JSON.stringify(s)}
                  {...props}
                  s={s}
                  i={i}
                />
              ))}
              {p.status !== "DELIVERED" && (
                <ScheduleRow
                  key={p.schedules.length}
                  {...props}
                  i={-1}
                  s={{
                    mark: "",
                    length: "1'",
                    width: "1'",
                    depth: "1'",
                    shape: "Spread footing",
                    rebar: "",
                    file: "",
                    crop: "",
                    page: 1,
                  }}
                />
              )}
            </TabsContent>
            <TabsContent value="Bluebeam & Excel">
              <Compile key={p.revision} p={p} act={act} />
            </TabsContent>
            <TabsContent value="QA Sign-Off">
              <Sign
                p={p}
                act={act}
                checks={checks}
                mark={mark}
                grid={grid}
                set={setGrid}
              />
            </TabsContent>
          </fieldset>
        </Tabs>
      </div>
    </div>
  );
}
export default function Page() {
  const { id } = useParams<{ id: string }>();
  const { data: p, error } = useData<Project>("/projects/" + id, true);
  const cache = useQueryClient();
  if (p?.awaiting_nda)
    return (
      <Card variant="panel" className="wrap-app stack">
        <h1>{p.title}</h1>
        <p>
          Files are locked until both parties execute the mutual NDA and confirm
          scope. Only attest after checking the signed agreement.
        </p>
        <Button
          className="w-fit"
          onClick={async () => {
            try {
              const next = await api<Project>(
                "/projects/" + id + "/action/confirm-nda",
                { revision: p.revision, signed: true },
              );
              cache.setQueryData(["/projects/" + id], next);
            } catch (e) {
              flash(message(e), true);
            }
          }}
        >
          Confirm signed NDA and start audit
        </Button>
      </Card>
    );
  if (p?.error && p.direct)
    return (
      <Card variant="panel" className="wrap-app stack">
        <p role="alert">{p.error}</p>
        <Button
          onClick={async () => {
            try {
              const next = await api<Project>(
                "/projects/" + id + "/action/retry",
                { revision: p.revision },
              );
              cache.setQueryData(["/projects/" + id], next);
            } catch (e) {
              flash(message(e), true);
            }
          }}
        >
          Retry indexing
        </Button>
      </Card>
    );
  if (!p?.sheets && !error && !p?.error)
    return (
      <>
        {p && (
          <div className="wrap-app">
            <Badge value={p.status} />
            <h1 className="mt-3">{p.title}</h1>
            <Readiness p={p} />
          </div>
        )}
        <Loading kind="workbench" label="Indexing bid documents…" />
      </>
    );
  if (!p?.sheets)
    return (
      <Card variant="panel" className="wrap-app">
        {error?.message || p?.error || "Indexing bid documents…"}
      </Card>
    );
  return <Workspace key={p.id} p={p} />;
}
