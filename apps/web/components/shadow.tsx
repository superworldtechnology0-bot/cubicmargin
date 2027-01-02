"use client";
import Link from "next/link";
import { useState, useEffect } from "react";
import { z } from "zod";
import {
  ArrowRight,
  FileStack,
  ArrowLeft,
  CheckCircle2,
  UploadCloud,
  LockKeyhole,
  X,
  Clock3,
} from "lucide-react";
import { useForm, Controller, useWatch } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { Logo } from "./logo";
import { Button } from "./ui/button";
import { Card } from "./ui/card";
import { Label } from "./ui/label";
import { Input } from "./ui/input";
import { Checkbox } from "./ui/checkbox";
import {
  Select,
  SelectTrigger,
  SelectValue,
  SelectContent,
  SelectItem,
} from "./ui/select";
import {
  Dialog,
  DialogTrigger,
  DialogTitle,
  DialogContent,
  DialogDescription,
} from "./ui/dialog";
import {
  Meter,
  type Progress,
  type Grant,
  sendFile,
  trainingUpload,
} from "./upload";
import { api, useData, message, steps, names } from "@/lib/api";

const volumes = ["1–4", "5–10", "11–20", "20+"] as const;
const zones = {
  EST: "America/New_York",
  CST: "America/Chicago",
  MST: "America/Denver",
  PST: "America/Los_Angeles",
};
const schema = z.object({
  name: z.string().trim().min(2).max(100),
  role: z.string().trim().min(2).max(90),
  company: z.string().trim().min(2).max(150),
  email: z.email().max(180),
  bids: z.enum(volumes),
  project: z.string().trim().min(2).max(150),
  due: z.iso.datetime({ local: true, precision: -1 }),
  zone: z.enum(["EST", "CST", "MST", "PST"]),
  nda: z
    .boolean()
    .refine((v) => v, "Please acknowledge the confidentiality terms."),
  sitework: z.boolean(),
});
const zonesList = [
  ["DRAWINGS", "Drawings PDF"],
  ["SPEC_BOOK", "Spec book PDF"],
  ["ADDENDUM", "Addenda PDFs"],
  ["CLIENT_TEMPLATE", "Excel bid template"],
] as const;
type Result = {
  id: string;
  token: string;
  target: string;
  status: string;
  zone: keyof typeof zones;
  awaiting_nda?: boolean;
};

