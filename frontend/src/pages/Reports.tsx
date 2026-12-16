import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { Badge, Page, Panel, State, Table } from "../components/ui";
import { api } from "../lib/api";
import { day, label } from "../lib/format";

async function download(id: string) {
  const report = await api(`/reports/${id}`);
  const url = URL.createObjectURL(new Blob([JSON.stringify(report, null, 2)], { type: "application/json" }));
  const link = document.createElement("a");
  link.href = url;
  link.download = `earthsentinel-report-${id}.json`;
  link.click();
  URL.revokeObjectURL(url);
}

export default function Reports() {
  const reports = useQuery({ queryKey: ["reports"], queryFn: () => api("/reports?limit=100") });
  return (
    <Page title="Reports" hint="Every report starts awaiting review. Open the investigation to read it and record a decision.">
      <Panel>
        <State query={reports} empty="No reports yet.">{(d) => (
          <Table head={["Report", "Created", "Review status", "Export"]} rows={d.items.map((r: any) => [
            <Link className="underline" to={`/app/investigations/${r.investigation_id}`}>{r.title}</Link>,
            day(r.created_at), <Badge>{label(r.review_status)}</Badge>,
            <button className="btn btn-ghost btn-sm" onClick={() => void download(r.id)}>JSON</button>])} />
        )}</State>
      </Panel>
    </Page>
  );
}
