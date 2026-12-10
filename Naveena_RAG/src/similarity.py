"""Ingestion, embeddings and persistent index. Retrieval is intentionally separate."""
import re
from pathlib import Path
from functools import lru_cache
import pandas as pd
import numpy as np

BASE_DIR = Path(__file__).resolve().parent.parent
CHROMA_PATH = BASE_DIR / 'models' / 'chroma_db'
COLLECTION_NAME = 'it_tickets'
MODEL_NAME = 'all-MiniLM-L6-v2'
TEXT_FIELDS = ('title', 'description', 'symptoms')

def clean_text(value):
    return '' if value is None else re.sub(r'\s+', ' ', str(value)).strip()

def prepare_text(ticket):
    return '. '.join(x for x in (clean_text(ticket.get(k, '')) for k in TEXT_FIELDS) if x)

def load_dataset(dataset_path):
    df = pd.read_csv(dataset_path, dtype=str).fillna('')
    df.columns = df.columns.str.strip()
    required = {'ticket_id','title','description','status','resolution'}
    if required - set(df):
        raise ValueError(f'Missing columns: {sorted(required-set(df))}')
    df = df.apply(lambda c: c.map(clean_text))
    df = df[df.status.str.lower().eq('resolved') & df.ticket_id.ne('') & df.resolution.ne('')].copy()
    if df.ticket_id.duplicated().any():
        raise ValueError('Duplicate ticket IDs')
    if 'application' not in df and 'affected_service' in df:
        df['application'] = df['affected_service']
    if 'incident_group_id' not in df and 'scenario_id' in df:
        df['incident_group_id'] = df['scenario_id']
    df = df[df.apply(lambda r: bool(prepare_text(r)), axis=1)].reset_index(drop=True)
    if df.empty:
        raise ValueError('No valid resolved tickets')
    return df

@lru_cache(maxsize=1)
def get_embedding_model():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(MODEL_NAME)

def generate_embeddings(texts):
    if not texts:
        return np.empty((0,384), dtype=np.float32)
    vectors = np.asarray(get_embedding_model().encode(texts, normalize_embeddings=True, convert_to_numpy=True, show_progress_bar=False, batch_size=32), dtype=np.float32)
    if vectors.shape != (len(texts),384) or not np.isfinite(vectors).all() or not np.allclose(np.linalg.norm(vectors,axis=1),1,atol=1e-4):
        raise ValueError('Invalid embeddings')
    return vectors

def build_index(dataset_path, db_path=CHROMA_PATH, collection_name=COLLECTION_NAME):
    import chromadb
    df = load_dataset(dataset_path)
    records = df.to_dict('records')
    documents = [prepare_text(r) for r in records]
    # Finish embedding before replacing an existing collection.
    vectors = np.concatenate([generate_embeddings(documents[i:i+128]) for i in range(0,len(records),128)])
    client = chromadb.PersistentClient(path=str(db_path))
    names = [c if isinstance(c,str) else c.name for c in client.list_collections()]
    if collection_name in names:
        client.delete_collection(collection_name)
    collection = client.create_collection(name=collection_name, configuration={'hnsw':{'space':'cosine'}}, embedding_function=None, metadata={'embedding_model':MODEL_NAME,'embedding_dimension':384})
    for i in range(0,len(records),128):
        batch = records[i:i+128]
        collection.add(ids=[r['ticket_id'] for r in batch], documents=documents[i:i+128], embeddings=vectors[i:i+128].tolist(), metadatas=batch)
    if collection.count()!=len(records):
        raise RuntimeError('Index count mismatch')
    print(f'Embedding shape: {vectors.shape}')
    print(f'Total indexed tickets: {collection.count()}')
    print(f'Persistent index: {db_path}')
    return collection.count()
