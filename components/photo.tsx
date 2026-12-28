"use client";
import { useEffect, useState } from "react";
import { Package } from "lucide-react";
import { readPhoto, useWorkspace } from "./workspace";
export function Thumbnail({
  id,
  image,
  photo,
}: {
  id: string;
  image?: string;
  photo: boolean;
}) {
  const { user } = useWorkspace();
  const [src, set] = useState("");
  useEffect(() => {
    if (!user || !photo || image) return;
    let closed = false,
      url = "";
    readPhoto(user, id)
      .then((v) => {
        if (closed) URL.revokeObjectURL(v);
        else {
          url = v;
          set(v);
        }
      })
      .catch(() => set(""));
    return () => {
      closed = true;
      URL.revokeObjectURL(url);
    };
  }, [id, user, photo, image]);
  return (
    <div className="grid size-14 shrink-0 place-items-center overflow-hidden rounded-lg bg-accent text-primary">
      {image || src ? (
        <img
          width={56}
          height={56}
          loading="lazy"
          className="size-full object-cover"
          src={image || src}
          alt="Product"
        />
      ) : (
        <Package />
      )}
    </div>
  );
}
export async function thumbnail(file: File) {
  if (
    !["image/png", "image/jpeg", "image/webp"].includes(file.type) ||
    file.size > 5000000
  )
    throw Error();
  const image = await createImageBitmap(file);
  const scale = Math.min(1, 640 / Math.max(image.width, image.height));
  const canvas = document.createElement("canvas");
  canvas.width = Math.max(1, Math.round(image.width * scale));
  canvas.height = Math.max(1, Math.round(image.height * scale));
  const ctx = canvas.getContext("2d")!;
  ctx.fillStyle = "white";
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  ctx.drawImage(image, 0, 0, canvas.width, canvas.height);
  image.close();
  return canvas.toDataURL("image/jpeg", 0.78);
}
