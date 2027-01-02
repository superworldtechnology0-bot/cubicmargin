"use client";
import { ToggleGroup, ToggleGroupItem } from "./ui/toggle-group";
import { Avatar, AvatarFallback } from "./ui/avatar";
import { Tooltip, TooltipTrigger, TooltipContent } from "./ui/tooltip";
import { Calculator, Search } from "lucide-react";
import { Input } from "./ui/input";
import { Card } from "@/components/ui/card";
import { Badge as StatusBadge } from "@/components/ui/badge";
import {
  Table,
  TableHeader,
  TableRow,
  TableHead,
  TableBody,
  TableCell,
} from "@/components/ui/table";
import { Progress } from "@/components/ui/progress";
import { Choice, Option } from "@/components/choice";

import { flash } from "./release";
import { timeLeft } from "@/lib/readiness";
import { Palette } from "./palette";
import { Loading } from "@/components/loading";
import { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  ArrowUpRight,
  FolderOpen,
  Table2,
  LogOut,
  Plus,
  ClipboardCheck,
  Clock,
} from "lucide-react";
import { Button } from "./ui/button";
import { Logo } from "./logo";
import { api, useData, Person, Project, steps, names } from "@/lib/api";
export function Shell({ children }: { children: React.ReactNode }) {
  const path = usePathname(),
    { data, error } = useData<Person>("/me");
  const qa = path.startsWith("/workbench");
  if (error)
    return (
      <p role="alert" className="error">
        {error.message}
      </p>
    );
  if (!data) return <Loading />;
  const client = data.role === "CLIENT_USER";
  if (qa === client)
    return (
      <Card variant="panel" className="wrap-app">
        This workspace requires a different role.{" "}
        <Link className="link" href="/login">
          Switch account
        </Link>
      </Card>
    );
  return (
    <>
      <header className="workspace-nav border-b bg-white">
        <div className="w-[94%] mx-auto between py-4">
          <Logo />
          {qa && <Palette />}
          <div className="side order-3 w-full sm:w-auto sm:order-2 text-sm font-medium gap-6">
            <Link
              aria-current={
                path === "/workbench/templates" ? undefined : "page"
              }
              className="side"
              href={qa ? "/workbench" : "/portal"}
            >
              <FolderOpen size={18} />
              {qa ? "QA Queue" : "My bids"}
            </Link>
            {qa ? (
              <Link
                href="/workbench/templates"
                aria-current={
                  path === "/workbench/templates" ? "page" : undefined
                }
                className="side"
              >
                <Table2 size={17} />
                Templates
              </Link>
            ) : (
              <span className="muted min-w-0">{data.org}</span>
            )}
          </div>
          <div className="side order-2 sm:order-3">
            <div className="hidden lg:block text-right text-sm">
              {data.name}
              <div className="over">{data.role.replaceAll("_", " ")}</div>
            </div>
            <Tooltip>
              <TooltipTrigger asChild>
                <Button variant="outline" size="icon" asChild>
                  <Link
                    href="/tools/slab-change"
                    target="_blank"
                    rel="noopener"
                    aria-label="Open slab calculator in a new tab"
                  >
                    <Calculator />
                  </Link>
                </Button>
              </TooltipTrigger>
              <TooltipContent>Slab change calculator</TooltipContent>
            </Tooltip>
            <Avatar>
              <AvatarFallback className="bg-blue-50 text-primary font-semibold">
                {data.name
                  .split(" ")
                  .slice(0, 2)
                  .map((n) => n[0])}
              </AvatarFallback>
            </Avatar>
            <Button
              variant="ghost"
              size="icon"
              aria-label="Sign out"
              onClick={async () => {
                try {
                  await api("/logout", {});
                  window.location.replace("/login");
                } catch {
                  flash(
                    "Sign-out failed. Check your connection and retry.",
                    true,
                  );
                }
              }}
            >
              <LogOut />
            </Button>
          </div>
        </div>
      </header>
      <main>{children}</main>
    </>
  );
}
export function Badge({ value }: { value: string }) {
  return (
    <StatusBadge
      variant="status"
      title={value}
      className={"status-badge " + (value === "DELIVERED" ? "ok" : "")}
    >
      {names[steps.indexOf(value)] ?? value}
    </StatusBadge>
  );
}
const zones: Record<string, string> = {
  EST: "America/New_York",
  CST: "America/Chicago",
  MST: "America/Denver",
  PST: "America/Los_Angeles",
};
export function Deadline({ p }: { p: Project }) {
  const [now, set] = useState(() => Date.now());
  useEffect(() => {
    const id = setInterval(() => set(Date.now()), 30000);
    return () => clearInterval(id);
  }, []);
  const { urgent, label } = timeLeft(p.due, now);
  return (
    <div
      className={"whitespace-nowrap mono " + (urgent ? "text-amber-700" : "")}
    >
      <time className="text-xs">
        {new Date(p.due).toLocaleString("en-US", {
          timeZone: zones[p.zone],
          month: "short",
          day: "numeric",
          hour: "numeric",
          minute: "2-digit",
          timeZoneName: "short",
        })}
      </time>
      {p.status !== "DELIVERED" && (
        <div className="side text-xs mono mt-1">
          <Clock size={13} />
          {label}
        </div>
      )}
    </div>
  );
}
export function Dashboard({ qa = false }: { qa?: boolean }) {
  const { data, error } = useData<Project[]>("/projects", true),
    [filter, choose] = useState("all");
  const [term, search] = useState("");
  const activeCount = data?.filter((p) => p.status !== "DELIVERED").length ?? 0;
  const [group, setGroup] = useState("any");
  const rows = data?.filter(
    (p) =>
      (group === "any" || (p.status === "DELIVERED") === (group === "ready")) &&
      (filter === "all" || p.status === filter) &&
      [p.title, p.location, p.gc, p.engineer]
        .join(" ")
        .toLowerCase()
        .includes(term.trim().toLowerCase()),
  );
  const route = qa ? "/workbench" : "/portal";
  return (
    <div className="wrap-app">
      <div className="between mb-8 board-heading">
        <div>
          <div className="eyebrow mb-2">
            {qa
              ? "Civil engineering · Division 03"
              : "Client portal · Commercial concrete"}
          </div>
          <h1>{qa ? "QA work queue" : "Commercial bids"}</h1>
        </div>
        <div className="side flex-wrap">
          <div className="relative max-sm:w-full">
            <Search
              className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-500"
              size={16}
              aria-hidden
            />
            <Input
              aria-label="Search bids"
              type="search"
              className="pl-9 w-56 max-sm:w-full"
              placeholder="Project, location, or GC…"
              value={term}
              onChange={(e) => search(e.target.value)}
            />
          </div>
          <Choice
            aria-label="Filter by status"
            className="w-auto!"
            value={filter}
            onValueChange={(value) => {
              choose(value);
              setGroup("any");
            }}
          >
            <Option value="all">All statuses</Option>
            {steps.map((s, i) => (
              <Option key={s} value={s}>
                {names[i]}
              </Option>
            ))}
          </Choice>
          {!qa && (
            <Button asChild>
              <Link href="/portal/new">
                <Plus />
                New Bid Package
              </Link>
            </Button>
          )}
        </div>
      </div>
      {data && (
        <div className="queue-filters">
          <ToggleGroup
            type="single"
            value={group}
            onValueChange={(v) => {
              if (v) {
                setGroup(v);
                choose("all");
              }
            }}
            aria-label="Bid groups"
          >
            <ToggleGroupItem value="any">
              All bids <code>{data.length}</code>
            </ToggleGroupItem>
            <ToggleGroupItem value="active">
              Open <code>{activeCount}</code>
            </ToggleGroupItem>
            <ToggleGroupItem value="ready">
              Delivered <code>{data.length - activeCount}</code>
            </ToggleGroupItem>
          </ToggleGroup>
          <span className="muted hidden md:block" aria-live="polite">
            {rows?.length} {rows?.length === 1 ? "bid" : "bids"} in view
          </span>
        </div>
      )}
      {error ? (
        <p className="error">{error.message}</p>
      ) : !rows ? (
        <Loading kind="rows" label="Loading bids…" />
      ) : !rows.length ? (
        <Card variant="panel" className="stack justify-items-start">
          <p>
            {term ? "No matching bids." : "No bids in this view."}{" "}
            {qa || term
              ? "Clear the filter or check back after intake."
              : "Start a new bid package to send your drawings for review."}
          </p>
          {(filter !== "all" || term || group !== "any") && (
            <Button
              variant="ghost"
              size="plain"
              type="button"
              className="link"
              onClick={() => {
                choose("all");
                setGroup("any");
                search("");
              }}
            >
              Show all bids
            </Button>
          )}
        </Card>
      ) : (
        <div className="table-scroll bid-table">
          <Table>
            <TableHeader className="max-lg:hidden">
              <TableRow>
                <TableHead>Project</TableHead>
                <TableHead>Bid deadline</TableHead>
                <TableHead>Status</TableHead>
                <TableHead>
                  {qa ? "Assigned QA engineer" : "Civil QA"}
                </TableHead>
                {qa && <TableHead>AI indexing</TableHead>}
                <TableHead>Details</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody className="max-lg:grid">
              {rows.map((p) => (
                <TableRow
                  key={p.id}
                  className="hover:bg-slate-50 max-lg:grid max-lg:gap-3 max-lg:p-5 max-lg:border-b max-lg:[&>td]:border-none max-lg:[&>td]:p-0"
                >
                  <TableCell>
                    <Link
                      className="font-semibold text-base hover:text-primary"
                      href={route + "/projects/" + p.id}
                    >
                      {p.title}
                    </Link>
                    <div className="muted">
                      {qa ? p.org + " · " : ""}
                      {p.location}
                    </div>
                  </TableCell>
                  <TableCell>
                    <Deadline p={p} />
                  </TableCell>
                  <TableCell>
                    <Badge value={p.status} />
                  </TableCell>
                  <TableCell>
                    <span className="side font-sans">
                      <ClipboardCheck size={16} className="text-primary" />
                      {p.engineer}
                    </span>
                  </TableCell>
                  {qa && (
                    <TableCell>
                      <Progress
                        aria-label="AI progress"
                        className="inline-block align-middle w-16 mr-2 h-2"
                        value={p.progress}
                        max={100}
                      />
                      {p.progress}%
                    </TableCell>
                  )}
                  <TableCell>
                    <Link
                      className="link font-sans"
                      href={route + "/projects/" + p.id}
                    >
                      Open <ArrowUpRight size={16} />
                    </Link>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      )}
    </div>
  );
}
