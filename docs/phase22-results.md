# Phase 22 verification

[Documentation index](README.md) | [Testing instructions](testing.md) | [Reviewer guide](demonstration.md)

## Reproducing the setup

A fresh local checkout on Windows used Python 3.13 in a new virtual environment and the existing embedding model cache. The first installation selected tokenizers 1.0.1. Chroma 1.5.9 failed during indexing because its tokenizer needed `enable_truncation`. With tokenizers 0.23.2 pinned in backend requirements, pip reported no dependency conflicts. Seeding produced 288 chunks from 125 authorities. The evaluation dry run planned 15 jobs.

## Checks performed

| Check | Observed result |
| --- | --- |
| Backend suite | 300 passed |
| Frontend | npm ci, lint and production build succeeded |
| Frontend state tests and production Chrome smoke test | 3 and 1 passed respectively |
| API inventory | All 15 documented method and path pairs matched FastAPI OpenAPI |
| Python example using an in-process test client | Registered a case, read registered status and deleted the fixture with HTTP 204 |
| Local browser trial | A three-round Ollama llama3:latest run reached the verdict using the simplified Lalita Kumari exercise |
| Moot Court | Opened the human Prosecution editor at each of the three levels |

The [gallery](assets/screenshots/README.md) identifies the separate records used for demonstration. The [figures](assets/diagrams/README.md) include editable source.

These checks establish local reproducibility within the environment above. Linux, macOS, a hosted deployment, live Groq and the full evaluation campaign remain outside this verification. A completed trial alone cannot establish legal accuracy.
