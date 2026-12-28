"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";
import { ArrowUpRight, Menu, X, UserRound } from "lucide-react";
import { Button } from "./ui/button";
import { useWorkspace } from "./workspace";

const links = [
  ["Calculator", "/calculator"],
  ["Saved scenarios", "/saved"],
  ["Compare", "/compare"],
  ["How it works", "/#how"],
];
export function Header() {
  const [open, toggle] = useState(false);
  const path = usePathname(),
    { user, enabled } = useWorkspace();
  return (
    <header className="relative z-20 border-b bg-white">
      <div className="wrap row h-[72px] md:h-[82px]">
        <Link
          onClick={() => toggle(false)}
          href="/"
          className="flex items-center gap-2 text-[21px] font-[760] tracking-[-.055em] md:text-[25px]"
        >
          <img src="/icon.svg" width="32" height="34" alt="" />
          CubicMargin
        </Link>
        <nav
          aria-label="Main"
          className={`${open ? "flex" : "hidden"} absolute inset-x-0 top-full flex-col gap-5 border-y bg-white px-[5%] py-6 text-[15px] font-medium shadow-lg lg:static lg:flex lg:flex-row lg:gap-7 lg:border-none lg:p-0 lg:shadow-none xl:gap-9`}
        >
          {links.map(([label, href]) => (
            <Link
              key={href}
              onClick={() => toggle(false)}
              href={href}
              aria-current={path === href ? "page" : undefined}
              className="text-[#384661] hover:text-primary aria-[current=page]:text-primary"
            >
              {label}
            </Link>
          ))}
          <Link
            href="/#faq"
            onClick={() => toggle(false)}
            className="lg:hidden"
          >
            FAQ
          </Link>
          <Link
            href="/account"
            onClick={() => toggle(false)}
            className="lg:hidden"
          >
            {user ? "Account" : enabled ? "Sign in" : "Storage settings"}
          </Link>
        </nav>
        <div className="flex items-center gap-3">
          <Button asChild variant="ghost" className="hidden lg:inline-flex">
            <Link href="/account">
              <UserRound />
              {user ? "Account" : enabled ? "Sign in" : "Guest"}
            </Link>
          </Button>
          <Button
            asChild
            className="hidden h-11 rounded-[9px] px-5 font-semibold sm:inline-flex"
          >
            <Link
              onClick={() => toggle(false)}
              href={path === "/calculator" ? "/saved" : "/calculator"}
            >
              {path === "/calculator"
                ? "View saved"
                : path === "/"
                  ? "Get started"
                  : "Calculator"}
              <ArrowUpRight />
            </Link>
          </Button>
          <Button
            size="icon"
            variant="ghost"
            className="lg:hidden"
            onClick={() => toggle(!open)}
            aria-expanded={open}
            aria-label="Navigation menu"
          >
            {open ? <X /> : <Menu />}
          </Button>
        </div>
      </div>
    </header>
  );
}
