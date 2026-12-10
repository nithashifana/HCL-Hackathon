import numpy as np
from src.retrieval import retrieve_similar_tickets
from src.resolver import generate_resolution
from src.validator import validate_evidence
from src.evaluate_rag import metrics

def record(id, resolution='Check VPN credentials.', score=.9, app='VPN', root='Cached credentials'):
    return {'ticket_id':id,'title':'VPN error','description':'VPN login error','status':'Resolved','application':app,'root_cause':root,'resolution':resolution,'semantic_score':score}

def evidence(): return [record('A'),record('B')]

def test_strong():
    rows=evidence(); result=generate_resolution({}, {}, rows, selector=lambda *args:['A','B'])
    assert result['generation_mode']=='llm_evidence_selection'
    assert validate_evidence({}, {},rows,result)['decision']=='recommend'

def test_weak():
    rows=[record('A',score=.2),record('B',score=.3)]
    result=generate_resolution({}, {}, rows)
    assert not result['resolution_steps']
    assert validate_evidence({}, {}, rows,result)['decision']=='escalate'

def test_conflicting():
    rows=[record('A'),record('B',resolution='Replace network adapter.',root='Adapter fault')]
    result=generate_resolution({}, {},rows)
    assert validate_evidence({}, {},rows,result)['decision']=='escalate'

def test_bad_citation():
    rows=evidence(); result=generate_resolution({}, {},rows,selector=lambda *args:['Z'])
    assert validate_evidence({}, {},rows,result)['decision']=='escalate'

def test_unsupported_action():
    rows=evidence(); result=generate_resolution({}, {},rows,selector=lambda *args:['A'])
    result['resolution_steps'].append('Invented action')
    assert validate_evidence({}, {},rows,result)['decision']=='escalate'

def test_fallback():
    def offline(*args): raise OSError('Offline')
    rows=evidence(); result=generate_resolution({}, {},rows,selector=offline)
    assert result['generation_mode']=='extractive_fallback'
    assert validate_evidence({}, {},rows,result)['decision']=='recommend'

class FakeCollection:
    def count(self): return 3
    def get(self,include): return {'ids':['A','B','C'],'documents':['VPN credential error','VPN login','Printer paper jam'],'embeddings':np.array([[1,0],[.9,.1],[0,1]]),'metadatas':[record('A'),record('B'),record('C',app='Printer')]}

def retrieve(ticket,**kwargs):
    return retrieve_similar_tickets(ticket,collection=FakeCollection(),embed=lambda texts:[[1,0]],text_builder=lambda t:t.get('title',''),**kwargs)

def test_rank():
    rows=retrieve({'title':'VPN credential error','application':'VPN'})
    assert rows[0]['ticket_id']=='A'
    assert rows[-1]['ticket_id']=='C'

def test_filter_and_self_exclusion():
    rows=retrieve({'title':'VPN login','ticket_id':'A'},filters={'application':'VPN'})
    assert [r['ticket_id'] for r in rows]==['B']

def test_empty_query(): assert retrieve({})==[]

def test_metrics():
    assert metrics(['A','X','B'],['A','B','C'])=={'precision_at_5':.4,'recall_at_5':2/3,'mrr_at_5':1}
