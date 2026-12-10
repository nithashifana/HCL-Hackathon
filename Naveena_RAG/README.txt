ALGONOVA — NAVEENA: RAG KNOWLEDGE BASE
Merge into your project root. Back up similarity.py first: this version contains ingestion/indexing only, not retrieval. If you already have retrieval code, preserve it separately and merge with the team.
Activate your existing virtual environment. Run:
  python -m pip install -r requirements_retrieval.txt
  python -m src.prepare_history
  python -m src.build_index
  python -m src.verify_index
  python -m pytest tests -v
Default index: all 2000 resolved synthetic tickets. Evaluation-only alternative:
  python -m src.build_index --dataset data/retrieval_history.csv
  python -m src.verify_index --dataset data/retrieval_history.csv
Rebuild full index for demo. Rebuilding replaces the named collection; stop consumers first. Do not evaluate held-out queries against full index.
Handoff: src.similarity exports prepare_text, generate_embeddings, load_dataset, build_index, CHROMA_PATH, COLLECTION_NAME, MODEL_NAME. Chroma collection it_tickets uses explicit normalized 384-dimensional MiniLM vectors, cosine distance, original ticket IDs, problem text, and original metadata plus application and incident_group_id aliases. No invented resolution_code; symptoms absent in source. No retrieval/ranking or LLM generation included. Scenario-based evaluation labels are synthetic proxies; similar wording may recur across split. Date preparation currently normalizes created_at to calendar date. No production access controls.
The actual model/index must be generated locally: dependencies and model download unavailable in packaging environment. No prebuilt database or fabricated embeddings included.
