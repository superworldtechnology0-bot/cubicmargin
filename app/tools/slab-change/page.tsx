import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { SlabLab } from "@/components/slab-lab";
import { Logo } from "@/components/logo";
import { Button } from "@/components/ui/button";
export const metadata = {
  title: "Slab change calculator · CubicMargin",
  description:
    "Compare original and revised slab thicknesses in inches, calculate the concrete change in cubic yards, and download your comparison as CSV.",
};
export default function Calculator() {
  return (
    <main className="lab-page">
      <header className="between">
        <Logo />
        <Link className="link" href="/login">
          Client Portal <ArrowRight size={16} />
        </Link>
      </header>
      <SlabLab standalone />
      <div className="between mt-8">
        <Link className="link" href="/#shield">
          See the sample risk log
        </Link>
        <Button asChild className="rounded-full">
          <Link href="/shadow-audit">
            Request an audit <ArrowRight />
          </Link>
        </Button>
      </div>
    </main>
  );
}
