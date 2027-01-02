import { newestProject } from "./revision";
import { useQuery } from "@tanstack/react-query";
export type Person = {
  direct?: boolean;
  role: string;
  name: string;
  org: string;
};
export type Template = {
  org: string;
  name: string;
  id: string;
  mapping: Record<string, string>;
};
export type Source = { name: string; id: string; kind: string };
export type Citation = {
  file: string;
  page: number;
  quote: string;
  section: string;
};
export type Risk = {
  impact?: string;
  description?: string;
  id: string;
  title: string;
  category: string;
  rfi: string;
  qualification?: string;
  severity: string;
  citations: Citation[];
  state: string;
  verified: boolean;
};
export type Sheet = {
  id?: string;
  note?: string;
  vertical?: string;
  file: string;
  page: number;
  title: string;
  number: string;
  scale: string;
  type: string;
  block: string;
  split: string;
  relevant: boolean;
  calibrated: boolean;
};
export type Schedule = {
  verified?: boolean;
  sheet_id?: string;
  file: string;
  page: number;
  mark: string;
  shape: string;
  length: string;
  width: string;
  depth: string;
  rebar: string;
  crop: string;
};
export type Project = {
  readiness?: {
    sheets: number;
    calibrated: number;
    grounded: number;
    citations: number;
    critical: number;
    checks: number;
    measured: boolean;
  };
  impacts?: {
    id: string;
    name: string;
    changes: { before: string; after: string; ref: string; page: number }[];
    delta?: string[];
  }[];
  awaiting_nda?: boolean;
  share_until?: string;
  id: string;
  title: string;
  org: string;
  location: string;
  gc: string;
  due: string;
  zone: string;
  status: string;
  progress: number;
  engineer: string;
  template: string;
  notes: string;
  revision: number;
  docs: Source[];
  risks: Risk[];
  sheets: Sheet[];
  schedules: Schedule[];
  signer: string;
  grid: string;
  signed: string;
  export?: string;
  marked?: string;
  formula: boolean;
  roll?: {
    source?: string;
    kpi: string[];
    warnings: string[];
    totals: Record<string, string>;
    rows: string[][];
  };
  lap?: string;
  waste?: string;
  error?: string;
  direct?: boolean;
};
export type Tools = { direct?: boolean; clients: string[]; checks: string[] };
export const steps = [
  "INTAKE",
  "PROCESSING_AI",
  "AI_READY_FOR_QA",
  "IN_QA_MEASUREMENT",
  "QA_VERIFICATION",
  "DELIVERED",
];
export const names = [
  "Intake",
  "AI processing",
  "Ready for QA",
  "Measurement",
  "QA verification",
  "Delivered",
];
export const temporary = process.env.NEXT_PUBLIC_CM_DEMO === "1";
export const endpoint = (path: string) =>
  temporary ? "/api/demo?route=" + encodeURIComponent(path) : "/service" + path;
export const fileUrl = (id: string, key: string) =>
  endpoint("/projects/" + id + "/file/" + key);
export async function api<T>(path: string, body?: unknown): Promise<T> {
  const request = () =>
    fetch(
      endpoint(path),
      body === undefined
        ? { cache: "no-store" }
        : body instanceof FormData
          ? { method: "POST", body }
          : {
              method: "POST",
              body: JSON.stringify(body),
              headers: { "Content-Type": "application/json" },
            },
    );
  let response = await request();
  // A concurrent request can reach a different temporary function instance.
  // The demo rejects it before any changes. Only retry those explicit rejections.
  if (temporary && path !== "/login") {
    for (const delay of [250, 500, 1000]) {
      if (response.status !== 401) break;
      await new Promise((resolve) => setTimeout(resolve, delay));
      response = await request();
    }
  }
  if (response.status === 401 && path != "/login")
    window.location.replace("/login");
  const data = await response.json().catch(() => null);
  if (!response.ok || !data)
    throw Error(
      typeof data?.detail === "string"
        ? data.detail
        : "Request failed. Check the file and try again.",
    );
  return data;
}
export function useData<T>(path: string, poll = false) {
  return useQuery<T>({
    queryKey: [path],
    structuralSharing: path.startsWith("/projects/")
      ? newestProject
      : undefined,
    queryFn: () => api<T>(path),
    staleTime: path === "/me" || path === "/tools" ? 60_000 : 0,
    refetchInterval: poll
      ? (q) => {
          const status = (q.state.data as { status?: string } | undefined)
            ?.status;
          return status === "INTAKE" || status === "PROCESSING_AI"
            ? 2000
            : 10000;
        }
      : false,
  });
}
export const message = (e: unknown) =>
  e instanceof Error ? e.message : "Please retry";
