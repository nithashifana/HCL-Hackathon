from src.similarity import BASE_DIR, load_dataset, prepare_text, generate_embeddings, build_index
import pytest

def test_ingestion():
    df=load_dataset(BASE_DIR/'data'/'retrieval_full_history.csv')
    assert len(df)==2000
    assert df.ticket_id.is_unique
    assert df.application.eq(df.affected_service).all()

def test_text():
    assert prepare_text({'title':' VPN  issue ','description':'Login failed','resolution':'secret'})=='VPN issue. Login failed'

def test_empty_embeddings():
    assert generate_embeddings([]).shape==(0,384)

def test_real_index(tmp_path):
    pytest.importorskip('chromadb')
    pytest.importorskip('sentence_transformers')
    import chromadb
    df=load_dataset(BASE_DIR/'data'/'retrieval_full_history.csv').head(3)
    csv=tmp_path/'sample.csv'; df.to_csv(csv,index=False)
    path=tmp_path/'db'
    assert build_index(csv,path)==3
    c=chromadb.PersistentClient(path=str(path)).get_collection('it_tickets',embedding_function=None)
    assert c.count()==3
    assert c.get(include=['embeddings'])['embeddings'].shape==(3,384)
