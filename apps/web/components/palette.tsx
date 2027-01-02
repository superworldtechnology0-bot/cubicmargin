"use client";
import { Kbd } from "@/components/ui/kbd";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";

import { newestProject } from "@/lib/revision";
import { useRouter, usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Search } from "lucide-react";
import { api, Project } from "@/lib/api";
import {
  Dialog,
  DialogContent,
  DialogTitle,
  DialogDescription,
} from "./ui/dialog";
export function Palette() {
  const [open, set] = useState(false),
    [q, input] = useState(""),
    [index, choose] = useState(0);
  const path = usePathname(),
    router = useRouter();
  const { data: projects } = useQuery({
    queryKey: ["/projects"],
    queryFn: () => api<Project[]>("/projects"),
    enabled: open,
  });
  const project = path.startsWith("/workbench/projects/")
    ? path.slice("/workbench".length)
    : "";
  const { data: p } = useQuery({
    queryKey: [project],
    structuralSharing: newestProject,
    queryFn: () => api<Project>(project),
    enabled: !!project && open,
  });
  useEffect(() => {
    function toggle(e: KeyboardEvent) {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        set((x) => !x);
        input("");
        choose(0);
      }
    }
    window.addEventListener("keydown", toggle);
    return () => window.removeEventListener("keydown", toggle);
  }, []);
  function jump(tab: string, source?: { file: string; page: number }) {
    window.dispatchEvent(
      new CustomEvent("cm:jump", { detail: { tab, source } }),
    );
  }
  const items = [
    ...(p?.sheets || []).map((s) => ({
      title: s.number + " · " + s.title,
      kind: "Sheet",
      go: () => jump("Sheets", s),
    })),
    ...(p?.risks || []).flatMap((r) =>
      r.citations.map((c) => ({
        title: c.section + " · p. " + c.page + " · " + r.title,
        kind: "Citation",
        go: () => jump("Margin Shield", c),
      })),
    ),
    ...(project
      ? [
          "Sheets",
          "Margin Shield",
          "Schedules",
          "Bluebeam & Excel",
          "QA Sign-Off",
        ]
      : []
    ).map((title) => ({ title, kind: "Tab", go: () => jump(title) })),
    ...(projects || []).map((x) => ({
      title: x.title + " · " + x.org,
      kind: "Project",
      go: () => router.push("/workbench/projects/" + x.id),
    })),
    { title: "QA queue", kind: "Page", go: () => router.push("/workbench") },
    {
      title: "Excel templates",
      kind: "Page",
      go: () => router.push("/workbench/templates"),
    },
  ].filter((x) => x.title.toLowerCase().includes(q.trim().toLowerCase()));
  function run(i: number) {
    if (items[i]) {
      set(false);
      items[i].go();
    }
  }
  return (
    <Dialog open={open} onOpenChange={set}>
      <Button
        variant="ghost"
        size="plain"
        className="side text-slate-600 text-xs"
        type="button"
        onClick={() => {
          set(true);
          choose(0);
          input("");
        }}
        aria-label="Open command palette"
      >
        <Search size={16} />
        <Kbd>⌘ K</Kbd>
      </Button>
      <DialogContent>
        <DialogTitle>Jump to</DialogTitle>
        <DialogDescription>
          Search projects and pages, or locate a sheet, citation or tab in this
          bid.
        </DialogDescription>
        <Input
          autoFocus
          placeholder="Search projects, sheets or CSI…"
          aria-label="Search workbench"
          value={q}
          onChange={(e) => {
            input(e.target.value);
            choose(0);
          }}
          onKeyDown={(e) => {
            if (e.key === "Enter") {
              e.preventDefault();
              run(index);
            }
            if (e.key === "ArrowDown" || e.key === "ArrowUp") {
              e.preventDefault();
              const i = Math.min(
                items.length - 1,
                Math.max(0, index + (e.key === "ArrowDown" ? 1 : -1)),
              );
              choose(Math.max(i, 0));
              document
                .getElementById("jump-" + i)
                ?.scrollIntoView({ block: "nearest" });
            }
          }}
        />
        <div className="grid overflow-auto max-h-[44vh]">
          {!items.length && (
            <p className="muted">No results. Try another reference.</p>
          )}
          {items.map((x, i) => (
            <Button
              variant="ghost"
              size="plain"
              type="button"
              id={"jump-" + i}
              key={i}
              className={
                "text-left p-3 rounded-lg text-sm hover:bg-slate-100 " +
                (i === index ? "bg-blue-50 text-primary" : "")
              }
              onClick={() => run(i)}
            >
              <span className="over mr-3">{x.kind}</span>
              <span
                className={["Sheet", "Citation"].includes(x.kind) ? "mono" : ""}
              >
                {x.title}
              </span>
            </Button>
          ))}
        </div>
      </DialogContent>
    </Dialog>
  );
}
