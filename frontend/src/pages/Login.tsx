import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import PlanetBackdrop from "../components/PlanetBackdrop";
import { Field } from "../components/ui";
import { api, login } from "../lib/api";

export default function Login() {
  const [mode, setMode] = useState<"login" | "register">("login");
  // Local development only: pre-fill a sample account from the git-ignored .env.local.
  const sample = import.meta.env.DEV ? import.meta.env : undefined;
  const [form, setForm] = useState({
    email: sample?.VITE_SAMPLE_EMAIL ?? "", password: sample?.VITE_SAMPLE_PASSWORD ?? "", full_name: "",
  });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const navigate = useNavigate();
  const bind = (key: keyof typeof form) => ({
    className: "input", value: form[key],
    onChange: (e: React.ChangeEvent<HTMLInputElement>) => setForm({ ...form, [key]: e.target.value }),
  });

  async function submit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      if (mode === "register") await api("/auth/register", { method: "POST", body: form });
      await login(form.email, form.password);
      navigate("/app");
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="shell !grid-cols-1 place-content-center justify-items-center p-6">
      <PlanetBackdrop />
      <form className="panel relative z-10 grid w-full max-w-sm gap-4" onSubmit={submit}>
        <Link to="/" className="brand"><span className="brand-mark">▲</span>EarthSentinel</Link>
        {mode === "register" && <Field name="Full name"><input {...bind("full_name")} autoComplete="name" /></Field>}
        <Field name="Email"><input {...bind("email")} type="email" required autoComplete="email" /></Field>
        <Field name={mode === "register" ? "Password (10+ characters)" : "Password"}>
          <input {...bind("password")} type="password" required minLength={mode === "register" ? 10 : undefined}
            autoComplete={mode === "register" ? "new-password" : "current-password"} />
        </Field>
        {error && <p className="error" role="alert">{error}</p>}
        <button className="btn btn-primary" disabled={busy}>{mode === "login" ? "Sign in" : "Create account"}</button>
        <button type="button" className="btn btn-ghost" onClick={() => setMode(mode === "login" ? "register" : "login")}>
          {mode === "login" ? "New here? Create an account" : "Have an account? Sign in"}
        </button>
      </form>
    </main>
  );
}
