"use client";
import { Choice, Option } from "@/components/choice";

import { useEffect, useRef, useState } from "react";
import {
  Minus,
  Plus,
  ChevronLeft,
  ChevronRight,
  ExternalLink,
} from "lucide-react";
import { fileUrl, Project } from "@/lib/api";
import { Button } from "./ui/button";
export type Position = { file: string; page: number };
export function Viewer({
  p,
  at,
  jump,
}: {
  p: Project;
  at: Position;
  jump: (v: Position) => void;
}) {
  const canvas = useRef<HTMLCanvasElement>(null),
    holder = useRef<HTMLDivElement>(null);
  const [width, resize] = useState(0);
  useEffect(() => {
    const node = holder.current;
    if (!node) return;
    const observer = new ResizeObserver(() => resize(node.clientWidth));
    observer.observe(node);
    return () => observer.disconnect();
  }, []);
  const [count, setCount] = useState(0),
    [zoom, setZoom] = useState(1),
    [issue, warn] = useState("");
  const url = fileUrl(p.id, at.file);
  const [documentTask, setDocumentTask] = useState<{
    url: string;
    doc: import("pdfjs-dist").PDFDocumentProxy;
  }>();
  useEffect(() => {
    let disposed = false;
    const controller = new AbortController();
    let task: import("pdfjs-dist").PDFDocumentLoadingTask | undefined;
    async function load() {
      const moduleUrl = "/pdfjs/pdf.min.mjs";
      const pdfjs: typeof import("pdfjs-dist") = await import(
        /* webpackIgnore: true */ moduleUrl
      );
      if (disposed) return;
      pdfjs.GlobalWorkerOptions.workerSrc = "/pdfjs/pdf.worker.min.mjs";
      if (p.direct)
        task = pdfjs.getDocument({
          url,
          withCredentials: false,
          disableAutoFetch: true,
          disableStream: true,
        });
      else {
        const response = await fetch(url, {
          signal: controller.signal,
          cache: "no-store",
        });
        if (!response.ok) throw Error("PDF unavailable");
        const data = await response.arrayBuffer();
        if (disposed) return;
        task = pdfjs.getDocument({ data });
      }
      const doc = await task.promise;
      if (!disposed) {
        setDocumentTask({ url, doc });
        warn("");
      }
    }
    load().catch(() => {
      if (!disposed)
        warn("Unable to load the source PDF. Try opening it directly.");
    });
    return () => {
      disposed = true;
      controller.abort();
      if (task) void task.destroy().catch(() => {});
    };
  }, [url, p.direct]);
  useEffect(() => {
    if (!width || documentTask?.url !== url) return;
    const doc = documentTask.doc;
    let disposed = false,
      cleanup = () => {};
    async function render() {
      setCount(doc.numPages);
      const page = await doc.getPage(at.page);
      if (disposed || !canvas.current || !holder.current) return;
      const el = canvas.current,
        container = holder.current,
        w = container.clientWidth - 28;
      const viewport = page.getViewport({
        scale: ((zoom * w) / page.getViewport({ scale: 1 }).width) * 2,
      });
      el.width = viewport.width;
      el.height = viewport.height;
      el.style.width = viewport.width / 2 + "px";
      el.style.height = viewport.height / 2 + "px";
      const job = page.render({ canvas: el, viewport });
      cleanup = () => {
        job.cancel();
      };
      await job.promise;
      if (!disposed) {
        warn("");
        container.scrollTo(0, 0);
      }
    }
    render().catch(() => {
      if (!disposed) warn("Unable to display this page. Open the source PDF.");
    });
    return () => {
      disposed = true;
      cleanup();
    };
  }, [url, at.page, zoom, width, documentTask]);
  return (
    <div className="bg-slate-100 min-w-0 rounded-xl border overflow-hidden">
      <div className="bg-white/80 backdrop-blur-xl border-b p-3 grid gap-2">
        <div className="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-3">
          <Choice
            aria-label="Source document"
            value={at.file}
            onValueChange={(value) => jump({ file: value, page: 1 })}
          >
            {p.docs.map((d) => (
              <Option value={d.id} key={d.id}>
                {d.kind.toUpperCase()} · {d.name}
              </Option>
            ))}
          </Choice>
          <a
            href={url + "#page=" + at.page}
            target="_blank"
            rel="noreferrer"
            aria-label="Open source PDF"
          >
            <ExternalLink size={18} />
          </a>
        </div>
        <div className="between">
          <div className="side gap-0">
            <Button
              variant="ghost"
              size="icon-sm"
              aria-label="Previous page"
              disabled={at.page <= 1}
              onClick={() => jump({ ...at, page: at.page - 1 })}
            >
              <ChevronLeft />
            </Button>
            <code className="text-xs" aria-live="polite">
              p. {at.page} / {count || "…"}
            </code>
            <Button
              variant="ghost"
              size="icon-sm"
              aria-label="Next page"
              disabled={at.page >= count}
              onClick={() => jump({ ...at, page: at.page + 1 })}
            >
              <ChevronRight />
            </Button>
          </div>
          <div className="side">
            <Button
              size="icon-sm"
              variant="outline"
              disabled={zoom <= 0.5}
              onClick={() => setZoom(zoom - 0.25)}
              aria-label="Zoom out"
            >
              <Minus />
            </Button>
            <code className="text-xs">{zoom * 100}%</code>
            <Button
              size="icon-sm"
              variant="outline"
              disabled={zoom >= 3}
              onClick={() => setZoom(zoom + 0.25)}
              aria-label="Zoom in"
            >
              <Plus />
            </Button>
          </div>
        </div>
      </div>
      <div
        ref={holder}
        className="overflow-auto h-[40vh] lg:h-[calc(100vh-340px)] lg:min-h-96 p-3"
      >
        {issue && <p className="error">{issue}</p>}
        {!issue && documentTask?.url !== url && (
          <div
            className="bg-white h-full border rounded p-6 grid gap-5 content-start motion-safe:animate-pulse"
            role="status"
          >
            <span className="sr-only">Opening PDF…</span>
            <div className="h-6 bg-slate-100 w-3/5" />
            <div className="border-2 border-slate-100 h-48" />
            <div className="h-4 bg-slate-100 w-2/3" />
          </div>
        )}
        <canvas
          key={url}
          hidden={documentTask?.url !== url}
          ref={canvas}
          aria-label="Source PDF page"
          className="shadow-sm mx-auto bg-white"
        />
      </div>
    </div>
  );
}
