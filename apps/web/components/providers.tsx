"use client";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { Toast } from "./release";
import { useState } from "react";
export function Providers({ children }: { children: React.ReactNode }) {
  const [client] = useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: { retry: false, refetchOnWindowFocus: false },
        },
      }),
  );
  return (
    <QueryClientProvider client={client}>
      {children}
      <Toast />
    </QueryClientProvider>
  );
}
