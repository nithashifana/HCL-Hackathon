"""Evaluate held-out retrieval without calling an LLM or using query labels as features."""
import json
import time
from pathlib import Path
from src.retrieval import get_collection, retrieve_similar_tickets

BASE=Path(__file__).resolve().parent.parent

def metrics(ids,relevant,k=5):
    relevant=set(relevant)
    hits=len(set(ids[:k]) & relevant)
    return {'precision_at_5':hits/k,'recall_at_5':hits/len(relevant) if relevant else 0,'mrr_at_5':next((1/i for i,x in enumerate(ids[:k],1) if x in relevant),0)}

def main():
    queries=json.loads((BASE/'data'/'retrieval_queries.json').read_text(encoding='utf-8'))
    collection=get_collection()
    ids=set(collection.get(include=[])['ids'])
    held={str(q['query_id']) for q in queries}
    if ids & held:
        raise RuntimeError('Evaluation leakage: rebuild with retrieval_history.csv before evaluating')
    if any(not set(q['relevant_ids'])<=ids for q in queries):
        raise RuntimeError('Index and evaluation relevance labels do not match')
    if not queries:
        raise RuntimeError('No evaluation queries')
    results=[]
    for mode in ('semantic','keyword','hybrid'):
        rows=[]
        for q in queries:
            start=time.perf_counter()
            retrieved=retrieve_similar_tickets(q['ticket'],mode=mode,collection=collection)
            values=metrics([r['ticket_id'] for r in retrieved],q['relevant_ids'])
            values.update(latency_ms=(time.perf_counter()-start)*1000,query_id=q['query_id'])
            rows.append(values)
        summary={k:sum(r[k] for r in rows)/len(rows) for k in ('precision_at_5','recall_at_5','mrr_at_5','latency_ms')}
        results.append({'mode':mode,'query_count':len(rows),'summary':summary,'details':rows})
        print(mode,summary)
    reports=BASE/'reports'; reports.mkdir(exist_ok=True)
    (reports/'nitha_retrieval_evaluation.json').write_text(json.dumps(results,indent=2),encoding='utf-8')

if __name__=='__main__': main()
