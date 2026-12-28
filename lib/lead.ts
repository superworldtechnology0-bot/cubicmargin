import { z } from "zod";
export const bids = ["1–4", "5–10", "11–20", "21+"] as const;
export const lead = z.object({
  name: z.string().trim().min(2).max(100),
  company: z.string().trim().min(2).max(150),
  email: z.email().max(180),
  bids: z.enum(bids),
  due: z.iso
    .date()
    .refine(
      (v) => v >= new Date().toISOString().slice(0, 10),
      "Choose a current or upcoming deadline",
    ),
  software: z.string().trim().min(1).max(100),
});
export type Lead = z.infer<typeof lead>;
