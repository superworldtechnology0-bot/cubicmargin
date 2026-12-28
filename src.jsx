import React, { useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Box,
  ArrowRight,
  Check,
  Calculator,
  RotateCcw,
  Plus,
} from "lucide-react";
import "@fontsource-variable/inter";
import Parcel from "./Parcel";
import "./style.css";

const defaults = [16, 12, 10, 6, 139, 1.5, 80, 42];
const labels = [
  "Length (in)",
  "Width (in)",
  "Height (in)",
  "Weight (lb)",
  "DIM divisor",
  "Rate ($/lb)",
  "Sale price ($)",
  "Other costs ($)",
];
const faq = [
  [
    "What is dimensional weight?",
    "Carriers use dimensional weight to price the space a package takes up. Multiply the three outside dimensions in inches, divide by your carrier’s DIM divisor, then round up to the next pound.",
  ],
  [
    "How do you estimate shipping cost?",
    "We multiply the higher of rounded actual and dimensional weight by your rate per pound. Enter a blended rate for your route. Carrier minimums, zones and surcharges can change the final charge.",
  ],
  [
    "How is profit margin calculated?",
    "Subtract shipping and other costs from the sale price, then divide by the sale price. Include product cost, packaging and selling fees in other costs.",
  ],
  [
    "Do you save my order details?",
    "Calculations run in this browser. Refreshing the page restores the example order.",
  ],
];
function App() {
  const [values, set] = useState(defaults);
  const [l, w, h, weight, d, rate, sale, cost] = values.map(Number);
  const valid = values.every(
    (v, i) => v !== "" && v <= 999999 && (i === 5 || i === 7 ? v >= 0 : v > 0),
  );
  const dim = Math.ceil((l * w * h) / d),
    bill = Math.max(dim, Math.ceil(weight)),
    shipping = bill * rate,
    profit = sale - cost - shipping;
  return (
    <>
      <a className="skip" href="#main">
        Skip to content
      </a>
      <header>
        <nav>
          <a href="#" className="logo">
            <Box size={33} strokeWidth={2.5} />
            CubicMargin
          </a>
          <div>
            <a href="#calculator">Calculator</a>
            <a href="#how">How it works</a>
            <a href="#faq">FAQ</a>
          </div>
          <a className="btn dark" href="#calculator">
            Get started <ArrowRight size={17} />
          </a>
        </nav>
      </header>
      <main id="main">
        <section className="hero">
          <article>
            <div className="tag">
              <span /> SHIPPING PROFITABILITY
            </div>
            <h1>
              Know your margin
              <br /> <em>before you ship.</em>
            </h1>
            <p>
              Calculate dimensional weight, estimate shipping costs, and see how
              much profit you keep on every order.
            </p>
            <div className="actions">
              <a className="btn" href="#calculator">
                Calculate margin <ArrowRight size={19} />
              </a>
              <a className="secondary" href="#how">
                How it works
              </a>
            </div>
            <small>
              <Check /> Free to use <Check /> No sign-up required
            </small>
          </article>
          <figure>
            <Parcel values={valid ? values : defaults} />
          </figure>
        </section>
        <section id="calculator">
          <div className="title">
            <Calculator />
            <h2>Margin calculator</h2>
            <button onClick={() => set(defaults)}>
              <RotateCcw size={16} /> Reset
            </button>
          </div>
          <div className="panel">
            <div className="inputs">
              {labels.map((label, i) => (
                <label key={label}>
                  {label}
                  <input
                    type="number"
                    step="any"
                    min={i === 5 || i === 7 ? 0 : 0.001}
                    max="999999"
                    value={values[i]}
                    onChange={(e) =>
                      set(values.map((v, j) => (i === j ? e.target.value : v)))
                    }
                  />
                </label>
              ))}
            </div>
            <aside aria-live="polite">
              {valid ? (
                <>
                  <strong>Profit margin</strong>
                  <b>{((100 * profit) / sale).toFixed(1)}%</b>
                  {Object.entries({
                    "Dimensional weight": dim + " lb",
                    "Billable weight": bill + " lb",
                    "Estimated shipping": "$" + shipping.toFixed(2),
                    "Profit per order": "$" + profit.toFixed(2),
                  }).map(([k, v]) => (
                    <div key={k}>
                      {k}
                      <strong>{v}</strong>
                    </div>
                  ))}
                </>
              ) : (
                "Enter positive values up to 999,999. Rate and other costs can be zero."
              )}
            </aside>
          </div>
        </section>
        <section id="how">
          <h2>How it works</h2>
          <div>
            {["Measure your box", "Check your rate", "Compare your profit"].map(
              (t, i) => (
                <article key={t}>
                  <em>0{i + 1}</em>
                  <h3>{t}</h3>
                  <p>
                    {
                      [
                        "Enter the outside dimensions and actual weight of your packed order.",
                        "Use your carrier’s divisor and rate to estimate the charge for billable weight.",
                        "Add your sale price and remaining costs. Try a smaller box to see what changes.",
                      ][i]
                    }
                  </p>
                </article>
              ),
            )}
          </div>
        </section>
        <section id="faq">
          <h2>Frequently asked questions</h2>
          {faq.map(([q, a]) => (
            <details key={q}>
              <summary>
                {q}
                <Plus />
              </summary>
              <p>{a}</p>
            </details>
          ))}
        </section>
      </main>
      <footer>
        CubicMargin · Estimates in USD<a href="#">Back to top ↑</a>
      </footer>
    </>
  );
}
createRoot(document.getElementById("root")).render(<App />);
