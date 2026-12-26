import { useState } from "react";

import { config, supabase } from "../lib/supabase.js";
import { Alert, Logo } from "./ui.jsx";

const MODES = {
  in: { title: "Sign in", button: "Sign in" },
  up: { title: "Create your account", button: "Create account" },
  reset: { title: "Reset your password", button: "Email me a link" },
};
const PLAIN = {
  "Invalid login credentials": "That email and password don't match.",
  "Email not confirmed": "Confirm your email first, using the link we sent you.",
  "User already registered": "An account with this email already exists. Sign in instead.",
};
const explain = (error) => PLAIN[error.message] ?? error.message ?? "Something went wrong. Try again.";

function Example() {
  return (
    <figure className="mt-10 max-w-xl text-ink" aria-label="Example question and answer">
      <p className="ml-auto w-fit rounded-xl rounded-br-sm bg-white/15 px-4 py-2.5 text-white">Can I carry my leave into next year?</p>
      <div className="mt-3 rounded-xl rounded-bl-sm bg-white p-5">
        <p className="text-lg">Yes, up to 8 unused days. You need to use them by 31 March. <span className="cite">1</span></p>
        <div className="mt-4 border-t border-line pt-4">
          <p className="text-sm font-semibold">employee-handbook.pdf, page 1</p>
          <p className="mt-1.5 font-serif text-[1.05rem] leading-relaxed text-soft">Leave builds up at two days per month. <mark className="bg-mark px-0.5 text-ink">Up to 8 unused days can be carried into the next year and must be used by 31 March.</mark></p>
        </div>
      </div>
    </figure>
  );
}

export function AuthPage() {
  const [mode, setMode] = useState("in");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [note, setNote] = useState("");

  const run = async (action) => {
    setBusy(true);
    setError("");
    setNote("");
    try {
      const { data, error: problem } = await action();
      if (problem) throw problem;
      return data;
    } catch (problem) {
      setError(explain(problem));
      return null;
    } finally {
      setBusy(false);
    }
  };
  const submit = async (event) => {
    event.preventDefault();
    const home = window.location.origin;
    if (mode === "in") await run(() => supabase.auth.signInWithPassword({ email, password }));
    if (mode === "up") {
      const data = await run(() => supabase.auth.signUp({ email, password, options: { emailRedirectTo: home } }));
      if (data && !data.session) setNote(`We sent a link to ${email}. Open it to finish creating your account.`);
    }
    if (mode === "reset" && (await run(() => supabase.auth.resetPasswordForEmail(email, { redirectTo: home }))))
      setNote(`If ${email} has an account, a reset link is on its way.`);
  };
  const change = (next) => {
    setMode(next);
    setError("");
    setNote("");
  };

  return (
    <div className="grid min-h-dvh lg:grid-cols-[1.15fr_1fr]">
      <section className="order-last flex flex-col justify-center bg-green px-6 py-12 text-white sm:px-12 lg:order-none lg:px-16">
        <h1 className="max-w-xl font-serif text-4xl leading-[1.12] font-semibold text-balance sm:text-5xl">Ask your documents a question. See the line that answers it.</h1>
        <p className="mt-5 max-w-lg text-lg text-white/85">Upload PDF, Word or text files. Every answer links to the passage it came from, so you can check it yourself.</p>
        <Example />
      </section>
      <main className="flex flex-col justify-center px-6 py-10 sm:px-12">
        <div className="mx-auto w-full max-w-sm">
          <Logo />
          <h2 className="mt-8 text-2xl font-bold">{MODES[mode].title}</h2>
          <form onSubmit={submit} className="mt-5 grid gap-4">
            <label className="font-semibold">Email<input className="field mt-1.5 font-normal" type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} /></label>
            {mode !== "reset" && (
              <label className="font-semibold">Password
                <input className="field mt-1.5 font-normal" type="password" required minLength={mode === "up" ? 8 : undefined} autoComplete={mode === "up" ? "new-password" : "current-password"} value={password} onChange={(e) => setPassword(e.target.value)} />
                {mode === "up" && <span className="mt-1.5 block text-sm font-normal text-soft">At least 8 characters</span>}
              </label>
            )}
            {error && <Alert>{error}</Alert>}
            {note && <p role="status" className="rounded-lg bg-surface px-4 py-3">{note}</p>}
            <button className="btn min-h-12" disabled={busy}>{busy ? "One moment…" : MODES[mode].button}</button>
          </form>
          {config.guestLogin && mode !== "reset" && (
            <button type="button" className="btn-plain mt-3 min-h-12 w-full" disabled={busy} onClick={() => run(() => supabase.auth.signInAnonymously())}>Try it without an account</button>
          )}
          <div className="mt-6 grid gap-2 text-soft">
            {mode === "in" && <><p>New here? <button type="button" className="link" onClick={() => change("up")}>Create an account</button></p><p><button type="button" className="link" onClick={() => change("reset")}>Forgot your password?</button></p></>}
            {mode !== "in" && <p><button type="button" className="link" onClick={() => change("in")}>Back to sign in</button></p>}
          </div>
        </div>
      </main>
    </div>
  );
}

export function NewPassword({ done }) {
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  return (
    <main className="mx-auto max-w-sm px-6 pt-20">
      <Logo />
      <h1 className="mt-8 text-2xl font-bold">Choose a new password</h1>
      <form className="mt-5 grid gap-4" onSubmit={async (event) => {
        event.preventDefault();
        const { error: problem } = await supabase.auth.updateUser({ password });
        if (problem) setError(explain(problem));
        else done();
      }}>
        <label className="font-semibold">New password<input className="field mt-1.5 font-normal" type="password" required minLength={8} autoComplete="new-password" value={password} onChange={(e) => setPassword(e.target.value)} /></label>
        {error && <Alert>{error}</Alert>}
        <button className="btn min-h-12">Save password</button>
      </form>
    </main>
  );
}
