# LegalArena backend

Run commands here in the [configured Python environment](../docs/installation.md). Relative database paths resolve from the working directory. Keep the FastAPI process single-worker. The frontend runs separately.

```sh
python -m app.rag.seed
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Seed a fresh index once before live use. Check [health](http://127.0.0.1:8000/health) and [development API docs](http://127.0.0.1:8000/docs). The runner and scoring scripts are command-line tools. They do not require a running web server.

| Task | Guide |
| --- | --- |
| Configure inference and storage | [Installation](../docs/installation.md) |
| Register, stream and resume | [API](../docs/api_reference.md) |
| Update legal authorities | [Retrieval](../docs/rag_design.md) |
| Run regression tests | [Testing](../docs/testing.md) |
| Measure benchmark outcomes | [Evaluation](../docs/evaluation.md) |
| Diagnose timeouts and usage | [Monitor](../docs/observability.md) |
