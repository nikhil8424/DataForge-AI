import { title } from "./format";
export function Table({ rows, action, empty = "Nothing here yet.", headings }: {
  rows: any[];
  action?: (r: any, i: number) => any;
  empty?: string;
  headings?: Record<string, string>;
}) {
  if (!rows.length) return <p className="empty">{empty}</p>;
  const keys = Object.keys(rows[0]);
  return (
    <div className="scroll" tabIndex={0} role="region" aria-label="Table">
      <table>
        <thead>
          <tr>
            {keys.map((k) => <th key={k}>{headings?.[k] || title(k)}</th>)}
            {action && <th><span className="sr-only">Actions</span></th>}
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i}>
              {keys.map((k) => <td key={k}>{r[k] === "" || r[k] == null ? <span className="blank">blank</span> : String(r[k])}</td>)}
              {action && <td className="cell-action">{action(r, i)}</td>}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
