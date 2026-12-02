"""Deterministic capital markets deal desk; synthetic examples only."""
import argparse
import csv
import json
from datetime import date
from pathlib import Path

STAGES = ('screening', 'term_sheet', 'diligence', 'documentation', 'closed', 'on_hold')
ACTIVE = STAGES[:4]
REQUIRED = ('financial_model', 'counterparty_review', 'term_sheet', 'legal_review', 'funding_plan')

def days_until(value, as_of):
    return (date.fromisoformat(value) - as_of).days if value else None

def validate(deal):
    if deal['stage'] not in STAGES:
        raise ValueError(f"Unknown stage: {deal['stage']}")
    if deal['amount_usd'] <= 0:
        raise ValueError('Amount must be positive')
    if not deal['id'] or not deal['owner']:
        raise ValueError('Deal ID and owner required')
    for key in ('next_action_due', 'target_close'):
        if deal.get(key):
            date.fromisoformat(deal[key])
    if len({i['name'] for i in deal['diligence']}) != len(deal['diligence']):
        raise ValueError('Diligence items must be unique')
    for i in deal['diligence']:
        if i['status'] not in ('open', 'complete', 'waived'):
            raise ValueError('Unknown diligence status')
        if i.get('due'):
            date.fromisoformat(i['due'])
    for c in deal.get('covenants', []):
        if c['direction'] not in ('min', 'max'):
            raise ValueError('Unknown covenant direction')
        if c['limit'] < 0 or c['actual'] < 0:
            raise ValueError('Covenant ratios cannot be negative')
        if c.get('measured_on'):
            date.fromisoformat(c['measured_on'])

def covenant_status(c):
    headroom = c['actual']-c['limit'] if c['direction']=='min' else c['limit']-c['actual']
    if headroom < -1e-9:
        status = 'breach'
    elif headroom <= 0.1 * abs(c['limit']) + 1e-9:
        status = 'watch'
    else:
        status = 'pass'
    return {**c, 'headroom': round(headroom, 4), 'status': status}

def assess(deal, as_of):
    validate(deal)
    stage = deal['stage']
    days = days_until(deal.get('next_action_due'), as_of)
    close_days = days_until(deal.get('target_close'), as_of)
    items = {i['name']:i for i in deal['diligence']}
    due_items = [i['name'] for i in items.values() if i['status']=='open' and i.get('due') and days_until(i['due'],as_of)<0]
    missing = [name for name in REQUIRED if name not in items or items[name]['status']=='open']
    undocumented = [i['name'] for i in items.values() if i['status'] in ('complete','waived') and not i.get('evidence')]
    covenants = [covenant_status(c) for c in deal.get('covenants',[])]
    flags=[]
    if stage in ACTIVE:
        if not deal.get('next_action') or days is None:
            flags.append('missing next action')
        elif days < 0:
            flags.append('overdue next action')
        elif days <= 2:
            flags.append('next action due soon')
        if close_days is not None and close_days < 0:
            flags.append('target close missed')
        if due_items:
            flags.append('overdue diligence')
        if stage=='documentation' and (missing or undocumented):
            flags.append('unresolved closing conditions')
    if undocumented:
        flags.append('completion or waiver lacks evidence')
    if any(c['status']=='breach' for c in covenants):
        flags.append('reported covenant breach')
    elif any(c['status']=='watch' for c in covenants):
        flags.append('covenant near threshold')
    if any(not c.get('measured_on') or not 0 <= (as_of-date.fromisoformat(c['measured_on'])).days <= 90 for c in covenants):
        flags.append('covenant data stale or invalid')
    critical = {'reported covenant breach','target close missed','unresolved closing conditions'}
    priority = 'critical' if critical.intersection(flags) else 'attention' if flags else 'normal'
    return dict(id=deal['id'], name=deal['name'], stage=stage, amount_usd=deal['amount_usd'],
                owner=deal['owner'], next_action=deal.get('next_action'), next_action_due=deal.get('next_action_due'),
                target_close=deal.get('target_close'), days_to_action=days, priority=priority, flags=flags,
                outstanding_required=missing, overdue_diligence=due_items, unsupported_items=undocumented,
                covenants=covenants)

def build(deals, as_of):
    if len({d['id'] for d in deals}) != len(deals):
        raise ValueError('Duplicate deal IDs')
    assessed=[assess(d,as_of) for d in deals]
    rank={'critical':0,'attention':1,'normal':2}
    assessed.sort(key=lambda d:(rank[d['priority']],d['days_to_action'] if d['days_to_action'] is not None else 9999,d['id']))
    return {'as_of':as_of.isoformat(),'active_face_value_usd':sum(d['amount_usd'] for d in assessed if d['stage'] in ACTIVE),
            'closed_face_value_usd':sum(d['amount_usd'] for d in assessed if d['stage']=='closed'),
            'stage_counts':{stage:sum(d['stage']==stage for d in assessed) for stage in STAGES},
            'deals':assessed}

def render(report):
    lines=['# Capital markets desk | '+report['as_of'],'',
           '**Illustrative synthetic data. Not a lender notice or compliance certificate.**','',
           f"Active financing face value: ${report['active_face_value_usd']:,.0f}",
           f"Closed financing face value: ${report['closed_face_value_usd']:,.0f}",'',
           '## Decision queue','',
           '| Priority | Transaction | Stage | Owner | Next action | Due | Flags |',
           '|---|---|---|---|---|---|---|']
    for d in report['deals']:
        lines.append('| '+' | '.join([d['priority'],d['name'],d['stage'],d['owner'],d['next_action'] or '—',d['next_action_due'] or '—', '; '.join(d['flags']) or 'None'])+' |')
    lines+=['','## Closing readiness and monitoring','']
    for d in report['deals']:
        lines+=['### '+d['name'],'',f"- Outstanding required items: {', '.join(d['outstanding_required']) or 'none'}",
                f"- Overdue diligence: {', '.join(d['overdue_diligence']) or 'none'}",
                f"- Missing evidence: {', '.join(d['unsupported_items']) or 'none'}"]
        for c in d['covenants']:
            lines.append(f"- {c['name']}: actual {c['actual']:.2f}, {c['direction']} {c['limit']:.2f}, headroom {c['headroom']:+.2f}, **{c['status']}** (measurement: {c.get('measured_on') or 'unknown'}).")
        lines.append('')
    lines+=['## Review controls','','Verify all terms, dates, covenant definitions and evidence with the responsible owner before acting. No outreach, approvals or compliance certifications are generated or sent.']
    return '\n'.join(lines)+'\n'

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',type=Path,default=Path('examples/deals.json'))
    p.add_argument('--as-of',default='2026-12-01')
    p.add_argument('--out',type=Path,default=Path('examples/output'))
    args=p.parse_args()
    report=build(json.loads(args.input.read_text()),date.fromisoformat(args.as_of))
    args.out.mkdir(parents=True,exist_ok=True)
    (args.out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    (args.out/'daily_brief.md').write_text(render(report))
    with (args.out/'action_queue.csv').open('w',newline='') as f:
        cols=['id','name','stage','priority','owner','next_action','next_action_due','target_close','flags']
        w=csv.DictWriter(f,fieldnames=cols)
        w.writeheader()
        for d in report['deals']:
            w.writerow({**{k:d[k] for k in cols if k!='flags'},'flags':'; '.join(d['flags'])})
    print(f"Processed {len(report['deals'])} transactions; output: {args.out}")

if __name__=='__main__':
    main()
