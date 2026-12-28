import { Suspense } from "react";
import Calculator from "./calculator";
export const metadata = { title: "Margin calculator" };
export default function Page() {
  return (
    <div className="wrap py-10">
      <Suspense fallback={<p>Loading calculator…</p>}>
        <Calculator />
      </Suspense>
    </div>
  );
}
