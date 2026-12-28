import Link from "next/link";
import {
  ArrowRight,
  Check,
  CirclePlay,
  Box,
  Scale,
  ChartNoAxesCombined,
  Layers,
  PackageOpen,
  SlidersHorizontal,
  ChartColumnIncreasing,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Parcel } from "@/components/parcel";
import { Demo } from "@/components/demo";
import {
  Accordion,
  AccordionItem,
  AccordionContent,
  AccordionTrigger,
} from "@/components/ui/accordion";
const features = [
  {
    icon: Scale,
    title: "Billable weight",
    text: "See what the carrier bills.",
  },
  {
    icon: ChartNoAxesCombined,
    title: "Profit per order",
    text: "Include fees and packaging.",
  },
  { icon: Layers, title: "Box comparison", text: "Find the better fit." },
];
const steps = [
  {
    icon: PackageOpen,
    title: "Measure your parcel",
    text: "Enter the outside dimensions of your packed box and its weight. Choose inches and pounds or centimeters and kilograms.",
  },
  {
    icon: SlidersHorizontal,
    title: "Add your costs",
    text: "Enter your carrier’s divisor and rate, then add your product cost, packaging and selling fees.",
  },
  {
    icon: ChartColumnIncreasing,
    title: "Compare your options",
    text: "Check your profit and target price. Save a second box or rate to see which one leaves more money in each order.",
  },
];
const faq = [
  [
    "How is billable weight calculated?",
    "We multiply the three dimensions and divide by the carrier’s dimensional weight divisor. We round both dimensional and actual weight up to whole units, then use the higher value. Some carriers round dimensions first, so enter the measurements your carrier uses.",
  ],
  [
    "What DIM divisor should I use?",
    "Check your shipping contract. The examples use 139 in³/lb or 5,000 cm³/kg. Different carriers, services and rate agreements can use other values.",
  ],
  [
    "Are these live carrier rates?",
    "No. CubicMargin estimates shipping using your base charge plus a rate per billable pound or kilogram. Include applicable surcharges in the base charge and verify the final quote with your carrier.",
  ],
  [
    "What goes into the profit margin?",
    "We subtract the product, packaging, shipping and percentage selling fee from the sale price, then divide the profit by the sale price. Include any shipping you collect in the sale price. Taxes and overhead are excluded unless you add them to your costs.",
  ],
  [
    "Where are my calculations saved?",
    "Guest scenarios stay in this browser until you remove them or clear site data. Export a CSV to keep a copy. On deployments with account sync enabled, sign in to save new scenarios across devices.",
  ],
];
export default function Home() {
  return (
    <div className="bg-white">
      <div className="hero">
        <section className="wrap grid items-center pt-14 pb-9 md:min-h-[530px] md:grid-cols-[53%_47%] md:py-14 lg:min-h-[600px] xl:py-[68px]">
          <div className="relative z-10">
            <span className="kicker rounded-full border border-[#d1dfff] bg-[#eef4ff] px-3 py-1.5 text-[11px] tracking-[.1em]">
              <Box size={15} strokeWidth={2.2} /> Shipping margin calculator
            </span>
            <h1 className="mt-6">
              Know your margin
              <br />
              <span className="text-primary">before you ship.</span>
            </h1>
            <p className="mt-6 max-w-[500px] text-[17px] leading-[1.6] tracking-[-.014em] text-muted-foreground md:pr-5 lg:text-xl">
              See how box size, shipping rates, and selling fees affect your
              profit on every order.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Button
                asChild
                className="h-[52px] gap-3 rounded-[10px] font-semibold shadow-[0_5px_12px_#224fea25] sm:text-base sm:has-[>svg]:px-6"
              >
                <Link href="/calculator">
                  Calculate margin <ArrowRight className="size-5" />
                </Link>
              </Button>
              <Button
                asChild
                variant="outline"
                className="h-[52px] rounded-[10px] font-semibold sm:text-base sm:has-[>svg]:px-5"
              >
                <Link href="#demo">
                  <CirclePlay className="size-5" />
                  Try demo
                </Link>
              </Button>
            </div>
            <div className="mt-5 flex items-center gap-2 text-[13px] text-muted-foreground">
              <Check size={16} className="text-primary" strokeWidth={2.6} />
              Free to use
              <span className="mx-1 size-[3px] rounded-full bg-slate-400" />
              No sign-up required
            </div>
          </div>
          <Parcel />
        </section>
      </div>
      <div className="border-y">
        <div className="wrap grid gap-6 py-8 md:grid-cols-3 md:gap-0 md:divide-x md:py-10">
          {features.map(({ icon: Icon, title, text }) => (
            <div
              key={title}
              className="flex items-center gap-4 md:justify-center md:px-3"
            >
              <span className="grid size-12 shrink-0 place-items-center rounded-xl bg-accent text-primary">
                <Icon size={25} />
              </span>
              <div>
                <h2 className="text-lg tracking-[-.025em]">{title}</h2>
                <p className="sub mt-1">{text}</p>
              </div>
            </div>
          ))}
        </div>
      </div>
      <section className="wrap py-20 md:py-28" id="demo">
        <Demo />
      </section>
      <section className="bg-[#f6f9ff] py-20" id="how">
        <div className="wrap">
          <h2 className="heading">How it works</h2>
          <div className="mt-10 grid gap-9 md:grid-cols-3">
            {steps.map(({ title, text, icon: Icon }, i) => (
              <div key={title}>
                <Icon className="mb-5 text-primary" size={32} />
                <h3 className="text-xl">
                  <span className="mr-2 text-primary">0{i + 1}</span>
                  {title}
                </h3>
                <p className="sub mt-3 max-w-sm text-base">{text}</p>
              </div>
            ))}
          </div>
        </div>
      </section>
      <section
        className="wrap grid gap-8 py-20 md:grid-cols-[2fr_3fr]"
        id="faq"
      >
        <h2 className="heading">
          Frequently asked
          <br />
          questions
        </h2>
        <Accordion type="single" collapsible>
          {faq.map(([q, a]) => (
            <AccordionItem key={q} value={q}>
              <AccordionTrigger className="text-base font-semibold">
                {q}
              </AccordionTrigger>
              <AccordionContent className="sub text-base">{a}</AccordionContent>
            </AccordionItem>
          ))}
        </Accordion>
      </section>
    </div>
  );
}
