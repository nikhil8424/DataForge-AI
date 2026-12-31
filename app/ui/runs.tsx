import { ChevronRight, FileSpreadsheet } from "lucide-react";
import { Button } from "./button";
import { count, label, statusText, title, when } from "./format";
export function Status({ value }: { value: string }) {
  return <span className={"status status-" + value.toLowerCase()}>{statusText[value] || value}</span>;
}
export function Quality({ before, after }: { before: number; after?: number }) {
  return (
    <span className="quality">
      <span className="track" aria-hidden="true">
        {after != null && <i className="after" style={{ width: after + "%" }} />}
        <i className="before" style={{ width: before + "%" }} />
      </span>
      <span>{after != null ? <>{before}% to <b>{after}%</b></> : <b>{before}%</b>}</span>
    </span>
  );
}
export function Runs({ runs, open, empty }: { runs: any[]; open: (id: string) => void; empty?: string }) {
  if (!runs.length) return <p className="empty">{empty || "No files yet. Import one to begin."}</p>;
  return (
    <ul className="runs">
      {runs.map((r) => (
        <li key={r.id}>
          <FileSpreadsheet aria-hidden="true" />
          <div className="run-name">
            <b>{r.name}</b>
            <small>{label(r.domain)}, {title(r.entity || "")} · {count(r.count)} rows · {when(r.created)}</small>
          </div>
          {r.analyzed ? <Quality before={r.before} after={r.status === "Applied" ? r.score : undefined} /> : <span className="quality"><small>Not checked yet</small></span>}
          <Status value={r.status} />
          <Button variant="outline" onClick={() => open(r.id)}>Open <ChevronRight size={15} /></Button>
        </li>
      ))}
    </ul>
  );
}
