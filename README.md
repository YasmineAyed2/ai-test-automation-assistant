# ADO → Playwright Spec Generator

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.x-000000?logo=flask&logoColor=white)
![Azure OpenAI](https://img.shields.io/badge/Azure%20OpenAI-0078D4?logo=microsoftazure&logoColor=white)
![MCP](https://img.shields.io/badge/MCP-Azure%20DevOps-8A2BE2)
![Playwright](https://img.shields.io/badge/Playwright-TypeScript-2EAD33?logo=playwright&logoColor=white)

<!-- Add a screenshot of the UI here: ![UI](docs/screenshot.png) -->

## Overview

Manual test cases in Azure DevOps are slow to turn into automated tests. This project closes that gap: enter a test case ID, and an LLM agent reads the work item through the **Azure DevOps MCP server** and generates a ready-to-review **Playwright (TypeScript)** spec.

A small web UI wraps the pipeline. It shows the generated code with syntax highlighting, lets an engineer review and edit it, and saves the result, so a human always stays in the loop before a generated test is trusted.

## Technologies Used

| Area | Technology |
|------|------------|
| Backend | Python 3.11, Flask, Gunicorn |
| AI | Azure OpenAI (chat completions) |
| Azure DevOps access | [Model Context Protocol](https://modelcontextprotocol.io) with `@azure-devops/mcp` (run via Node.js 20+ / `npx`) |
| Generated output | Playwright Test (`@playwright/test`), TypeScript |
| Frontend | Vanilla JavaScript (ES modules), CSS, highlight.js |
| Quality | pytest, Ruff |
| CI/CD & packaging | Azure Pipelines, Docker |

## Features

- **One-click spec generation:** enter a test case ID and get a complete Playwright spec built from the work item's title, description, steps (action and expected result) and acceptance criteria.
- **Opinionated, reviewable prompt:** the system prompt lives in [`spec_generator/prompts/system_prompt.md`](spec_generator/prompts/system_prompt.md). It enforces role/label-first locators, explicit assertions for every business outcome, no `try/catch` that hides failures, and a single end-to-end test per user journey.
- **Human-in-the-loop review:** edit the generated code in the browser, then **Save & Mark Reviewed**. Each spec shows a *Pending review* or *Reviewed* badge.
- **Session history:** every spec generated in the browser session stays in the explorer panel for quick switching.
- **Developer-friendly viewer:** syntax highlighting, one-click copy and download.
- **Persistent MCP session:** one long-lived Azure DevOps MCP connection, started in the background at boot and restarted automatically if it dies, instead of spawning a process per request.
- **Safe by design:** secrets come only from the environment, filenames are validated against an allow-list pattern, request size is capped, error responses never leak internals, and all UI content is rendered as text (no HTML injection from work item titles).
- **Production basics:** app factory, layered architecture, logging, `/health` endpoint, CI pipeline with lint and tests, Dockerfile.

## How It Works

```mermaid
sequenceDiagram
    actor QA as QA engineer
    participant UI as Browser UI
    participant API as Flask API
    participant MCP as Azure DevOps MCP server
    participant LLM as Azure OpenAI
    participant FS as generated_specs/

    QA->>UI: Enter test case ID
    UI->>API: POST /api/specs
    API->>MCP: wit_get_work_item(id)
    MCP-->>API: Title, description, steps, acceptance criteria
    API->>LLM: System prompt + work item
    LLM-->>API: Playwright TypeScript
    API->>FS: Save TC-ID-slug.spec.ts
    API-->>UI: Spec and metadata
    QA->>UI: Review and edit
    UI->>API: PUT /api/specs/filename
    API->>FS: Overwrite with reviewed spec
```

1. **Fetch:** `AdoMcpClient` asks the Azure DevOps MCP server for the work item. The MCP SDK is asynchronous while Flask is synchronous, so the session runs on a dedicated background thread and exposes a simple blocking method.
2. **Prepare:** the work item is cleaned (HTML stripped, ADO steps XML turned into a numbered action / expected-result list) and combined with the system prompt.
3. **Generate:** `SpecGenerator` calls Azure OpenAI and removes any markdown fences the model adds despite instructions.
4. **Persist:** `SpecRepository` writes `generated_specs/TC-<id>-<slug>.spec.ts` atomically.
5. **Review:** the engineer edits and saves; the file is overwritten only if its name matches the generated naming scheme and it already exists.

### Project structure

```text
.
├── spec_generator/
│   ├── __init__.py            # create_app() application factory
│   ├── config.py              # Settings loaded from environment variables
│   ├── routes.py              # HTTP layer: parsing, responses, error mapping
│   ├── models.py              # WorkItem, GeneratedSpec, HTML/steps cleaning
│   ├── exceptions.py          # Domain errors (mapped to HTTP codes in one place)
│   ├── services/
│   │   ├── spec_service.py    # Use cases: fetch -> generate -> persist
│   │   ├── ado_client.py      # Azure DevOps MCP session (background thread)
│   │   ├── spec_generator.py  # Azure OpenAI call
│   │   ├── prompt_builder.py  # Builds chat messages
│   │   └── spec_repository.py # Safe file persistence
│   ├── prompts/system_prompt.md
│   ├── static/{css,js}/       # Stylesheet and ES-module frontend
│   └── templates/index.html
├── tests/                     # pytest: unit, route and integration tests (no Azure needed)
│   ├── integration/           # MCP client against a fake MCP server
│   └── fakes/
├── examples/sample.spec.ts    # Example of generated output
├── wsgi.py                    # Entry point (Gunicorn / local dev)
├── azure-pipelines.yml        # Lint, test, package, deploy
├── Dockerfile
└── .env.example
```

## Running the Project

### Prerequisites

- Python 3.11+
- Node.js 20+ (the MCP server is started with `npx`)
- Azure CLI, signed in with `az login` (the MCP server authenticates with your Azure CLI identity)
- An Azure OpenAI resource with a chat model deployment

### Setup

```bash
git clone https://github.com/YasmineAyed2/ado-playwright-spec-generator.git
cd ado-playwright-spec-generator

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt

cp .env.example .env             # then fill in your values
az login
```

### Configuration

| Variable | Required | Description |
|----------|:--------:|-------------|
| `ADO_ORG` | yes | Azure DevOps organization name |
| `ADO_PROJECT` | yes | Azure DevOps project that holds the test cases |
| `AZURE_OPENAI_ENDPOINT` | yes | e.g. `https://your-resource.openai.azure.com/` |
| `AZURE_OPENAI_API_KEY` | yes | Azure OpenAI API key |
| `AZURE_OPENAI_DEPLOYMENT` | yes | Name of the chat model deployment |
| `AZURE_OPENAI_API_VERSION` | no | Defaults to `2024-10-21` |
| `ADO_MCP_AUTH` | no | Authentication mode for the MCP server, defaults to `azcli` |
| `SPEC_OUTPUT_DIR` | no | Output folder, defaults to `generated_specs` |

### Run

```bash
python wsgi.py
```

Open <http://localhost:5000>, enter a test case ID and click **Generate**. The spec is also written to `generated_specs/`.

To run a generated spec, place it in a Playwright project (or point its `testDir` at `generated_specs/`) and run `npx playwright test`. Always review generated tests before relying on them.

### API

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/specs` | Body `{"test_case_id": "183444"}`. Generates and saves a spec, returns `201`. |
| `PUT` | `/api/specs/<filename>` | Body `{"spec": "..."}`. Saves a reviewed spec. |
| `GET` | `/health` | Liveness probe. |

Errors are always JSON (`{"error": "..."}`): `400` invalid input, `404` test case or file not found, `502` Azure DevOps or Azure OpenAI unavailable.

### Tests and linting

```bash
pytest              # unit, route and integration tests (a fake MCP server stands in for Azure DevOps)
ruff check .        # lint
ruff format .       # format
```

### Docker

```bash
docker build -t ado-playwright-spec-generator .
docker run --rm -p 8000:8000 --env-file .env ado-playwright-spec-generator
```

### Deployment notes

- Production command: `gunicorn --worker-class gthread --threads 4 --timeout 600 wsgi:app`. Keep a **single worker process**, because each process owns one MCP subprocess.
- The app has **no built-in authentication** and reads Azure DevOps with the server's own identity. Run it locally or behind your organization's authentication, and never expose it publicly.
- In the cloud, `az login` is not available. Use a mode supported by `@azure-devops/mcp` through `ADO_MCP_AUTH` (see its documentation), and store secrets in App Service settings or Key Vault.
