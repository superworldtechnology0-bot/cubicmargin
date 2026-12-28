"use client";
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
  useEffect(() => {
    if (!width) return;
    let disposed = false,
      cleanup = () => {};
    async function render() {
      const moduleUrl = "/pdfjs/pdf.min.mjs";
      const pdfjs: typeof import("pdfjs-dist") = await import(
        /* webpackIgnore: true */ moduleUrl
      );
      if (disposed) return;
      pdfjs.GlobalWorkerOptions.workerSrc = "/pdfjs/pdf.worker.min.mjs";
      const task = pdfjs.getDocument({ url, withCredentials: false });
      cleanup = () => {
        void task.destroy();
      };
      const doc = await task.promise;
      if (disposed) return;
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
        void task.destroy();
      };
      await job.promise;
      if (!disposed) {
        warn("");
        container.scrollTo(0, 0);
      }
    }
    render().catch((e) => {
      if (!disposed) console.error(e);
      if (!disposed) warn("Unable to display this page. Open the source PDF.");
    });
    return () => {
      disposed = true;
      cleanup();
    };
  }, [url, at.page, zoom, width]);
  return (
    <div className="bg-slate-100 min-w-0 rounded-xl border overflow-hidden">
      <div className="bg-white border-b p-3 grid gap-2">
        <div className="side">
          <select
            aria-label="Source document"
            value={at.file}
            onChange={(e) => jump({ file: e.target.value, page: 1 })}
          >
            {p.docs.map((d) => (
              <option value={d.id} key={d.id}>
                {d.kind.toUpperCase()} · {d.name}
              </option>
            ))}
          </select>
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
        <canvas
          ref={canvas}
          aria-label="Source PDF page"
          className="shadow-sm mx-auto bg-white"
        />
      </div>
    </div>
  );
}
