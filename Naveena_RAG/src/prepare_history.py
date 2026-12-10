"""Adapt the team CSV without changing the existing retrieval engine."""
import argparse
import json
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent


def prepare_history(source, output_dir):
    df = pd.read_csv(source, dtype=str).fillna('')
    required = {'ticket_id','title','description','affected_service','scenario_id','category','subcategory','status','resolution','root_cause','environment','assignment_group','created_at'}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f'Missing columns: {sorted(missing)}')
    if df.ticket_id.eq('').any() or df.ticket_id.duplicated().any():
        raise ValueError('Ticket IDs must be nonempty and unique')
    df = df[df.status.str.lower().eq('resolved') & df.resolution.str.strip().ne('')].copy()
    if df.empty or df.scenario_id.eq('').any():
        raise ValueError('Resolved history and scenario labels are required')
    df['application'] = df['affected_service']
    df['symptoms'] = ''  # No independent symptom field supplied.
    df['incident_group_id'] = df['scenario_id']  # Scenario family, not verified duplicate incident.
    # Do not invent a resolution_code: the original resolution text is evidence.
    df['created_at'] = pd.to_datetime(df.created_at, errors='raise').dt.strftime('%Y-%m-%d')
    # Deterministic within-scenario split: 5 held-out queries per scenario.
    held = df.groupby('scenario_id', group_keys=False).sample(n=5, random_state=42)
    history = df.drop(held.index).sort_values('ticket_id')
    assert not set(history.ticket_id) & set(held.ticket_id)
    relevant = history.groupby('scenario_id').ticket_id.apply(list).to_dict()
    fields = ['ticket_id','title','description','symptoms','application','environment','error_code']
    queries = [{'query_id': row['ticket_id'], 'ticket': {k:row[k] for k in fields if k in row}, 'relevant_ids': relevant[row['scenario_id']]} for row in held.to_dict('records')]
    output_dir = Path(output_dir); output_dir.mkdir(parents=True, exist_ok=True)
    history.to_csv(output_dir/'retrieval_history.csv', index=False)
    df.to_csv(output_dir/'retrieval_full_history.csv', index=False)
    (output_dir/'retrieval_queries.json').write_text(json.dumps(queries, indent=2), encoding='utf-8')
    print(f'Historical records: {len(history)}; held-out queries: {len(queries)}; full history: {len(df)}')
    return history, queries

if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--dataset', default=BASE_DIR/'data'/'it_tickets.csv'); p.add_argument('--output', default=BASE_DIR/'data'); a=p.parse_args()
    prepare_history(a.dataset,a.output)
