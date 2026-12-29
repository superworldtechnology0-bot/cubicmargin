import { links } from "@/lib/nav";
import { Nav, LeadForm, Preview } from "@/components/marketing";
import { Button } from "@/components/ui/button";
import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from "@/components/ui/accordion";
import { Logo } from "@/components/logo";
import {
  ArrowRight,
  FileSpreadsheet,
  Layers,
  ShieldCheck,
  ScanEye,
  Ruler,
  Ban,
  LockKeyhole,
  FileCheck2,
  UploadCloud,
  FileSearch,
  Signature,
} from "lucide-react";
const files = [
  [
    Layers,
    "Bluebeam-ready marked-up PDF",
    "Color-coded scope, measured extents, and sheet-by-sheet annotations your estimating team can inspect in Revu.",
  ],
  [
    FileSpreadsheet,
    "Your Excel bid workbook",
    "Audited quantities go directly into your input cells. Existing formulas and your own labor and material rates stay in place.",
  ],
  [
    ShieldCheck,
    "1-page Spec & Addendum Risk Log",
    "Margin Shield flags buried requirements, drawing conflicts, and revisions with exact citations and draft RFIs.",
  ],
] as const;
const steps = [
  [
    UploadCloud,
    "Upload your bid package",
    "Send drawings, specs, addenda, and your workbook.",
  ],
  [
    FileSearch,
    "Index sheets & audit specs",
    "AI drafts a sheet index and Margin Shield findings for review.",
  ],
  [
    Ruler,
    "Measure in Bluebeam",
    "Engineers calibrate plans and run deterministic imperial math.",
  ],
  [
    Signature,
    "Sign off & deliver",
    "A named engineer completes all eight checks before 48-hour delivery.",
  ],
] as const;
const faq = [
  [
    "Do you price my concrete or labor?",
    "No. We deliver audited quantities. You control every unit cost, labor rate, and markup in your own workbook.",
  ],
  [
    "How do you verify scale and imperial quantities?",
    "Our engineers check plan dimensions against a known grid in Bluebeam Revu. Deterministic calculations convert measurements to CY, SF, SFCA, LF, LBS and TONS.",
  ],
  [
    "What if an addendum arrives just before bid day?",
    "Send the revision and your deadline immediately. We flag changes in the risk log and confirm timing with you. Retainers include addendum updates.",
  ],
  [
    "Who reviews my takeoff?",
    "A named civil QA engineer checks the measurements, source citations, Excel formulas, and RFIs before signing the deliverables.",
  ],
  [
    "How do you handle NDAs and data security?",
    "We can execute an NDA before intake. Project files are private. AI processing requires confirmed zero-data-retention terms and no training on client data. Use synthetic documents only in the demo.",
  ],
];
const comparison = [
  [
    "Pricing & lock-in",
    "Per project",
    "Software subscription",
    "Annual commitment",
    "$250 test, then monthly",
  ],
  [
    "Spec & addendum auditing",
    "Varies by provider",
    "Estimator review",
    "Plan dependent",
    "Page citations & draft RFIs",
  ],
  [
    "Excel template fit",
    "Standard exports",
    "Manual transfer",
    "Integration dependent",
    "Your live formulas preserved",
  ],
  [
    "Imperial QA accuracy",
    "Review varies",
    "Self-verified",
    "AI + reviewer",
    "8 checks, named engineer",
  ],
];
export default function Home() {
  return (
    <div className="market bg-white">
      <Nav />
      <main>
        <div className="hero">
          <div className="wrap grid items-center relative lg:grid-cols-[54%_46%] pt-12 lg:py-[68px]">
            <div className="z-10">
              <div className="eyebrow flex items-center gap-3 text-[10px] sm:text-xs">
                <span className="h-[2px] w-6 bg-primary" />
                <span>
                  <code>CSI DIVISION 03</code> <span className="mx-1">•</span>{" "}
                  Commercial Concrete Pre-Construction
                </span>
              </div>
              <h1>
                Audited Concrete
                <br />
                Takeoffs &amp; Spec Risk
                <br />
                Audits in <span className="text-primary">48 Hours.</span>
              </h1>
              <p>
                Get marked-up plans for Bluebeam, verified quantities in your
                Excel template, and a one-page risk log. A senior civil engineer
                checks the drawings, specs, and addenda before signing off.
              </p>
              <div className="mt-8 flex flex-wrap gap-3">
                <Button
                  asChild
                  className="h-[52px] w-full sm:w-auto text-[15px] has-[>svg]:px-5"
                >
                  <a href="#request">
                    Run a 48-Hour Live Bid Test
                    <ArrowRight className="size-[18px]" />
                  </a>
                </Button>
                <Button
                  asChild
                  variant="outline"
                  className="h-[52px] w-full sm:w-auto border-slate-300 has-[>svg]:px-4"
                >
                  <a href="#shield">
                    <ScanEye className="size-[18px] text-primary" />
                    Inspect Sample Deliverable Bundle
                  </a>
                </Button>
              </div>
            </div>
            <div className="lg:absolute lg:w-[50%] lg:-right-[1.7%] max-lg:mx-auto max-lg:mt-7 max-lg:max-w-[550px]">
              <img
                alt="Structural axonometric drawing of a concrete frame with spread footings, columns, slabs and reinforcing bars"
                width={670}
                height={590}
                src="/structure.svg"
                className="w-full"
              />
            </div>
          </div>
        </div>
        <div className="border-y bg-white">
          <div className="wrap grid grid-cols-2 py-6 gap-y-5 lg:grid-cols-4 lg:divide-x">
            {(
              [
                [
                  Ruler,
                  <>
                    100% Imperial Units{" "}
                    <code className="text-xs">(CY / SFCA / LBS)</code>
                  </>,
                ],
                [Ban, "Zero Fake Pricing"],
                [FileCheck2, "Your Excel Formulas Intact"],
                [LockKeyhole, "NDA & Zero-Data-Retention"],
              ] as const
            ).map(([Icon, t], i) => (
              <div
                key={i}
                className="side px-2 lg:justify-center font-medium text-xs md:text-[15px]"
              >
                <Icon className="text-primary size-5" />
                <span>{t}</span>
              </div>
            ))}
          </div>
        </div>
        <div className="bg-slate-50 border-b">
          <div className="wrap py-12">
            <div className="between mb-5">
              <h2 className="!text-[28px] !m-0">Inspect a sample bid</h2>
              <span className="over">
                Dallas, TX &nbsp; / &nbsp; Division 03
              </span>
            </div>
            <Preview />
          </div>
        </div>
        <section className="wrap" id="deliverables">
          <span className="eyebrow">Deliverables</span>
          <h2>One bid. Three verified files.</h2>
          <div className="grid gap-5 md:grid-cols-3">
            {files.map(([I, t, p], i) => (
              <article className="panel md:p-7" key={t}>
                <div className="between text-primary">
                  <I size={30} />
                  <code>0{i + 1}</code>
                </div>
                <h3 className="mt-7 mb-3 text-xl">{t}</h3>
                <p className="muted text-base">{p}</p>
              </article>
            ))}
          </div>
        </section>
        <div className="bg-slate-50 border-y">
          <section className="wrap" id="how">
            <span className="eyebrow">How it works</span>
            <h2>From plan set to signed bid package</h2>
            <div className="grid gap-7 sm:grid-cols-2 lg:grid-cols-4">
              {steps.map(([I, t, p], i) => (
                <article key={t} className="border-t border-blue-200 pt-6">
                  <div className="side text-primary">
                    <I />
                    <code>0{i + 1}</code>
                  </div>
                  <h3 className="mt-5 mb-2">{t}</h3>
                  <p className="muted">{p}</p>
                </article>
              ))}
            </div>
            <div id="scope" className="mt-16 table-scroll">
              <table className="mobile-grid">
                <thead>
                  <tr>
                    <th>CSI Division 03 scope</th>
                    <th>Measurement basis</th>
                    <th>Units</th>
                  </tr>
                </thead>
                <tbody>
                  {[
                    [
                      "Foundations & substructure",
                      "Footings, walls, piers",
                      "CY / LF",
                    ],
                    [
                      "Slabs & flatwork",
                      "Slabs on grade, dock thickening",
                      "CY / SF",
                    ],
                    [
                      "Formwork & vapor barriers",
                      "Contact and coverage areas",
                      "SFCA / SF",
                    ],
                    [
                      "ASTM reinforcing steel",
                      "#3–#11 bars and lap splices",
                      "LBS / TONS",
                    ],
                  ].map((r) => (
                    <tr key={r[0]}>
                      {r.map((c, i) => (
                        <td data-label={["Scope", "Basis", "Units"][i]} key={c}>
                          {c}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </div>
        <section className="wrap" id="compare">
          <span className="eyebrow">Compare</span>
          <h2>Compare your takeoff options</h2>
          <div className="table-scroll">
            <table className="min-w-[900px] mobile-grid comparison">
              <thead>
                <tr>
                  {[
                    "Approach",
                    "Offshore shops",
                    "Self-serve AI",
                    "Annual AI + QA",
                    "CubicMargin",
                  ].map((t) => (
                    <th className="last:bg-primary last:text-white" key={t}>
                      {t}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {comparison.map((r) => (
                  <tr key={r[0]}>
                    {r.map((c, i) => (
                      <td
                        data-label={
                          [
                            "",
                            "Offshore shops",
                            "Self-serve AI",
                            "Annual AI + QA",
                            "CubicMargin",
                          ][i]
                        }
                        className="font-sans! last:bg-blue-50 last:text-blue-800 last:font-semibold"
                        key={c}
                      >
                        {c}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="muted mt-4">
            Illustrative comparison. Terms and review processes vary by provider
            and plan.
          </p>
        </section>
        <div className="bg-slate-50 border-y">
          <section className="wrap" id="pricing">
            <div className="text-center">
              <span className="eyebrow">Pricing</span>
              <h2>Start with a live bid.</h2>
            </div>
            <div className="mx-auto grid max-w-4xl gap-6 md:grid-cols-2">
              {["48-Hour Live Bid Test", "Dedicated Monthly Retainer"].map(
                (t, i) => (
                  <article className="panel p-8 last:border-blue-200" key={t}>
                    <h3>{t}</h3>
                    <div className="text-[30px] font-semibold my-5 tracking-tight">
                      {i ? "$2,800 – $4,200 / mo" : "$250"}
                    </div>
                    <p className="muted mb-6 min-h-12">
                      {i
                        ? "Month-to-month, addendum updates included, zero annual lock-in."
                        : "Credited 100% toward Month 1. Try all three deliverables on your next commercial bid."}
                    </p>
                    <Button asChild className="w-full">
                      <a href="#request">
                        {i ? "Discuss a retainer" : "Start 48-Hr Bid Test"}{" "}
                        <ArrowRight />
                      </a>
                    </Button>
                  </article>
                ),
              )}
            </div>
            <p className="muted text-center mt-7">
              Built for US commercial concrete subcontractors bidding 5+
              commercial jobs/month.
            </p>
          </section>
        </div>
        <section id="faq" className="wrap grid md:grid-cols-[2fr_3fr] gap-6">
          <div>
            <span className="eyebrow">FAQ</span>
            <h2>Estimator questions</h2>
          </div>
          <Accordion type="single" collapsible>
            {faq.map(([q, a]) => (
              <AccordionItem value={q} key={q}>
                <AccordionTrigger className="text-base font-semibold">
                  {q}
                </AccordionTrigger>
                <AccordionContent className="muted text-base">
                  {a}
                </AccordionContent>
              </AccordionItem>
            ))}
          </Accordion>
        </section>
        <div className="bg-blue-50">
          <section
            id="request"
            className="wrap grid gap-8 items-center lg:grid-cols-[2fr_3fr]"
          >
            <div>
              <span className="eyebrow">Live bid test</span>
              <h2>Bring your next concrete bid.</h2>
              <p className="text-slate-600">
                Tell us about your estimating workflow and the deadline you need
                to meet.
              </p>
            </div>
            <LeadForm />
          </section>
        </div>
      </main>
      <footer className="wrap py-10 between">
        <div>
          <Logo />
          <p className="muted mt-3">
            US commercial concrete pre-construction
            <br />
            NDA available · Zero AI training on your data
          </p>
        </div>
        <div className="flex flex-wrap gap-4 text-sm">
          <a href="#scope">Division 03 scope</a>
          {links.map(([t, u]) => (
            <a key={t} href={u}>
              {t}
            </a>
          ))}
        </div>
      </footer>
    </div>
  );
}
