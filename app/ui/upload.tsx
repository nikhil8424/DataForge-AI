import { useEffect, useState } from "react";
import { CloudUpload, FileSpreadsheet } from "lucide-react";
import { Button } from "./button";
import { aiNames, label, maxMB, title } from "./format";
const modes = [
  ["Rules only", "No AI. Fixes prices, units, dates and known spellings.", 0],
  ["Fast", "AI helps match columns and spot unclear values.", 8],
  ["Balanced", "Best for most files.", 8],
  ["High Accuracy", "A second AI check on every suggestion. Slowest.", 12],
] as const;
export function Upload({ catalog, send, first, api }: any) {
  const [domain, setDomain] = useState(first),
    [entity, setEntity] = useState(""),
    [mode, setMode] = useState("Rules only"),
    [file, setFile] = useState(""),
    [over, setOver] = useState(false),
    [big, setBig] = useState(false),
    [ai, setAI] = useState<any>();
  useEffect(() => { api("ai").then(setAI).catch(() => {}); }, []);
  const pick = (f?: File) => { setFile(f?.name || ""); setBig(!!f && f.size > maxMB * 1e6); };
  const entities = Object.keys(catalog[domain] || {});
  const about = modes.find((m) => m[0] === mode)!;
  return (
    <section className="glass panel narrow">
      <form
        onSubmit={(e) => {
          e.preventDefault();
          send(new FormData(e.currentTarget));
        }}
      >
        <label
          className={"drop" + (over ? " over" : "") + (file ? " has-file" : "")}
          onDragOver={(e) => { e.preventDefault(); setOver(true); }}
          onDragLeave={() => setOver(false)}
          onDrop={(e) => {
            e.preventDefault();
            setOver(false);
            const input = e.currentTarget.querySelector("input")!;
            if (!e.dataTransfer.files.length) return;
            input.files = e.dataTransfer.files;
            pick(e.dataTransfer.files[0]);
          }}
        >
          {file ? <FileSpreadsheet /> : <CloudUpload />}
          <b>{file || "Drop your file here, or choose one"}</b>
          <small>{file ? "Choose a different file" : `CSV or Excel, up to ${maxMB} MB and 100 columns`}</small>
          <input type="file" required name="file" className="sr-only" accept=".csv,.xlsx,.xls" onChange={(e) => pick(e.target.files?.[0])} />
        </label>
        {big && <p className="error" role="alert">This file is over {maxMB} MB. Split it into smaller files.</p>}
        <div className="two fields">
          <label>Business area
            <select name="domain" value={domain} onChange={(e) => { setDomain(e.target.value); setEntity(""); }}>
              {Object.keys(catalog).map((d) => <option value={d} key={d}>{label(d)}</option>)}
            </select>
          </label>
          <label>What is in the file?
            <select name="entity" value={entity || entities[0] || ""} onChange={(e) => setEntity(e.target.value)}>
              {entities.map((k) => <option key={k} value={k}>{title(k)}</option>)}
            </select>
          </label>
        </div>
        <label>How should it be checked?
          <select name="mode" value={mode} onChange={(e) => setMode(e.target.value)}>
            {modes.map(([x]) => <option key={x}>{x}</option>)}
          </select>
          <small>
            {about[1]} {about[2] ? `Uses about ${about[2]} AI calls.` : ""}{" "}
            {about[2] && ai?.next ? `Checked by ${aiNames[ai.next]}${["claude", "codex"].includes(ai.next) ? ", with your own account" : ""}.` : ""}
          </small>
        </label>
        {about[2] > 0 && ai && !ai.next && <p className="note">No AI is ready. Choose “Rules only”, or connect one in <a href="#/settings">Settings</a>.</p>}
        <div className="row spread">
          <a download={(entity || entities[0]) + ".csv"} href={"/api/sample/" + domain + "/" + (entity || entities[0])}>Download an example layout</a>
          <Button disabled={!file || big}>Upload and profile</Button>
        </div>
      </form>
    </section>
  );
}
