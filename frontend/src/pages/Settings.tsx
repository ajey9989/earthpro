import { useMutation, useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { Field, Page, Panel, State } from "../components/ui";
import { api, logout } from "../lib/api";

export default function Settings() {
  const me = useQuery({ queryKey: ["me"], queryFn: () => api("/users/me") });
  const [theme, setTheme] = useState(document.documentElement.dataset.theme || "dark");
  const [password, setPassword] = useState("");
  const change = useMutation({
    mutationFn: () => api("/users/me", { method: "PATCH", body: { password } }),
    onSuccess: () => { logout(); location.assign("/login"); },
  });
  function apply(next: string) {
    setTheme(next);
    document.documentElement.dataset.theme = next;
    localStorage.setItem("theme", next);
  }
  return (
    <Page title="Settings">
      <Panel title="Account">
        <State query={me}>{(u) => <p className="text-sm">{u.email} · role: {u.role}</p>}</State>
      </Panel>
      <Panel title="Appearance">
        <Field name="Theme">
          <select className="input !w-auto" value={theme} onChange={(e) => apply(e.target.value)}>
            <option value="dark">Dark</option><option value="light">Light</option>
          </select>
        </Field>
      </Panel>
      <Panel title="Change password">
        <div className="grid max-w-sm gap-3">
          <Field name="New password (10+ characters)"><input className="input" type="password" autoComplete="new-password" value={password} onChange={(e) => setPassword(e.target.value)} /></Field>
          <p className="muted">All sessions are signed out after a change.</p>
          {change.error && <p className="error" role="alert">{change.error.message}</p>}
          <button className="btn btn-primary" disabled={password.length < 10} onClick={() => change.mutate()}>Update password</button>
        </div>
      </Panel>
    </Page>
  );
}
