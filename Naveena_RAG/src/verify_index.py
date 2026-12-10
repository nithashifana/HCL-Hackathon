import argparse
import numpy as np
from src.similarity import BASE_DIR, CHROMA_PATH, COLLECTION_NAME, MODEL_NAME, load_dataset

def verify(dataset):
    import chromadb
    expected = set(load_dataset(dataset).ticket_id)
    collection = chromadb.PersistentClient(path=str(CHROMA_PATH)).get_collection(COLLECTION_NAME, embedding_function=None)
    assert collection.count() == len(expected)
    assert collection.metadata['embedding_model'] == MODEL_NAME
    seen = set()
    for offset in range(0,len(expected),128):
        batch = collection.get(limit=128,offset=offset,include=['embeddings','documents','metadatas'])
        seen.update(batch['ids'])
        vectors = np.asarray(batch['embeddings'])
        assert vectors.shape == (len(batch['ids']),384)
        assert np.isfinite(vectors).all()
        assert np.allclose(np.linalg.norm(vectors,axis=1),1,atol=1e-4)
        assert all(d and m['resolution'] and m['status'].lower()=='resolved' and m['ticket_id']==i for i,d,m in zip(batch['ids'],batch['documents'],batch['metadatas']))
    assert seen == expected
    print(f'Verified {len(seen)} persisted tickets, 384 dimensions, metadata and IDs.')

if __name__ == '__main__':
    p=argparse.ArgumentParser(); p.add_argument('--dataset',default=BASE_DIR/'data'/'retrieval_full_history.csv'); verify(p.parse_args().dataset)
