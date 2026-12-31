from datetime import datetime, timezone
from html import escape
from fastapi.responses import HTMLResponse


def render(run, data, run_id):
    def esc(value):
        return escape(str(value))

    def bar(title, n, total=100, unit="%"):
        if n is None:
            return f"<p>{esc(title)} · Not yet available</p>"
        return f'<div class="bar"><span>{esc(title)}</span><progress max="{max(1, total)}" value="{n}"></progress><b>{n}{unit}</b></div>'

    groups = data["breakdown"]
    bars = "".join(
        bar(k, v, max(groups.values()), "")
        for k, v in sorted(groups.items(), key=lambda x: -x[1])
    )
    examples = []
    for x in run.get("issues", []):
        if x["decision"] != "Approved":
            continue
        value = (
            x["new"] if x["merge"] is None else "Merge into row " + str(x["merge"] + 1)
        )
        examples.append(
            f"<tr><td>{x['row'] + 1}</td><td>{esc(x['field'])}</td><td>{esc(x['old'])}</td><td>{esc(value)}</td></tr>"
        )
    history = "".join(
        f"<tr><td>{datetime.fromtimestamp(event['created'], timezone.utc):%d %b %Y %H:%M}</td><td>{esc(event['action'])}</td><td>{esc(event.get('score', '—'))}%</td></tr>"
        for event in data["audit"]
    )
    return HTMLResponse(
        f"""<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width, initial-scale=1">
<title>Quality report · {esc(run["name"])}</title><style>
*{{box-sizing:border-box}}body{{font:15px/1.5 system-ui;color:#12202b;margin:0 auto;max-width:920px;padding:4vw;overflow-wrap:anywhere}}
header{{border-top:5px solid #c2410c;padding-top:18px}}h1{{font-size:30px;line-height:1.2}}h2{{font-size:18px;margin:26px 0 10px;break-after:avoid}}
aside,.bar,nav{{display:flex;gap:12px;align-items:center;flex-wrap:wrap}}aside div{{background:#f3eee9;padding:16px;flex:1;min-width:105px}}strong{{display:block;font-size:25px}}
.bar span{{width:32%}}progress{{accent-color:#0b7a71;flex:1;min-width:40px}}button{{border:0;background:#c2410c;color:white;padding:12px 17px;border-radius:8px;cursor:pointer}}nav{{justify-content:flex-end}}table{{width:100%;border-collapse:collapse;table-layout:fixed}}th,td{{text-align:left;padding:8px;border-bottom:1px solid #d5dce1;vertical-align:top}}th{{color:#4b5d6b}}tr,.bar{{break-inside:avoid}}small{{color:#4b5d6b}}
@page{{size:A4;margin:15mm}}@media print{{nav{{display:none}}body{{font-size:10pt;padding:0;print-color-adjust:exact}}}}
</style><nav><a href="/api/report/{esc(run_id)}">Download JSON</a><button onclick="window.print()">Print / Save as PDF</button></nav>
<header><b>DataForge-AI</b> · {esc(run["domain"])} / {esc(run["entity"])}<h1>Data quality report</h1>{esc(run["name"])} · {esc(run["status"])} · {run["count"]} source rows</header>
<h2>Quality</h2>{bar("Before", data["score_before"])}{bar("After", data["score_after"])}
<aside><div>Findings<strong>{data["found"]}</strong></div><div>Approved<strong>{data["approved"]}</strong></div><div>Applied<strong>{data["applied"]}</strong></div></aside>
<h2>Findings by type</h2>{bars or "No findings recorded."}
<h2>Approved examples · before and after</h2><small>Up to 12 approved changes. Only applied versions affect business records.</small>
<table><thead><tr><th>Row</th><th>Field</th><th>Before</th><th>After</th></tr></thead><tbody>{"".join(examples[:12]) or "<tr><td colspan=4>No approved changes yet.</td></tr>"}</tbody></table>
<h2>Audit history</h2><table><thead><tr><th>UTC</th><th>Action</th><th>Score</th></tr></thead><tbody>{history}</tbody></table></html>""",
        headers={
            "Cache-Control": "private, no-store",
            "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'",
        },
    )
