"""Nitha's retrieval layer; reuses Naveena's persisted index without rebuilding it."""
from functools import lru_cache
import math
import re
import numpy as np

FILTER_FIELDS = {'application','affected_service','category','subcategory','environment','status','assignment_group','created_at'}

@lru_cache(maxsize=1)
def get_collection():
    import chromadb
    from src.similarity import CHROMA_PATH, COLLECTION_NAME
    return chromadb.PersistentClient(path=str(CHROMA_PATH)).get_collection(COLLECTION_NAME, embedding_function=None)

def tokens(text):
    return re.findall(r'[a-z0-9]+', str(text).lower())

def _field(record, key):
    if key in ('application','affected_service'):
        return record.get('application') or record.get('affected_service') or ''
    return record.get(key, '')

def _normal(value):
    return str(value or '').strip().casefold()

def _metadata_score(ticket, historical):
    fields = ['application','environment','category']
    active = [f for f in fields if _normal(_field(ticket,f))]
    if not active:
        return None
    return sum(_normal(_field(ticket,f)) == _normal(_field(historical,f)) for f in active) / len(active)

def _matches(record, filters):
    return all(_normal(_field(record,k)) == _normal(v) for k,v in filters.items() if v is not None and v != '')

def _keyword_scores(documents, query):
    # Standard positive-IDF BM25, small corpus; no additional library required.
    from collections import Counter
    docs = [Counter(tokens(d)) for d in documents]
    n = len(docs)
    lengths = [sum(d.values()) for d in docs]
    avg = sum(lengths) / n if n else 0
    scores = np.zeros(n, dtype=float)
    if not avg:
        return scores
    for term in set(tokens(query)):
        df = sum(term in d for d in docs)
        if not df:
            continue
        idf = math.log(1 + (n-df+0.5)/(df+0.5))
        for i,d in enumerate(docs):
            tf = d[term]
            if tf:
                scores[i] += idf * tf * 2.5 / (tf + 1.5*(0.25+0.75*lengths[i]/avg))
    maximum = scores.max(initial=0)
    return scores/maximum if maximum else scores

def retrieve_similar_tickets(ticket, filters=None, top_k=5, mode='hybrid', *, collection=None, embed=None, text_builder=None):
    """Return historical metadata and scores. Ranking score is not probability."""
    if mode not in {'semantic','keyword','hybrid'}:
        raise ValueError('Unknown retrieval mode')
    filters = filters or {}
    if set(filters)-FILTER_FIELDS:
        raise ValueError(f'Unsupported filters: {set(filters)-FILTER_FIELDS}')
    if top_k <= 0:
        return []
    if text_builder is None or embed is None:
        from src.similarity import prepare_text, generate_embeddings
        text_builder = text_builder or prepare_text
        embed = embed or generate_embeddings
    text = text_builder(ticket)
    if not text.strip():
        return []
    collection = collection if collection is not None else get_collection()
    if not collection.count():
        return []
    # Read the small persisted corpus once per request; exact cosine reranking
    # ensures keyword-only candidates are not dropped by a vector shortlist.
    data = collection.get(include=['documents','metadatas','embeddings'])
    indices = [i for i,m in enumerate(data['metadatas']) if str(data['ids'][i]) != str(ticket.get('ticket_id') or '') and _normal(m.get('status'))=='resolved' and m.get('resolution') and _matches(m,filters)]
    if not indices:
        return []
    docs = [data['documents'][i] for i in indices]
    sem = np.zeros(len(indices))
    if mode != 'keyword':
        q = np.asarray(embed([text]), dtype=float)[0]
        vectors = np.asarray(data['embeddings'],dtype=float)[indices]
        norms = np.linalg.norm(vectors,axis=1)*np.linalg.norm(q)
        sem = np.divide(vectors@q,norms,out=np.zeros(len(indices)),where=norms>0)
        sem = np.clip(sem,-1,1)
    kw = _keyword_scores(docs,text) if mode != 'semantic' else np.zeros(len(indices))
    results=[]
    for j,i in enumerate(indices):
        m = dict(data['metadatas'][i]); meta = _metadata_score(ticket,m)
        if mode == 'semantic':
            score=float(sem[j])
        elif mode == 'keyword':
            score=float(kw[j])
        else:
            score=(.6*max(0,float(sem[j]))+.25*float(kw[j]))/.85 if meta is None else .6*max(0,float(sem[j]))+.25*float(kw[j])+.15*meta
        m.update(ticket_id=data['ids'][i],semantic_score=float(sem[j]),keyword_score=float(kw[j]),metadata_score=meta,similarity_score=float(score),evidence_excerpt=m['resolution'])
        results.append(m)
    return sorted(results,key=lambda r:(-r['similarity_score'],r['ticket_id']))[:top_k]
