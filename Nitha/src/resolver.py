"""Grounded RAG generation: LLM selects evidence; code renders exact source actions."""
import json
import os
import urllib.request
from src.prompts import SYSTEM_PROMPT, build_prompt
from src.validator import evidence_gate, validate_evidence

def llm_select(ticket,classification,evidence):
    """Optional OpenAI-compatible chat endpoint. No key or provider assumed."""
    base=os.getenv('RAG_LLM_BASE_URL','').rstrip('/')
    model=os.getenv('RAG_LLM_MODEL','')
    if not base or not model:
        raise RuntimeError('LLM not configured')
    headers={'Content-Type':'application/json'}
    key=os.getenv('RAG_LLM_API_KEY')
    if key: headers['Authorization']='Bearer '+key
    data=json.dumps({'model':model,'messages':[{'role':'system','content':SYSTEM_PROMPT},{'role':'user','content':build_prompt(ticket,classification,evidence)}],'temperature':0}).encode()
    req=urllib.request.Request(base+'/chat/completions',data=data,headers=headers,method='POST')
    with urllib.request.urlopen(req,timeout=25) as response:
        payload=json.load(response)
    return json.loads(payload['choices'][0]['message']['content'])['source_ticket_ids']

def generate_resolution(ticket, classification, similar_tickets, *, selector=None):
    rows,reason=evidence_gate(ticket,similar_tickets)
    result={'possible_root_cause':None,'resolution_steps':[],'evidence':[],'source_ticket_ids':[],'generation_mode':'not_generated','reason':reason}
    if reason:
        return result
    by_id={r['ticket_id']:r for r in rows}
    try:
        selected=(selector or llm_select)(ticket,classification,rows)
        if not isinstance(selected,list) or any(not isinstance(i,str) or i not in by_id for i in selected) or len(selected)>3:
            result['reason']='Invalid LLM source selection'; return result
        if not selected:
            result['reason']='LLM did not identify sufficient evidence'; return result
        mode='llm_evidence_selection'
    except Exception:
        # This is deliberately labeled as retrieval-only, never a successful LLM response.
        selected=list(by_id)[:3]
        mode='extractive_fallback'
    selected=list(dict.fromkeys(selected)); sources=[by_id[i] for i in selected]
    result.update(possible_root_cause=sources[0].get('root_cause') or None,resolution_steps=list(dict.fromkeys(r['resolution'] for r in sources)),source_ticket_ids=selected,evidence=[{'ticket_id':r['ticket_id'],'excerpt':r['resolution'],'reason':'Similar historical issue; resolved record and compatible historical resolution.'} for r in sources],generation_mode=mode,reason='Historical resolution candidates; not a confirmed diagnosis.')
    return result

def analyze_rag(ticket, classification=None, filters=None, top_k=5):
    from src.retrieval import retrieve_similar_tickets
    classification=classification or {}
    query=dict(ticket)
    if classification.get('category') and not query.get('category'):
        query['category']=classification['category']
    similar=retrieve_similar_tickets(query,filters=filters,top_k=top_k)
    recommendation=generate_resolution(ticket,classification,similar)
    validation=validate_evidence(ticket,classification,similar,recommendation)
    if not validation['sufficient_evidence']:
        recommendation={**recommendation,'possible_root_cause':None,'resolution_steps':[],'evidence':[],'source_ticket_ids':[],'reason':validation['reason']}
    return {'classification':classification,'similar_tickets':similar,'recommendation':recommendation,'validation_result':validation}
