"use client";
import { useState } from "react";
import Link from "next/link";
import { useWorkspace } from "@/components/workspace";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Cloud, HardDrive } from "lucide-react";
export default function Account() {
  const { user, enabled, ready } = useWorkspace();
  const [mode, setMode] = useState<"login" | "reset" | "register">("login");
  const [busy, setBusy] = useState(false),
    [message, say] = useState("");
  async function action(
    run: (f: typeof import("@/lib/firebase")) => Promise<unknown>,
    success = "",
  ) {
    setBusy(true);
    say("");
    try {
      await run(await import("@/lib/firebase"));
      say(success);
    } catch (e) {
      const code = (e as { code?: string }).code;
      say(
        code === "auth/too-many-requests"
          ? "Too many attempts. Please wait and try again."
          : code === "auth/network-request-failed"
            ? "Check your connection and try again."
            : mode === "register"
              ? "Unable to register. Try signing in or choose a stronger password."
              : "Could not complete this request. Check your email and password.",
      );
    } finally {
      setBusy(false);
    }
  }
  const title =
    mode === "login"
      ? "Sign in"
      : mode === "register"
        ? "Create account"
        : "Reset password";
  return (
    <div className="wrap my-16 max-w-md">
      <div className="panel space-y-5">
        {enabled ? (
          <Cloud className="text-primary" />
        ) : (
          <HardDrive className="text-primary" />
        )}
        {!ready ? (
          "Loading account…"
        ) : user ? (
          <>
            <h1 className="heading">Account</h1>
            <p className="break-all">{user.email}</p>
            <p className="sub">
              New scenarios are saved to your Firebase account. Sign out to
              switch back to this device’s guest library.
            </p>
            {!user.emailVerified && (
              <>
                <p className="sub">
                  Verify your email to use hosted photos where available. Reload
                  this page after verification.
                </p>
                <Button
                  disabled={busy}
                  onClick={() =>
                    action(
                      (f) => f.verify(user),
                      "Check your inbox for a verification link.",
                    )
                  }
                >
                  Send verification email
                </Button>
              </>
            )}
            <div>
              <Button
                variant="outline"
                disabled={busy}
                onClick={() => action((f) => f.logout())}
              >
                Sign out
              </Button>
            </div>
          </>
        ) : !enabled ? (
          <>
            <h1 className="heading">Guest workspace</h1>
            <p className="sub">
              Your scenarios and photos are stored in this browser. Cloud sync
              is not enabled on this deployment. Export your scenarios from the
              saved library to keep a copy.
            </p>
            <Button asChild>
              <Link href="/saved">View saved scenarios</Link>
            </Button>
          </>
        ) : (
          <>
            <h1 className="heading">{title}</h1>
            <p className="sub">
              {mode === "reset"
                ? "Enter your email to request a password reset link."
                : "Save new scenarios across devices. Guest scenarios will stay in this browser."}
            </p>
            <form
              className="grid gap-4"
              onSubmit={(e) => {
                e.preventDefault();
                const data = new FormData(e.currentTarget),
                  email = String(data.get("email")).trim(),
                  pw = String(data.get("password"));
                action(
                  (f) =>
                    mode === "reset"
                      ? f.reset(email)
                      : mode === "login"
                        ? f.login(email, pw)
                        : f.register(email, pw),
                  mode === "reset"
                    ? "If the account exists, check your inbox."
                    : "",
                );
              }}
            >
              <label className="text-sm">
                Email
                <Input
                  name="email"
                  spellCheck={false}
                  autoComplete="email"
                  required
                  type="email"
                />
              </label>
              {mode !== "reset" && (
                <label className="text-sm">
                  Password
                  <Input
                    name="password"
                    autoComplete={
                      mode === "register" ? "new-password" : "current-password"
                    }
                    required
                    minLength={mode === "register" ? 8 : 1}
                    type="password"
                  />
                  {mode === "register" && (
                    <span className="sub">At least 8 characters</span>
                  )}
                </label>
              )}
              <Button disabled={busy}>{busy ? "Please wait…" : title}</Button>
            </form>
            <div className="flex flex-wrap justify-between">
              {mode === "login" && (
                <Button
                  variant="link"
                  onClick={() => {
                    setMode("reset");
                    say("");
                  }}
                >
                  Forgot password?
                </Button>
              )}
              <Button
                variant="link"
                onClick={() => {
                  setMode(mode === "login" ? "register" : "login");
                  say("");
                }}
              >
                {mode === "login" ? "Create account" : "Sign in"}
              </Button>
            </div>
          </>
        )}
        <p className="sub" role="status">
          {message}
        </p>
        <Link className="text-sm text-primary" href="/privacy">
          Privacy and storage
        </Link>
      </div>
    </div>
  );
}
