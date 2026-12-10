"""Conservative evidence gate; exact source validation, not a calibrated confidence model."""
import re
from difflib import SequenceMatcher

MIN_SEMANTIC = 0.55  # initial, uncalibrated heuristic
MIN_SUPPORT = 2

def normalize(text):
    return ' '.join(re.findall(r'[a-z0-9]+',str(text or '').lower()))

def compatible(a,b):
    # Conservative lexical agreement; does not establish semantic entailment.
    ra,rb=normalize(a.get('root_cause')),normalize(b.get('root_cause'))
    sa,sb=normalize(a.get('resolution')),normalize(b.get('resolution'))
    return bool(sa and sb and (not ra or not rb or ra==rb) and (sa==sb or SequenceMatcher(None,sa,sb).ratio()>=0.92))

def qualifying_evidence(ticket, similar_tickets):
    unique={}
    for row in similar_tickets:
        try:
            score=float(row.get('semantic_score',-1))
        except (TypeError,ValueError):
            continue
        id=row.get('ticket_id')
        if not id or id==ticket.get('ticket_id') or score<MIN_SEMANTIC or not score<=1.00001 or str(row.get('status','')).lower()!='resolved' or not str(row.get('resolution') or '').strip():
            continue
        # Known service mismatch is a reason to avoid using it as resolution evidence.
        app=normalize(ticket.get('application') or ticket.get('affected_service'))
        prev=normalize(row.get('application') or row.get('affected_service'))
        if app and prev and app!=prev:
            continue
        unique.setdefault(id,row)
    return list(unique.values())

def evidence_gate(ticket, similar_tickets):
    rows=qualifying_evidence(ticket,similar_tickets)
    if len(rows)<MIN_SUPPORT:
        return rows,'Insufficient relevant resolved historical cases.'
    if any(not compatible(a,b) for i,a in enumerate(rows) for b in rows[i+1:]):
        return rows,'Historical resolutions differ; compatibility cannot be established. Request clarification or specialist review.'
    return rows,''

def validate_evidence(ticket, classification, similar_tickets, recommendation):
    rows,reason=evidence_gate(ticket,similar_tickets)
    by_id={r['ticket_id']:r for r in rows}
    citations=recommendation.get('evidence',[]) if isinstance(recommendation,dict) else []
    if not reason:
        if not isinstance(citations,list) or not citations:
            reason='No source evidence selected.'
        else:
            for c in citations:
                if not isinstance(c,dict) or c.get('ticket_id') not in by_id or c.get('excerpt')!=by_id[c['ticket_id']]['resolution']:
                    reason='Invalid citation or unsupported excerpt.'; break
    if not reason:
        expected=[c['excerpt'] for c in citations]
        if recommendation.get('resolution_steps') != list(dict.fromkeys(expected)):
            reason='Recommendation contains unsupported actions.'
    return {'decision':'escalate' if reason else 'recommend','sufficient_evidence':not bool(reason),'reason':reason or 'Relevant historical records agree lexically and every displayed action is copied from cited evidence; analyst review required.','supporting_ticket_count':len(rows),'evidence_score':None,'confidence_type':'heuristic_gate','requires_human_review':True}
