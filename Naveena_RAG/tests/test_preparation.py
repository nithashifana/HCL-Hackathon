from pathlib import Path
from src.prepare_history import prepare_history


def test_actual_dataset(tmp_path):
    source=Path(__file__).resolve().parents[1]/'data'/'it_tickets.csv'
    history, queries=prepare_history(source,tmp_path)
    assert len(history)==1760
    assert len(queries)==240
    ids=set(history.ticket_id)
    assert all(q['query_id'] not in ids for q in queries)
    assert all(set(q['relevant_ids']) <= ids for q in queries)
    assert (history.application==history.affected_service).all()
    assert history.symptoms.eq('').all()
