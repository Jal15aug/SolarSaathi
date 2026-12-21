import React, { useState } from "react";
import { AlertCircle, CheckCircle2, Mail } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { Button, FormField, Modal, Tabs, useToast } from "./ui";

function friendlyAuthError(err: any): string {
  const code = String(err?.code || "");
  if (code.includes("invalid-credential") || code.includes("wrong-password") || code.includes("user-not-found")) {
    return "Incorrect email or password.";
  }
  if (code.includes("email-already-in-use")) return "An account with this email already exists. Try signing in.";
  if (code.includes("weak-password")) return "Password must be at least 6 characters.";
  if (code.includes("popup-closed-by-user")) return "Sign-in popup closed before completing.";
  if (code.includes("unauthorized-domain")) {
    return "This domain isn't authorized yet in Firebase Console → Authentication → Settings → Authorized domains (add 127.0.0.1).";
  }
  if (code.includes("operation-not-allowed")) {
    return "Enable this sign-in method in Firebase Console → Authentication → Sign-in method.";
  }
  return err?.message || "Authentication failed. Please try again.";
}

export function AuthModal() {
  const { authModalOpen, closeAuthModal, signInGoogle, signInEmail, signUpEmail, resetPassword, configured } = useAuth();
  const { push } = useToast();
  const [mode, setMode] = useState<"signin" | "signup" | "reset">("signin");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [info, setInfo] = useState<string | null>(null);

  const resetMessages = () => {
    setError(null);
    setInfo(null);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    resetMessages();
    setBusy(true);
    try {
      if (mode === "signin") {
        await signInEmail(email, password);
        push("Signed in to SolarSaathi.");
      } else if (mode === "signup") {
        await signUpEmail(name, email, password);
        push("Account created and signed in.");
      } else {
        await resetPassword(email);
        setInfo("Password reset link sent to your email inbox.");
      }
    } catch (ex) {
      setError(friendlyAuthError(ex));
    } finally {
      setBusy(false);
    }
  };

  const handleGoogle = async () => {
    resetMessages();
    setBusy(true);
    try {
      await signInGoogle();
      push("Signed in with Google.");
    } catch (ex) {
      setError(friendlyAuthError(ex));
    } finally {
      setBusy(false);
    }
  };

  const inputCls =
    "h-10 w-full rounded-[10px] border border-line bg-white px-3 text-sm text-ink focus:border-solar-teal focus:outline-none dark:border-dark-border dark:bg-dark-secondary dark:text-white";

  return (
    <Modal open={authModalOpen} title="Sign in to SolarSaathi" onClose={closeAuthModal}>
      {!configured ? (
        <div className="rounded-xl border border-solar-amber/35 bg-solar-amber/10 p-4 text-xs text-[#7A4B05] dark:text-amber-100">
          Firebase environment variables are not configured. Copy <code>.env.example</code> values into{" "}
          <code>solarsaathi/frontend/.env.local</code> and restart Vite.
        </div>
      ) : (
        <div className="space-y-4">
          <p className="text-xs text-ink-secondary dark:text-slate-400">
            Optional sign-in powered by Firebase Auth. Judges and guests can browse all SolarSaathi modules without logging in.
          </p>

          <Tabs
            items={[
              { id: "signin", label: "Sign In" },
              { id: "signup", label: "Create Account" },
              { id: "reset", label: "Reset" },
            ]}
            active={mode}
            onChange={(m) => {
              setMode(m);
              resetMessages();
            }}
          />

          {error && (
            <div className="flex items-start gap-2 rounded-xl border border-status-error/30 bg-status-error/[0.06] p-3 text-xs text-status-error dark:text-red-300">
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}
          {info && (
            <div className="flex items-start gap-2 rounded-xl border border-solar-green/30 bg-solar-green/[0.08] p-3 text-xs text-solar-green dark:text-emerald-300">
              <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
              <span>{info}</span>
            </div>
          )}

          {mode !== "reset" && (
            <>
              <Button variant="secondary" loading={busy} onClick={handleGoogle} className="w-full">
                <svg viewBox="0 0 24 24" className="h-4 w-4" aria-hidden="true">
                  <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z" />
                  <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" />
                  <path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z" />
                  <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z" />
                </svg>
                Continue with Google
              </Button>
              <div className="flex items-center gap-3 text-[11px] text-ink-muted">
                <div className="h-px flex-1 bg-line dark:bg-dark-border" />
                <span>or with email</span>
                <div className="h-px flex-1 bg-line dark:bg-dark-border" />
              </div>
            </>
          )}

          <form onSubmit={handleSubmit} className="space-y-3">
            {mode === "signup" && (
              <FormField label="Full Name">
                <input value={name} onChange={(e) => setName(e.target.value)} placeholder="e.g. Dhruvil Patel" className={inputCls} />
              </FormField>
            )}
            <FormField label="Email Address" required>
              <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} placeholder="name@example.com" className={inputCls} />
            </FormField>
            {mode !== "reset" && (
              <FormField label="Password" hint={mode === "signup" ? "Min 6 characters" : undefined} required>
                <input type="password" required minLength={6} value={password} onChange={(e) => setPassword(e.target.value)} placeholder="••••••••" className={inputCls} />
              </FormField>
            )}
            <Button type="submit" loading={busy} className="w-full">
              <Mail className="h-4 w-4" />
              {mode === "signin" ? "Sign In with Email" : mode === "signup" ? "Create Account" : "Send Reset Link"}
            </Button>
          </form>
        </div>
      )}
    </Modal>
  );
}
