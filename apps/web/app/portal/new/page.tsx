"use client";
import { Progress as StageProgress } from "@/components/ui/progress";
import { Label } from "@/components/ui/label";
import { Choice, Option } from "@/components/choice";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";

import { useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowRight, UploadCloud } from "lucide-react";
import {
  Meter,
  startBid,
  trainingUpload,
  type Progress,
} from "@/components/upload";
import { temporary, Person, Template, message, useData } from "@/lib/api";
import { Button } from "@/components/ui/button";
function Drop({ name, title }: { name: string; title: string }) {
  const { data: person } = useData<Person>("/me");
  const [files, set] = useState<string[]>([]);
  return (
    <Label
      nested
      className="relative grid place-items-center content-center gap-2 min-h-44 p-5 rounded-xl border border-dashed border-blue-300 text-center bg-blue-50/40 cursor-pointer hover:bg-blue-50 focus-within:ring-2"
    >
      <UploadCloud className="text-primary" />
      {title}
      <span className="muted text-xs break-all">
        {files.length
          ? files.join(" · ")
          : temporary
            ? "Drop PDFs or browse · 4 MB total"
            : person?.direct
              ? "Drop PDFs or browse · 500 MB each"
              : "Drop PDFs or browse · 100 MB each"}
      </span>
      <Input
        aria-label={title}
        className="absolute inset-0 w-full h-full opacity-0 cursor-pointer"
        type="file"
        accept="application/pdf,.pdf"
        multiple
        name={name}
        onChange={(e) =>
          set(Array.from(e.target.files ?? []).map((f) => f.name))
        }
      />
    </Label>
  );
}
export default function Intake() {
  const [stage, set] = useState(1),
    [busy, wait] = useState(false),
    [issue, say] = useState("");
  const {
    data,
    isPending,
    error: templateError,
    refetch,
  } = useData<Template[]>("/templates");
  const router = useRouter();
  const { data: person } = useData<Person>("/me");
  const [progress, report] = useState<Progress>(null);
  const track = useRef<{ id: string; next: number; key: string } | null>(null);
  return (
    <div className="wrap-app max-w-4xl">
      <Link className="link mb-5 text-sm" href="/portal">
        ← My bids
      </Link>
      <div className="between mb-7">
        <h1>New bid package</h1>
        <span className="over">Step 0{stage} / 02</span>
      </div>
      <StageProgress
        aria-label="Bid intake progress"
        className="mb-6 h-1"
        value={stage === 1 ? 50 : 100}
      />
      {temporary && (
        <p className="note mb-5">
          Temporary demo · Use synthetic files only.{" "}
          <a className="link" href="/samples/Apex-Test-Bid.zip" download>
            Download Apex test files
          </a>
        </p>
      )}
      <form
        className="panel stack gap-6 md:p-8"
        onSubmit={async (e) => {
          e.preventDefault();
          if (stage === 1) {
            set(2);
            return;
          }
          const body = new FormData(e.currentTarget);
          for (const k of ["drawings", "specs"])
            if (!(body.get(k) as File)?.size) {
              say("Add the drawings and project manual PDFs.");
              return;
            }
          wait(true);
          say("");
          try {
            const result = person?.direct
              ? await startBid(body, report, track)
              : await trainingUpload<{ id: string }>("/projects", body, report);
            router.push("/portal/projects/" + result.id);
          } catch (ex) {
            say(message(ex));
            wait(false);
          }
        }}
      >
        <div hidden={stage !== 1}>
          <h2>Project details</h2>
          <div className="mt-6 grid sm:grid-cols-2 gap-5">
            {["title", "gc", "location"].map((key, i) => (
              <Label nested key={key}>
                {["Project title", "General contractor", "Project location"][i]}
                <Input required name={key} maxLength={125} />
              </Label>
            ))}
            <Label nested>
              Trade
              <Input readOnly value="CSI Div 03 - Commercial Concrete" />
            </Label>
            <Label nested>
              Bid due date & time
              <Input name="due" type="datetime-local" required />
            </Label>
            <Label nested>
              US time zone
              <Choice name="zone" defaultValue="CST">
                {["EST", "CST", "MST", "PST"].map((v) => (
                  <Option key={v}>{v}</Option>
                ))}
              </Choice>
            </Label>
            <Label nested className="sm:col-span-2">
              Client Excel template
              <Choice
                name="template"
                required
                disabled={isPending}
                aria-busy={isPending}
              >
                {!data?.length && (
                  <Option value="">
                    {isPending
                      ? "Loading Excel templates…"
                      : templateError
                        ? "Could not load templates"
                        : "Ask your engineer to map a template first"}
                  </Option>
                )}
                {data?.map((t) => (
                  <Option key={t.id} value={t.id}>
                    {t.name}
                  </Option>
                ))}
              </Choice>
            </Label>
            <Label nested className="sm:col-span-2">
              Scope notes & exclusions
              <Textarea name="notes" rows={3} maxLength={350} />
            </Label>
          </div>
        </div>
        <div hidden={stage !== 2}>
          <h2>Bid documents</h2>
          <p className="muted my-4">
            Attach separate unlocked PDFs for each group. Include all revisions
            received so far.
          </p>
          <div className="grid gap-4 md:grid-cols-3">
            <Drop name="drawings" title="Drawings" />
            <Drop name="specs" title="Project manual / spec book" />
            <Drop name="addenda" title="Addenda (optional)" />
          </div>
        </div>
        <Meter value={progress} />
        {!isPending && !templateError && !data?.length && (
          <p className="note">
            Your QA engineer needs to map a workbook before intake. Send the
            blank Excel template through your agreed secure channel.
          </p>
        )}
        {templateError && (
          <p role="alert" className="error">
            Unable to load your templates.{" "}
            <Button
              variant="ghost"
              size="plain"
              type="button"
              className="link"
              onClick={() => void refetch()}
            >
              Try again
            </Button>
          </p>
        )}
        {issue && (
          <p className="error" role="alert">
            {issue}
          </p>
        )}
        <div className="between">
          {stage === 1 ? (
            <Link href="/portal">Cancel</Link>
          ) : (
            <Button
              disabled={busy}
              variant="outline"
              type="button"
              onClick={() => {
                set(1);
                say("");
              }}
            >
              Back
            </Button>
          )}
          <Button disabled={busy || !data?.length}>
            {stage === 1
              ? "Add documents"
              : busy
                ? "Uploading…"
                : "Submit bid package"}
            <ArrowRight />
          </Button>
        </div>
      </form>
    </div>
  );
}
