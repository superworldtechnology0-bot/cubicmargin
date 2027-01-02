import {
  Table,
  TableHeader,
  TableRow,
  TableHead,
  TableBody,
  TableCell,
} from "@/components/ui/table";
import Link from "next/link";
import Image from "next/image";
import { SiteHero, Reveal, Structure } from "@/components/site-hero";
import { SlabLab } from "@/components/slab-lab";
import { LeadForm, Preview } from "@/components/marketing";
import {
  Accordion,
  AccordionItem,
  AccordionContent,
  AccordionTrigger,
} from "@/components/ui/accordion";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { BentoGrid, BentoGridItem } from "@/components/ui/bento-grid";
import {
  ArrowUpRight,
  ArrowRight,
  ScanLine,
  ShieldCheck,
  FileSpreadsheet,
  Layers,
  UploadCloud,
  FileSearch,
  Ruler,
  Signature,
  LockKeyhole,
} from "lucide-react";
import { Logo } from "@/components/logo";
import "./landing.css";
import "./studio.css";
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
    "We index the sheets and check drawings against specifications and addenda.",
  ],
  [
    Ruler,
    "Measure in Bluebeam",
    "Engineers check the grid scale and measure concrete, formwork, and rebar.",
  ],
  [
    Signature,
    "Sign off & deliver",
    "A named civil engineer verifies eight checks before releasing the bid package.",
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
    "$0 audit, optional retainer",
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

const scope = [
  ["Foundations & substructure", "Footings, walls, piers", "CY / LF"],
  ["Slabs & flatwork", "Slabs on grade, dock thickening", "CY / SF"],
  ["Formwork & vapor barriers", "Contact and coverage areas", "SFCA / SF"],
  ["ASTM reinforcing steel", "#3–#11 bars and lap splices", "LBS / TONS"],
];
function Label({ children }: { children: string }) {
  return (
    <div className="kicker">
      <i />
      {children}
    </div>
  );
}
function Matrix({ head, rows }: { head: string[]; rows: string[][] }) {
  return (
    <div className="table-scroll">
      <Table className="mobile-grid">
        <TableHeader>
          <TableRow>
            {head.map((x) => (
              <TableHead key={x}>{x}</TableHead>
            ))}
          </TableRow>
        </TableHeader>
        <TableBody>
          {rows.map((row) => (
            <TableRow key={row[0]}>
              {row.map((x, i) => (
                <TableCell data-label={head[i]} key={i}>
                  {x}
                </TableCell>
              ))}
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  );
}
function Artwork({ index }: { index: number }) {
  if (index === 0)
    return (
      <div className="art model">
        <Image
          width={500}
          height={415}
          src="/structure.svg"
          alt="Concrete frame detail"
        />
      </div>
    );
  if (index === 1)
    return (
      <div className="art cells">
        <div>
          {[
            "C12  ·  Concrete",
            "785.50 CY",
            "C18  ·  Forms",
            "1,420 SFCA",
            "C24  ·  Rebar",
            "24.85 TONS",
          ].map((x) => (
            <code key={x}>{x}</code>
          ))}
        </div>
      </div>
    );
  return (
    <div className="art log">
      <div>
        <span>
          <ShieldCheck size={17} />
          Margin Shield
        </span>
        <p>
          <del>3,500 PSI</del> → 4,000 PSI
        </p>
        <small>S0.01 &nbsp;/&nbsp; 03 30 00 · p. 22</small>
      </div>
    </div>
  );
}
export default function Home() {
  return (
    <div className="landing">
      <a href="#main" className="skip-tour">
        Skip to the slab calculator
      </a>
      <SiteHero />
      <main id="main">
        <SlabLab />
        <div className="night">
          <section className="frame">
            <div className="center">
              <Label>Margin Shield</Label>
              <h2>
                See what changed.
                <br />
                Know where to look.
              </h2>
            </div>
            <Reveal className="preview">
              <Preview />
            </Reveal>
          </section>
        </div>
        <section className="frame" id="deliverables">
          <Label>Deliverables</Label>
          <h2>
            Three verified files.
            <br />
            <span>One bid package.</span>
          </h2>
          <BentoGrid className="md:auto-rows-auto gap-5">
            {files.map(([Icon, title, copy], i) => (
              <BentoGridItem
                key={title}
                className="document"
                icon={<Icon className="text-primary" size={22} />}
                title={<h3>{title}</h3>}
                description={<p>{copy}</p>}
                header={<Artwork index={i} />}
              />
            ))}
          </BentoGrid>
          <div className="between mt-7 gap-5">
            <p className="text-slate-600">
              Plus a pre-bid RFI pack with proposal qualifications for your GC.
            </p>
            <Button variant="outline" asChild className="rounded-full">
              <a href="#shield">
                <ScanLine /> Inspect the sample
              </a>
            </Button>
          </div>
        </section>
        <section
          className="field-view"
          aria-label="From drawings to the jobsite"
        >
          <Image
            src="/drawing.webp"
            width={1671}
            height={940}
            alt=""
            unoptimized
          />
          <Image
            className="built"
            src="/site.webp"
            width={1672}
            height={940}
            alt="Concrete structure under construction"
            unoptimized
          />
          <div className="frame field-copy">
            <h2>From plan to pour.</h2>
            <p>
              On a data center, warehouse, or public works bid, a single note in
              an 800-page manual can change the scope. We check it against your
              plans before the concrete crew mobilizes.
            </p>
          </div>
        </section>
        <div className="cloud">
          <section className="frame" id="how">
            <div className="center">
              <Label>How it works</Label>
              <h2>
                From plans to sign-off
                <br />
                in 48 hours.
              </h2>
            </div>
            <div className="timeline">
              {steps.map(([Icon, title, copy], i) => (
                <Reveal className="step" key={title}>
                  <span className="number">0{i + 1}</span>
                  <Card>
                    <Icon className="text-primary" />
                    <h3>{title}</h3>
                    <p>{copy}</p>
                  </Card>
                  <div className="phase">
                    {["Intake", "Audit", "Takeoff", "Delivery"][i]}
                  </div>
                </Reveal>
              ))}
            </div>
          </section>
        </div>
        <section className="frame" id="scope">
          <Label>Division 03</Label>
          <div className="scope-layout">
            <div>
              <h2>What’s measured.</h2>
              <Matrix head={["Scope", "Basis", "Units"]} rows={scope} />
            </div>
            <Structure />
          </div>
          <h3 className="mt-16">Built to grow with your pre-con team</h3>
          <div className="growth">
            {[
              [
                "Today",
                "Audited Division 03 takeoffs and Margin Shield risk audits",
              ],
              ["Built in", "Pre-bid RFI packs and bid-day exclusions"],
              [
                "Expanding next",
                "Submittal compliance and Division 31 sitework",
              ],
            ].map(([when, what], i) => (
              <div key={when}>
                <strong>{when}</strong>
                <Badge
                  variant="secondary"
                  className={i < 2 ? "bg-blue-50 text-primary" : ""}
                >
                  {i < 2 ? "Active" : "Planned"}
                </Badge>
                <p>{what}</p>
              </div>
            ))}
          </div>
        </section>
        <div className="cloud">
          <section id="compare" className="frame">
            <Label>Compare</Label>
            <h2>Who checks the details?</h2>
            <Matrix
              head={[
                "Approach",
                "Offshore shops",
                "Self-serve AI",
                "Annual AI + QA",
                "CubicMargin",
              ]}
              rows={comparison}
            />
            <p className="muted mt-4">
              Typical arrangements. Individual provider terms and review
              practices vary.
            </p>
          </section>
        </div>
        <section id="pricing" className="frame">
          <div className="center">
            <Label>Pricing</Label>
            <h2>Try us on a live bid.</h2>
          </div>
          <div className="prices">
            {[
              "48-Hour Live Bid Shadow Audit",
              "Dedicated Pre-Con Retainer",
            ].map((title, i) => (
              <Card key={title}>
                <h3>{title}</h3>
                <div className="price">
                  {i ? "$2,800–$4,200" : "$0"}{" "}
                  <small>{i ? "/ month" : "/ one bid"}</small>
                </div>
                <p>
                  {i
                    ? "Get ongoing takeoffs mapped to your exact Excel template, including addendum updates. Month-to-month with no annual lock-in."
                    : "For qualifying US commercial concrete subs bidding 5+ jobs a month. Compare our takeoff with your estimator’s on one upcoming bid. Keep the files either way."}
                </p>
                <Button
                  asChild
                  className="action mt-auto"
                  variant={i ? "outline" : "default"}
                >
                  <Link href={i ? "#request" : "/shadow-audit"}>
                    {i ? "Discuss a retainer" : "Start Free Shadow Audit"}{" "}
                    <ArrowUpRight />
                  </Link>
                </Button>
              </Card>
            ))}
          </div>
        </section>
        <section className="frame split" id="faq">
          <div>
            <Label>FAQ</Label>
            <h2>
              Questions estimators
              <br />
              ask us first.
            </h2>
            <a href="#request" className="link">
              Talk to our team <ArrowRight size={16} />
            </a>
          </div>
          <Accordion type="single" collapsible>
            {[
              ...faq,
              [
                "How does a shadow audit work?",
                "Send one upcoming job. After confirming scope and the mutual NDA, we independently measure your package. Compare the results with your own estimate before deciding whether to continue.",
              ],
            ].map(([q, a]) => (
              <AccordionItem value={q} key={q}>
                <AccordionTrigger>{q}</AccordionTrigger>
                <AccordionContent>{a}</AccordionContent>
              </AccordionItem>
            ))}
          </Accordion>
        </section>
        <div className="cloud">
          <section className="frame split" id="request">
            <div>
              <Label>Contact</Label>
              <h2>Have a bid in mind?</h2>
              <p className="text-slate-600">
                Talk to an engineer about your next deadline or a dedicated
                retainer.
              </p>
              <Card className="trust">
                <LockKeyhole size={21} />
                <strong>Mutual NDA · No AI training</strong>
                <p>
                  Before review, we require a signed mutual NDA. Client plans
                  stay in private, encrypted company storage and are never used
                  to train AI models.
                </p>
              </Card>
            </div>
            <LeadForm />
          </section>
        </div>
      </main>
      <footer className="night">
        <div className="frame">
          <div className="footer-links">
            <div>
              <Logo />
              <p>Pre-construction for US commercial concrete subcontractors.</p>
            </div>
            {[
              [
                ["Services", "#deliverables"],
                ["Sample bid", "#shield"],
                ["Scope", "#scope"],
                ["Compare", "#compare"],
              ],
              [
                ["Process", "#how"],
                ["Pricing", "#pricing"],
                ["FAQ", "#faq"],
                ["Contact", "#request"],
                ["Slab calculator", "/tools/slab-change"],
              ],
              [
                ["Client Portal", "/login"],
                ["Free shadow audit", "/shadow-audit"],
              ],
            ].map((col) => (
              <div key={col[0][0]}>
                {col.map(([name, url]) => (
                  <Link href={url} key={name}>
                    {name}
                  </Link>
                ))}
              </div>
            ))}
          </div>
          <div className="wordmark" aria-hidden>
            CubicMargin
          </div>
        </div>
      </footer>
    </div>
  );
}
