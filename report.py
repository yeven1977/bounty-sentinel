"""Render a self-contained, no-network audit report from Sentinel JSON."""
from html import escape
from pathlib import Path
import argparse, json
from urllib.parse import urlparse

def safe_link(url):
    p=urlparse(str(url))
    return escape(url,quote=True) if p.scheme=='https' and p.hostname=='github.com' else '#'

def render(data):
    candidates=data.get('candidates',[])
    reviewed=data.get('screened_out',[])
    amount=sum(x.get('usd') or 0 for x in candidates+reviewed)
    def card(r):
        reasons=''.join('<li>'+escape(x)+'</li>' for x in r.get('reasons',[]))
        label='Needs funding check' if r in candidates else 'Review required'
        return f'<article><div class="top"><span class="pill">{label}</span><strong>${r.get("usd") or 0:,.2f}</strong></div><h3><a href="{safe_link(r["url"])}">{escape(r["title"])}</a></h3><ul>{reasons}</ul></article>'
    guard=escape(data.get('cost_guard','Not checked'))
    return f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Bounty Sentinel | Evidence report</title><style>
    *{{box-sizing:border-box}} body{{margin:0;background:#101921;color:#e5f1ed;font:16px/1.5 system-ui,sans-serif}}main{{max-width:980px;margin:auto;padding:32px 20px 60px}} a{{color:#9fe2cf}}h1{{font-size:clamp(2.4rem,5vw,4.2rem);line-height:1.04;margin:16px 0}} .eyebrow{{font-size:14px;letter-spacing:.11em;color:#9fe2cf;font-weight:700}}.intro{{max-width:690px;color:#bad0ce;font-size:1.14rem}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin:32px 0}}.metric,article,.guard{{border:1px solid #365154;border-radius:16px;padding:20px;background:#1a2932}}.metric strong{{display:block;font-size:2rem;color:#c7f5e1}}.metric p{{margin:6px 0 0;color:#bad0ce}} .guard{{background:#16322e;margin:16px 0 30px}}.top{{display:flex;justify-content:space-between;align-items:center;gap:12px}}.pill{{border-radius:100px;border:1px solid #947948;color:#ffd795;padding:4px 10px;font-size:14px}}article{{margin:12px 0;overflow-wrap:anywhere}}h3{{margin:12px 0}}ul{{margin:0;padding-left:22px;color:#bad0ce}}footer{{border-top:1px solid #365154;margin-top:32px;padding-top:20px;color:#bad0ce}} 
    </style><main><div class="eyebrow">PERSONAL AGENT · EVIDENCE FIRST</div><h1>Bounty Sentinel</h1><p class="intro">Find paid software work without wasting time on already-claimed prizes, duplicate listings or unverified rewards. A read-only agent, not a payment system.</p><div class="grid"><div class="metric"><strong>{data['checked']}</strong><p>Listings examined</p></div><div class="metric"><strong>{len(candidates)}</strong><p>Potential candidates</p></div><div class="metric"><strong>${amount:,.2f}</strong><p>Advertised amounts only</p></div><div class="metric"><strong>$0</strong><p>Verified earnings</p></div></div><div class="guard"><strong>Safety gate</strong><br>{guard}<br><small>Fly Machines connector is read-only. The separate Sprite spend cap remains the actual cost control.</small></div><h2>Candidate queue</h2>{''.join(map(card,candidates)) or '<p>No eligible candidate surfaced in this sample. That is a valid result.</p>'}<h2>Review required</h2>{''.join(map(card,reviewed))}<footer>Source: {escape(str(data.get('source')))}. Snapshot, not live pricing. Funding, eligibility, and payout terms require separate verification. No cookies, external scripts, personal information, or automatic submissions.</footer></main></html>'''
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('input',type=Path);parser.add_argument('output',type=Path)
    a=parser.parse_args();a.output.write_text(render(json.loads(a.input.read_text())))
if __name__=='__main__':main()
