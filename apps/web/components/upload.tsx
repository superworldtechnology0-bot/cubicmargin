"use client";
import { api, temporary, endpoint } from "@/lib/api";

import { Progress as ProgressBar } from "./ui/progress";
export type Grant = {
  file_id: string;
  url: string;
  headers: Record<string, string>;
};
export type Progress = {
  name: string;
  percent: number;
  checking: boolean;
} | null;
type Report = (value: Progress) => void;
export async function sendFile(
  file: File,
  grant: Omit<Grant, "file_id">,
  report: Report,
) {
  await new Promise<void>((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("PUT", grant.url);
    for (const [k, v] of Object.entries(grant.headers))
      xhr.setRequestHeader(k, v);
    xhr.upload.onprogress = (event) =>
      report({
        name: file.name,
        percent: Math.min(100, Math.floor((100 * event.loaded) / file.size)),
        checking: false,
      });
    xhr.timeout = 900000;
    xhr.onerror =
      xhr.ontimeout =
      xhr.onabort =
        () =>
          reject(Error("Upload interrupted. Check your connection and retry."));
    xhr.onload = () =>
      xhr.status >= 200 && xhr.status < 300
        ? resolve()
        : reject(Error("Storage did not accept the file. Try a fresh upload."));
    xhr.send(file);
  });
}
export async function upload(
  file: File,
  category: string,
  report: Report,
  project?: string,
  revision_label = "",
) {
  if (file.size <= 0 || file.size > 500 * 1024 * 1024)
    throw Error("Upload a file between 1 byte and 500 MB.");
  const base = project ? "/projects/" + project + "/files" : "/templates";
  report({ name: file.name, percent: 0, checking: false });
  try {
    const grant = await api<Grant>(base + "/presign-upload", {
      filename: file.name,
      revision_label,
      category,
      size: file.size,
    });
    await sendFile(file, grant, report);
    report({ name: file.name, percent: 100, checking: true });
    const confirmation = project
      ? await api<{ revision: number }>(
          base + "/" + grant.file_id + "/confirm",
          {},
        )
      : undefined;
    return { file_id: grant.file_id, revision: confirmation?.revision };
  } finally {
    report(null);
  }
}
export function Meter({ value }: { value: Progress }) {
  if (!value) return null;
  return (
    <div className="note grid gap-2 min-w-0" role="status">
      <div className="between">
        <span className="break-all">{value.name}</span>
        <code>{value.checking ? "Verifying…" : value.percent + "%"}</code>
      </div>
      <ProgressBar
        aria-label="Upload progress"
        className="w-full accent-blue-700 h-2"
        max={100}
        value={value.percent}
      />
    </div>
  );
}
export async function startBid(
  form: FormData,
  report: Report,
  track: { current: { id: string; next: number; key: string } | null },
) {
  const fields = Object.fromEntries(
    [...form].filter((entry) => typeof entry[1] === "string"),
  );
  const groups = {
    drawings: "DRAWINGS",
    specs: "SPEC_BOOK",
    addenda: "ADDENDUM",
  };
  const files = Object.entries(groups).flatMap(([key, cat]) =>
    form
      .getAll(key)
      .filter((f): f is File => f instanceof File && !!f.name)
      .map((file) => ({ file, cat })),
  );
  if (
    files.length > 100 ||
    files.some(
      ({ file }) =>
        !file.name.toLowerCase().endsWith(".pdf") ||
        !file.size ||
        file.size > 500 * 1024 * 1024,
    )
  )
    throw Error("Use up to 100 unlocked PDFs, each no larger than 500 MB.");
  const key = JSON.stringify([
    fields,
    files.map(({ file, cat }) => [
      file.name,
      file.size,
      file.lastModified,
      cat,
    ]),
  ]);
  if (track.current?.key !== key) {
    const { id } = await api<{ id: string }>("/projects", {
      ...fields,
      expected_files: files.length,
    });
    track.current = { id, next: 0, key };
  }
  const state = track.current;
  for (; state.next < files.length; state.next++) {
    const { file, cat } = files[state.next];
    await upload(file, cat, report, state.id);
  }
  return state;
}

// The training adapter accepts a single multipart request. Production PUTs use
// upload() above and never send the file body through the Next.js process.
export async function trainingUpload<T>(
  path: string,
  form: FormData,
  report: Report,
): Promise<T> {
  const files = [...form.values()].filter(
    (f): f is File => f instanceof File && f.size > 0,
  );
  if (temporary && files.reduce((sum, f) => sum + f.size, 0) > 4 * 1024 * 1024)
    throw Error("Use synthetic files totaling up to 4 MB in the demo.");
  const name = files.length === 1 ? files[0].name : "Bid documents";
  report({ name, percent: 0, checking: false });
  try {
    return await new Promise<T>((resolve, reject) => {
      const xhr = new XMLHttpRequest();
      xhr.open("POST", endpoint(path));
      xhr.responseType = "json";
      xhr.timeout = 180000;
      xhr.upload.onprogress = (e) => {
        if (e.lengthComputable)
          report({
            name,
            percent: Math.round((100 * e.loaded) / e.total),
            checking: false,
          });
      };
      xhr.upload.onload = () => report({ name, percent: 100, checking: true });
      xhr.onerror =
        xhr.onabort =
        xhr.ontimeout =
          () =>
            reject(
              Error("Upload interrupted. Check your connection and retry."),
            );
      xhr.onload = () => {
        if (xhr.status >= 200 && xhr.status < 300 && xhr.response)
          resolve(xhr.response);
        else
          reject(
            Error(
              typeof xhr.response?.detail === "string"
                ? xhr.response.detail
                : "Upload failed. Check the files and try again.",
            ),
          );
      };
      xhr.send(form);
    });
  } finally {
    report(null);
  }
}
