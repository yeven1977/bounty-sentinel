#!/usr/bin/env python3
"""Read-only, evidence-first GitHub bounty triage. No submissions or credentials."""
import argparse, datetime as dt, json, re, subprocess
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlencode

USD = re.compile(r'\$\s*([0-9][0-9,]*(?:\.\d{1,2})?)')
CLAIM = re.compile(r'\b(?:assigned to|already assigned|held for|reserved for|bounty (?:has been|is) claimed|i(?:\s+am|[’\x27]m) working on|claiming this bounty)\b|(?:^|\s)/(?:claim|attempt)\b|\b(?:PR|pull request)\s+(?:submitted|opened)\b', re.I)
WITHDRAW = re.compile(r'\b(?:withdrawing this|withdrawn|no payment is due|bounty has been cancelled|bounty is cancelled)\b', re.I)
BLOCK_LABEL = re.compile(r'claimed|rewarded|paid|in.progress|wontfix|cancelled',re.I)

def evaluate(issue, comments, linked_prs=()):
    title=issue['title']; body=issue.get('body') or ''
    labels=[x.get('name','') if isinstance(x,dict) else x for x in issue.get('labels',[])]
    m=USD.search(title)
    amount=float(m.group(1).replace(',','')) if m else None
    reasons=[]
    if issue.get('state') != 'open': reasons.append('closed')
    if issue.get('assignees') or issue.get('assignee'): reasons.append('assigned in metadata')
    if any(BLOCK_LABEL.search(x) for x in labels): reasons.append('blocked/rewarded label')
    if not any('bounty' in x.casefold() for x in labels): reasons.append('no official bounty label')
    if not amount: reasons.append('no USD amount in title')
    if 'proposal' in title.casefold(): reasons.append('proposal, not approved bounty')
    if re.search(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+#\d+|\[radar\]|\[bounty-watch\]',title,re.I): reasons.append('possible mirror/aggregated listing; inspect original issue')
    if issue.get('author_association') not in (None,'OWNER','MEMBER','COLLABORATOR'): reasons.append('issue author is not a verified repository maintainer; check sponsor approval')
    for comment in comments:
        b=comment.get('body') or ''
        # A statement of intent need not prove assignment. Mark it for review, conservatively.
        if CLAIM.search(b): reasons.append('claim/assignment mentioned: '+str(comment.get('html_url','comment')))
        if WITHDRAW.search(b): reasons.append('withdrawal/cancellation mentioned: '+str(comment.get('html_url','comment')))
    if linked_prs: reasons.append('open or referenced pull request(s)')
    if issue.get('comments',0)>len(comments): reasons.append('comment review incomplete')
    return {'title':title,'url':issue['html_url'],'usd':amount,
            'status':'REVIEW' if reasons else 'CANDIDATE—funding and eligibility still unverified',
            'reasons':list(dict.fromkeys(reasons))}

def request(base,path,params=None):
    url=base.rstrip('/')+'/'+path.lstrip('/')+(('?' + urlencode(params)) if params else '')
    r=Request(url,headers={'Accept':'application/vnd.github+json','User-Agent':'BountySentinel-read-only'})
    with urlopen(r,timeout=18) as f:
        return json.load(f)

def sprite_base(provider='github'):
    obj=json.loads(subprocess.check_output(['sprite-env','connectors','find',provider],timeout=10))
    if obj.get('match')!='connected': raise RuntimeError(f'{provider} connector not connected; no direct fallback for this connector')
    return obj['connector']['gateway_base_url']

def cost_guard(org):
    # Read-only connector verifies that the dedicated bounty org has no unrelated running Machines.
    # This is not a billing estimate or a replacement for the Sprite spend limit.
    base=sprite_base('fly_machines')
    apps=request(base,'v1/apps',{'org_slug':org})
    if not isinstance(apps,dict) or not isinstance(apps.get('apps'),list): raise RuntimeError('Unexpected Machines response; aborting')
    if apps['apps']: raise RuntimeError('Other applications exist in this dedicated org; stop and inspect before running')
    return 'PASS: read-only Fly Machines connector confirmed no other apps in dedicated org'

def scan(base,repos,search_days=None,min_usd=100):
    if search_days is not None:
        since=(dt.date.today()-dt.timedelta(days=search_days)).isoformat()
        q=f'is:issue is:open no:assignee label:bounty created:>={since}'
        found=request(base,'search/issues',{'q':q,'per_page':50,'sort':'created','order':'desc'})
        for i in found['items']:
            m=USD.search(i['title'])
            if not m or float(m.group(1).replace(',',''))<min_usd: continue
            repo=i['repository_url'].split('/repos/',1)[-1]
            if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+',repo): continue
            preliminary=evaluate(i,[])
            if any(r.startswith('possible mirror') or r.startswith('proposal,') for r in preliminary['reasons']):
                yield preliminary
            else:
                yield enrich(base,repo,i)
        return
    for repo in repos:
        if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+',repo): raise ValueError('bad repo')
        issues=request(base,f'repos/{repo}/issues',{'state':'open','labels':'bounty','per_page':30})
        for i in issues:
            if 'pull_request' in i: continue
            yield enrich(base,repo,i)

def enrich(base,repo,i):
    n=i['number']
    comments=request(base,f'repos/{repo}/issues/{n}/comments',{'per_page':100})
    # Timeline cross-reference can reveal pending fixes absent from assignees.
    try:
        timeline=request(base,f'repos/{repo}/issues/{n}/timeline',{'per_page':100})
        linked=[x for x in timeline if x.get('event')=='cross-referenced' and x.get('source',{}).get('issue',{}).get('pull_request') and x.get('source',{}).get('issue',{}).get('state')=='open']
    except Exception:
        results=evaluate(i,comments)
        results['status']='REVIEW'
        results['reasons'].append('PR timeline unavailable')
        return results
    result=evaluate(i,comments,linked)
    if len(timeline)>=100:
        result['status']='REVIEW'
        result['reasons'].append('timeline possibly incomplete')
    return result

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--repo',action='append')
    p.add_argument('--search-days',type=int,choices=range(1,8),help='Search up to 50 new unassigned, bounty-labeled issues (1–7 days).')
    p.add_argument('--min-usd',type=int,default=100)
    p.add_argument('--cost-guard-org',help='Use the read-only Fly Machines connector to verify a dedicated org has no other apps; stop otherwise.')
    p.add_argument('--sprite',action='store_true',help='Use configured GitHub connector, no direct fallback')
    p.add_argument('--fixture',type=Path,help='Test only; never represented as live')
    p.add_argument('--state',type=Path,help='Optional prior decision cache. Outputs only changed decisions')
    a=p.parse_args()
    src='FIXTURE' if a.fixture else ('SPRITE CONNECTOR' if a.sprite else 'PUBLIC GITHUB')
    guard=cost_guard(a.cost_guard_org) if a.cost_guard_org else 'not requested'
    if a.fixture:
        results=[evaluate(x['issue'],x.get('comments',[]),x.get('linked_prs',[])) for x in json.loads(a.fixture.read_text())]
    else:
        results=list(scan(sprite_base() if a.sprite else 'https://api.github.com',a.repo or ['tenstorrent/tt-metal','firecrawl/firecrawl'],a.search_days,a.min_usd))
    results.sort(key=lambda i:(not i['status'].startswith('CANDIDATE'),-(i['usd'] or 0)))
    total=len(results)
    if a.state:
        now={r['url']:r for r in results}
        prev=json.loads(a.state.read_text()) if a.state.exists() else {}
        prev=prev.get(src,{})
        results=[r for r in results if prev.get(r['url'])!=r]
        tmp=a.state.with_suffix('.tmp')
        tmp.write_text(json.dumps({src:now},indent=2)); tmp.replace(a.state)
    print(json.dumps({'source':src,'cost_guard':guard,'checked':total,'changed':len(results),'candidates':[x for x in results if x['status'].startswith('CANDIDATE')],'screened_out':[x for x in results if x['status']=='REVIEW']},indent=2))
if __name__=='__main__': main()
