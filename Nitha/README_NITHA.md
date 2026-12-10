# AlgoNova — Nitha's RAG intelligence module

This is an overlay for the existing HCL-Hackathon/Naveena_RAG directory, not a replacement for Naveena's dataset or code. Extract at the HCL-Hackathon root. Existing src/similarity.py, prepare_history.py, build_index.py, verify_index.py, data files and models are required and are deliberately not included. Back up any existing Nitha files before replacing them. Run commands from Naveena_RAG in your existing environment.

## Setup (Git Bash)

```bash
cd Naveena_RAG
python -m pip install -r requirements_retrieval.txt
python -m src.prepare_history
python -m src.build_index --dataset data/retrieval_history.csv
python -m src.verify_index --dataset data/retrieval_history.csv
python -m pytest tests/test_nitha_rag.py -v
python -m src.demo_rag --title 'VPN authentication issue' --description 'Unable to connect after changing password'
python -m src.evaluate_rag
```

If you already built and verified the evaluation index, do not rebuild unnecessarily. The default demo uses the existing database; results depend on the actual indexed data. The evaluation refuses to run if held-out query IDs are indexed. For the final demo only, rebuild using data/retrieval_full_history.csv, verify with the same path and restart running consumers. Do not report full-index evaluation as held-out performance.

## LLM setup (optional, requires team-approved provider)

The resolver supports an OpenAI-compatible chat-completions endpoint. Set its base URL (including /v1 if applicable), model name and, if required, key in your terminal environment. Do not commit keys. Example for an already running local compatible provider (model name must be replaced with your installed model):

```bash
export RAG_LLM_BASE_URL=http://localhost:11434/v1
export RAG_LLM_MODEL=YOUR_INSTALLED_MODEL
```

For an approved remote provider, set the provider's actual compatible base URL and model, and supply RAG_LLM_API_KEY privately if required. Only send synthetic or approved non-sensitive records to external providers. Without a configured endpoint, the module returns a clearly labeled extractive fallback for sufficient evidence; it does not pretend that an LLM was called. For an empty or invalid selection, it escalates. The LLM selects IDs, not arbitrary new remediation steps; Python renders the exact cited historical text.

## Integration contract

From within Naveena_RAG (or when this directory is on the Python import path):

```python
from src.resolver import analyze_rag
result = analyze_rag(ticket, classification, filters=None, top_k=5)
```

The result has classification, similar_tickets, recommendation, validation_result. Individual functions retain names retrieve_similar_tickets, generate_resolution, validate_evidence. Agree the import root and JSON keys with Anshad and Pratyusha before merging; their current code was not available for inspection. Do not rename or overwrite Naveena's similarity.py. A failed validation clears displayed recommendation steps. All cases require analyst review.

## Design and limitations

- Uses existing normalized MiniLM vectors in ChromaDB. Exact cosine over persisted eligible records plus BM25 and soft metadata matching (0.60/0.25/0.15; redistributes metadata weight if unavailable). Small-corpus full scan, not approximate nearest-neighbor query; filters are exact, case-insensitive. No automatic hard filter on predicted category. Only resolved evidence; active-ticket duplicate detection not covered.
- Evidence gate: minimum cosine 0.55 and two distinct ticket IDs; conservative lexical consistency across qualifying matches, known service match, exact citation excerpt and supported actions. The gate is a heuristic, not a calibrated probability or semantic entailment guarantee. Different wording can cause unnecessary escalation; distinct synthetic ticket IDs are not necessarily independent evidence. No resolution_code assumed. No arbitrary generated steps; no automatic remediation.
- Scenario relevance labels are synthetic proxies, not verified duplicates. Held-out query IDs are checked, but template leakage may remain. Evaluate against corrected shared splits if team adopts them.
- Tests use controlled fixtures and fake embeddings/collection; they check logic, not live retrieval accuracy. Live model, ChromaDB, LLM and integration must be verified locally. No actual historical dataset was available in the packaging runtime.