function Frame({ children }: { children: React.ReactNode }) {
  return (
    <main className="audit-frame mx-auto max-w-6xl px-5 md:px-9 pb-20">
      <div className="between py-7 mb-8">
        <Logo />
        <Link href="/" className="link text-sm">
          <ArrowLeft size={16} />
          Home
        </Link>
      </div>
      {children}
    </main>
  );
}
function Receipt({
  data,
  demo,
  tracker = false,
}: {
  data: Result;
  demo?: boolean;
  tracker?: boolean;
}) {
  const [now, tick] = useState(() => Date.now());
  useEffect(() => {
    const i = setInterval(() => tick(Date.now()), 1000);
    return () => clearInterval(i);
  }, []);
  const left = Math.max(Math.ceil((Date.parse(data.target) - now) / 1000), 0);
  return (
    <Card className="mx-auto max-w-xl p-7 md:p-10 rounded-3xl">
      <CheckCircle2 size={36} className="text-emerald-700" />
      <h1>
        {tracker
          ? names[steps.indexOf(data.status)] || "Intake"
          : demo
            ? "Sample package received"
            : "Shadow audit received"}
      </h1>
      <div>
        <p className="muted">Tracking ID</p>
        <code className="text-sm break-all">{data.id}</code>
      </div>
      {demo ? (
        <p className="note">
          Training workspace only. No email was sent. The sample status stays in
          intake and expires with your session.
        </p>
      ) : (
        <p>
          {data.awaiting_nda
            ? "We’ll confirm your scope and mutual NDA before engineering review. Check your email for a private tracking link."
            : "This status view contains no project files or contact information."}
        </p>
      )}
      {data.status !== "DELIVERED" && (
        <div className="bg-slate-50 rounded-xl p-5 space-y-2">
          <p className="side text-sm">
            <Clock3 size={16} />
            48-hour target {data.awaiting_nda ? "· pending qualification" : ""}
          </p>
          <code className="text-3xl">
            {left
              ? [Math.floor(left / 3600), Math.floor(left / 60) % 60, left % 60]
                  .map((n) => String(n).padStart(2, "0"))
                  .join(":")
              : "Target reached"}
          </code>
          <p className="muted">
            {new Date(data.target).toLocaleString("en-US", {
              timeZone: zones[data.zone],
              dateStyle: "medium",
              timeStyle: "long",
            })}
          </p>
        </div>
      )}
      {!tracker && (
        <Button asChild className="rounded-full">
          <Link href={"/shadow-audit/status#" + data.token}>
            Track audit status <ArrowRight />
          </Link>
        </Button>
      )}
    </Card>
  );
}
export function Tracker() {
  const [data, set] = useState<Result>();
  const [failed, error] = useState(false);
  const { data: mode } = useData<{ demo: boolean }>("/accounts");
  useEffect(() => {
    let version = 0;
    async function read() {
      const token = location.hash.slice(1);
      const n = ++version;
      try {
        const res = await api<Result>("/shadow/status", { token });
        if (n === version) {
          set(res);
          error(false);
        }
      } catch {
        if (n === version) {
          error(true);
          set(undefined);
        }
      }
    }
    function reset() {
      set(undefined);
      error(false);
      void read();
    }
    reset();
    const t = setInterval(read, 30000);
    window.addEventListener("hashchange", reset);
    return () => {
      version++;
      clearInterval(t);
      window.removeEventListener("hashchange", reset);
    };
  }, []);
  return (
    <Frame>
      {failed ? (
        <Card className="p-8">
          <h1>Tracking link unavailable</h1>
          <p>
            Check your private link or request a fresh one from your reviewer.
          </p>
        </Card>
      ) : data && mode ? (
        <Receipt data={data} tracker demo={mode.demo} />
      ) : (
        <div className="animate-pulse h-72 max-w-xl bg-slate-200 rounded-3xl mx-auto" />
      )}
    </Frame>
  );
}
export function ShadowForm() {
  const {
    data: mode,
    error: modeError,
    refetch,
  } = useData<{ demo: boolean }>("/accounts");
  const {
    control,
    register,
    handleSubmit,
    setError,
    formState: { errors, isSubmitting },
  } = useForm<z.infer<typeof schema>>({
    resolver: zodResolver(schema),
    defaultValues: { zone: "CST", sitework: false, nda: false },
  });
  const [files, select] = useState<Record<string, File[]>>({});
  const [result, done] = useState<Result>();
  const [progress, report] = useState<Progress>(null);
  const volume = useWatch({ control, name: "bids" });
  if (result)
    return (
      <Frame>
        <Receipt data={result} demo={mode?.demo} />
      </Frame>
    );
  function text(
    key: "name" | "role" | "email" | "company" | "project" | "due",
    label: string,
    placeholder = "",
    type = "text",
  ) {
    return (
      <div className="grid gap-2 min-w-0">
        <Label htmlFor={key}>{label}</Label>
        <Input
          id={key}
          type={type}
          placeholder={placeholder}
          {...register(key)}
          className="h-11 rounded-xl"
        />
        {errors[key] && <span className="error">{errors[key]?.message}</span>}
      </div>
    );
  }
  function options(
    key: "zone" | "bids",
    label: string,
    choices: readonly string[],
  ) {
    return (
      <div className="grid gap-2 min-w-0">
        <Label htmlFor={key}>{label}</Label>
        <Controller
          name={key}
          control={control}
          render={({ field }) => (
            <Select
              value={field.value ?? ""}
              onValueChange={field.onChange}
              name={key}
            >
              <SelectTrigger className="w-full rounded-xl h-11!" id={key}>
                <SelectValue placeholder="Select volume" />
              </SelectTrigger>
              <SelectContent>
                {choices.map((v) => (
                  <SelectItem value={v} key={v}>
                    {v}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          )}
        />
        {errors[key] && <span className="error">Choose an option</span>}
      </div>
    );
  }
  return (
    <Frame>
      <div className="grid gap-9 lg:grid-cols-[.88fr_1.3fr] items-start">
        <aside className="space-y-6 lg:sticky lg:top-10">
          <p className="eyebrow">Division 03 · One live bid</p>
          <h1 className="text-[clamp(2.3rem,4vw,3.15rem)] leading-[1.05] font-medium tracking-[-.038em]">
            Your free <span className="whitespace-nowrap">48-hour</span> shadow
            audit.
          </h1>
          <p className="text-slate-600 text-lg">
            Compare our verified takeoff with your in-house estimate. Keep the
            marked plans, workbook, risk log and RFIs.
          </p>
          <Card className="gap-3 rounded-2xl p-5">
            <LockKeyhole className="text-primary" />
            <strong>Private by design</strong>
            <p className="muted">
              We require a signed mutual NDA before review. Client files stay in
              encrypted, isolated storage and are excluded from AI training.
            </p>
            <Dialog>
              <DialogTrigger asChild>
                <Button
                  variant="link"
                  type="button"
                  className="p-0 w-fit h-auto"
                >
                  Review confidentiality terms
                </Button>
              </DialogTrigger>
              <DialogContent>
                <DialogTitle>Mutual NDA &amp; zero AI training</DialogTitle>
                <DialogDescription className="leading-relaxed">
                  Both parties sign a mutual NDA before review. We use the
                  documents only for this bid and limit access to authorized
                  reviewers. Documents are encrypted in transit and at rest. AI
                  processing requires approved zero-retention terms. Retention
                  and deletion follow the signed agreement. Acknowledging this
                  summary does not sign the NDA.
                </DialogDescription>
              </DialogContent>
            </Dialog>
          </Card>
          {mode?.demo && (
            <div className="note">
              Demo · Only use synthetic files, up to 4 MB in total. No email
              will be sent.{" "}
              <a
                className="link underline"
                href="/samples/Apex-Test-Bid.zip"
                download
              >
                Download practice files
              </a>
            </div>
          )}
        </aside>
        <Card className="rounded-3xl p-5 sm:p-8 min-w-0">
          <form
            noValidate
            onSubmit={handleSubmit(async (contact) => {
              if (!mode) return;
              const entries = Object.entries(files).flatMap(
                ([category, list]) => list.map((file) => ({ category, file })),
              );
              try {
                if (!files.DRAWINGS?.length || !files.SPEC_BOOK?.length)
                  throw Error("Add the drawings and spec book PDFs.");
                for (const { file, category } of entries) {
                  const excel = category === "CLIENT_TEMPLATE";
                  if (
                    !file.name
                      .toLowerCase()
                      .endsWith(excel ? ".xlsx" : ".pdf") ||
                    !file.size ||
                    file.size > (excel ? 25 : 500) * 1024 ** 2
                  )
                    throw Error(
                      "Select valid PDFs up to 500 MB and a workbook up to 25 MB.",
                    );
                }
                if (mode.demo) {
                  if (
                    entries.reduce((total, { file }) => total + file.size, 0) >
                    4194304
                  )
                    throw Error("Use a maximum of 4 MB in this demo.");
                  const form = new FormData();
                  form.append("contact", JSON.stringify(contact));
                  for (const x of entries) form.append(x.category, x.file);
                  done(
                    await trainingUpload<Result>(
                      "/shadow/submit",
                      form,
                      report,
                    ),
                  );
                } else {
                  const { token, grants } = await api<{
                    token: string;
                    grants: Omit<Grant, "file_id">[];
                  }>("/shadow/prepare", {
                    contact,
                    files: entries.map(({ file, category }) => ({
                      category,
                      filename: file.name,
                      size: file.size,
                    })),
                  });
                  for (const [i, { file }] of entries.entries()) {
                    report({ name: file.name, percent: 0, checking: false });
                    await sendFile(file, grants[i], report);
                  }
                  report({ name: "Package", percent: 100, checking: true });
                  done(await api<Result>("/shadow/confirm", { token }));
                }
                window.scrollTo(0, 0);
              } catch (e) {
                setError("root", { message: message(e) });
              } finally {
                report(null);
              }
            })}
          >
            <fieldset disabled={isSubmitting} className="space-y-6 min-w-0">
              <h2>Contact details</h2>
              <div className="grid sm:grid-cols-2 gap-5">
                {text("name", "Full name", "Jordan Smith")}
                {text("role", "Role", "Chief Estimator")}
                {text("company", "Company name")}
                {text("email", "Work email", "", "email")}
              </div>
              {options("bids", "Monthly commercial concrete bids", volumes)}
              {volume === "1–4" && (
                <p className="note">
                  Retainers are designed for teams bidding 5+ jobs a month. You
                  can still submit this package for review.
                </p>
              )}
              <h2 className="border-t pt-6">Bid details</h2>
              {text("project", "Project name")}
              <div className="grid gap-4 sm:grid-cols-[1.6fr_1fr]">
                {text("due", "Bid due date and time", "", "datetime-local")}
                {options("zone", "US timezone", Object.keys(zones))}
              </div>
              <div className="grid gap-3 sm:grid-cols-2">
                {zonesList.map(([category, label], i) => (
                  <div key={category} className="min-w-0">
                    <Label className="flex flex-col items-center text-center gap-2 relative border border-dashed rounded-xl hover:bg-blue-50 border-slate-300 bg-slate-50 p-5 focus-within:ring-2 ring-blue-400">
                      <UploadCloud size={20} className="text-primary" />
                      {label}
                      <span className="text-xs text-slate-500 font-normal">
                        {i >= 2 ? "Optional · " : ""}Drop or browse
                      </span>
                      <Input
                        type="file"
                        aria-label={label}
                        name={category}
                        className="absolute inset-0 w-full h-full opacity-0 cursor-pointer"
                        multiple={i === 2}
                        accept={i === 3 ? ".xlsx" : ".pdf"}
                        onChange={(e) => {
                          select({
                            ...files,
                            [category]: Array.from(e.target.files || []),
                          });
                          e.target.value = "";
                        }}
                      />
                    </Label>
                    {files[category]?.map((f, k) => (
                      <div className="side text-xs mt-2" key={k}>
                        <FileStack size={15} />
                        <span className="break-all">{f.name}</span>
                        <Button
                          type="button"
                          aria-label={"Remove " + f.name}
                          className="ml-auto"
                          variant="ghost"
                          size="icon-xs"
                          onClick={() =>
                            select({
                              ...files,
                              [category]: files[category].filter(
                                (_, j) => k !== j,
                              ),
                            })
                          }
                        >
                          <X />
                        </Button>
                      </div>
                    ))}
                  </div>
                ))}
              </div>
              {(["sitework", "nda"] as const).map((k) => (
                <div key={k}>
                  <div className="flex gap-3 items-start">
                    <Controller
                      control={control}
                      name={k}
                      render={({ field }) => (
                        <Checkbox
                          id={k}
                          checked={field.value}
                          onCheckedChange={field.onChange}
                          className="mt-0.5"
                        />
                      )}
                    />
                    <Label className="leading-normal" htmlFor={k}>
                      {k === "sitework"
                        ? "I also bid Division 31 sitework. Notify me when available."
                        : "I acknowledge the mutual NDA and zero-AI-training terms."}
                    </Label>
                  </div>
                  {errors[k] && <p className="error">{errors[k]?.message}</p>}
                </div>
              ))}
              <Meter value={progress} />
              {errors.root && (
                <p className="error" role="alert">
                  {errors.root.message}
                </p>
              )}
              {modeError && (
                <Button
                  variant="outline"
                  type="button"
                  onClick={() => refetch()}
                >
                  Reconnect to intake
                </Button>
              )}
              <Button
                className="w-full rounded-full h-12"
                disabled={isSubmitting || !mode}
              >
                {isSubmitting ? "Receiving package…" : "Submit shadow audit"}
                <ArrowRight />
              </Button>
              <Link className="link text-sm" href="/">
                <ArrowLeft size={14} /> Back to CubicMargin
              </Link>
            </fieldset>
          </form>
        </Card>
      </div>
    </Frame>
  );
}
