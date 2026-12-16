import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Page, Panel, State, Table } from "../components/ui";
import { api } from "../lib/api";
import { label } from "../lib/format";

export default function Users() {
  const client = useQueryClient();
  const users = useQuery({ queryKey: ["users"], queryFn: () => api("/admin/users?limit=200") });
  const patch = useMutation({
    mutationFn: ({ id, body }: { id: string; body: unknown }) => api(`/admin/users/${id}`, { method: "PATCH", body }),
    onSuccess: () => client.invalidateQueries({ queryKey: ["users"] }),
  });
  return (
    <Page title="User administration">
      {patch.error && <p className="error" role="alert">{patch.error.message}</p>}
      <Panel>
        <State query={users}>{(d) => (
          <Table head={["Email", "Name", "Role", "Account"]} rows={d.items.map((u: any) => [
            u.email, u.full_name || "—",
            <select className="input !w-auto" value={u.role} aria-label={`Role for ${u.email}`}
              onChange={(e) => patch.mutate({ id: u.id, body: { role: e.target.value } })}>
              {["admin", "researcher", "reviewer", "viewer"].map((r) => <option key={r} value={r}>{label(r)}</option>)}
            </select>,
            <span className="flex gap-1">
              <button className="btn btn-ghost btn-sm" onClick={() => patch.mutate({ id: u.id, body: { is_active: true } })}>Enable</button>
              <button className="btn btn-ghost btn-sm" onClick={() => patch.mutate({ id: u.id, body: { is_active: false } })}>Disable</button>
            </span>])} />
        )}</State>
      </Panel>
    </Page>
  );
}
