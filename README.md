# News Intelligence

Lightweight news discovery, crawling, and summarisation stack with a cleaner project base.

## Structure

- `core/`: shared config, Redis cache access, and logging
- `discovery/`: source fetchers, seriousness filtering, NER, and topic scoring
- `crawl/`: fetching, extraction, URL deduplication, and article pipeline
- `summariser/`: clustering and LLM-backed story summaries
- `scripts/`: manual utility scripts
- `tests/`: unit and opt-in integration tests

## Run the pipeline

```bash
python scripts/run_pipeline.py
```

## Tests

Unit tests:

```bash
pytest tests/test_seriousness.py
```

Integration tests:

```bash
$env:RUN_INTEGRATION_TESTS=1
pytest
```
