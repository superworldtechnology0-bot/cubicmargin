"use client";

import * as React from "react";
import { cn } from "@/lib/utils";
import { Label as LabelPrimitive } from "radix-ui";

function Label({
  className,
  nested = false,
  ...props
}: React.ComponentProps<typeof LabelPrimitive.Root> & { nested?: boolean }) {
  return (
    <LabelPrimitive.Root
      data-slot="label"
      className={cn(
        "text-sm font-medium group-data-[disabled=true]:pointer-events-none group-data-[disabled=true]:opacity-50 peer-disabled:cursor-not-allowed peer-disabled:opacity-50",
        !nested && "flex items-center gap-2 leading-none select-none",
        className,
      )}
      {...props}
    />
  );
}

export { Label };
