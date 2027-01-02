"use client";
import Image from "next/image";
import { Card } from "@/components/ui/card";
import { Label } from "@/components/ui/label";
import { Input } from "@/components/ui/input";

import { Loading } from "@/components/loading";
import { useState } from "react";
import { ArrowRight, Building2, HardHat, ShieldCheck } from "lucide-react";
import { temporary, api, useData, Person, message } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Logo } from "@/components/logo";
export default function Login() {
  const { data, error } = useData<{
    demo: boolean;
    organization?: boolean;
    choices: Record<string, Person>;
  }>("/accounts");
  const [issue, say] = useState(""),
    [busy, set] = useState(false);
  async function login(account: string, password = "", organization = "") {
    set(true);
    try {
      const person = await api<Person>("/login", {
        account,
        password,
        organization,
      });
      window.location.assign(
        person.role === "CLIENT_USER" ? "/portal" : "/workbench",
      );
    } catch (e) {
      say(message(e));
      set(false);
    }
  }
  return (
    <main className="entry">
      <aside className="entry-drawing">
        <Logo />
        <div className="entry-figure">
          {["base", "dock", "frame"].map((k) => (
            <Image
              alt=""
              key={k}
              src={"/model/" + k + ".svg"}
              fill
              unoptimized
            />
          ))}
        </div>
        <div className="entry-caption">
          <span>Division 03</span>
          <span>Concrete takeoffs &amp; spec audits</span>
        </div>
      </aside>
      <section className="grid place-items-center py-12">
        <div className="w-[90%] max-w-[470px]">
          <div className="mb-8 flex justify-center lg:hidden">
            <Logo />
          </div>
          <Card variant="panel" className="grid gap-5 md:p-8">
            <div>
              <div className="eyebrow mb-2">
                Commercial concrete · Division 03
              </div>
              <h1 className="text-3xl">Sign in to CubicMargin</h1>
            </div>
            {!data ? (
              (error?.message ?? (
                <Loading kind="form" label="Loading sign-in…" />
              ))
            ) : data.demo ? (
              <>
                <p className="muted">
                  Choose a demo account. Use synthetic bid documents only.{" "}
                  {temporary &&
                    "Training sessions last up to 12 hours. Sample data can expire earlier."}
                </p>
                {Object.entries(data.choices).map(([id, u]) => (
                  <Button
                    key={id}
                    variant="outline"
                    disabled={busy}
                    onClick={() => login(id)}
                    className="h-auto justify-start text-left py-4 gap-3 whitespace-normal"
                  >
                    {id === "admin" ? (
                      <ShieldCheck className="size-6 text-primary" />
                    ) : id === "engineer" ? (
                      <HardHat className="size-6 text-primary" />
                    ) : (
                      <Building2 className="size-6 text-primary" />
                    )}
                    <span className="flex-1">
                      {id === "admin"
                        ? "Admin"
                        : id === "engineer"
                          ? "Senior Civil QA Engineer"
                          : u.org}
                      <span className="block muted text-xs">
                        {u.name} · {u.role.replaceAll("_", " ")}
                      </span>
                    </span>
                    <ArrowRight />
                  </Button>
                ))}
              </>
            ) : (
              <form
                className="stack"
                onSubmit={(e) => {
                  e.preventDefault();
                  const f = new FormData(e.currentTarget);
                  login(
                    String(f.get("account")),
                    String(f.get("password")),
                    String(f.get("organization") || ""),
                  );
                }}
              >
                {data.organization && (
                  <Label nested>
                    Organization
                    <Input
                      name="organization"
                      placeholder="Company workspace ID"
                      autoComplete="organization"
                      required
                    />
                  </Label>
                )}
                <Label nested>
                  {data.organization ? "Work email" : "Account"}
                  <Input name="account" autoComplete="username" required />
                </Label>
                <Label nested>
                  Password
                  <Input
                    type="password"
                    name="password"
                    autoComplete="current-password"
                    required
                  />
                </Label>
                <Button disabled={busy}>Sign in</Button>
              </form>
            )}
            {issue && (
              <p role="alert" className="error">
                {issue}
              </p>
            )}
          </Card>
        </div>
      </section>
    </main>
  );
}
