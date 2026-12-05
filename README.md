
# VoiceGuard
### AI Voice Agent Safety & Compliance Auditing Platform

VoiceGuard is a safety and compliance auditing platform that analyzes AI voice-agent transcripts to identify potential policy violations and sensitive information exposure.

It combines deterministic PII detection, configurable policy rules, risk scoring, invariant checks, persistent audit records, and a REST API with a Streamlit dashboard.

## Problem Statement

AI voice agents can unintentionally expose sensitive information or violate organizational policies during customer interactions.

VoiceGuard provides an auditable layer that evaluates conversation transcripts and produces structured safety findings.

## Key Features

- **Transcript validation:** Structured input validation using Pydantic.
- **PII detection:** Pattern-based detection of email addresses, phone numbers, PAN-like identifiers, and Aadhaar-like identifiers.
- **Policy engine:** YAML-based, versioned policy configuration with validation of required fields, severity, speaker applicability, and unique policy IDs.
- **Risk scoring:** Severity-weighted confidence scoring with a capped score of 100.
- **Audit outcomes:** SAFE, FLAGGED, REVIEW_REQUIRED, and PROCESSING_FAILED, with human-review indicators.
- **Customer data observations:** Separates detected customer PII observations from agent-side policy findings.
- **Idempotent persistence:** Uses input hashes and policy versions to prevent duplicate records for identical audit inputs.
- **REST API:** FastAPI endpoints for health checks, audit submission, and audit retrieval.
- **Dashboard:** Streamlit interface for submitting calls and viewing audit results.
- **Automated tests:** Unit, API, policy, and adversarial test coverage.

## Architecture

```text
          Voice Transcript
                 |
                 v
          Input Validation
                 |
                 v
           PII Detection
                 |
                 v
          Policy Evaluation
                 |
                 v
           Risk Scoring
                 |
                 v
         Audit Result
                 |
          +------+------+
          |             |
          v             v
       SQLite       FastAPI
                        |
                        v
                 Streamlit Dashboard
```

## Technology Stack

| Component | Technology |
|---|---|
| Language | Python |
| API | FastAPI |
| Data validation | Pydantic |
| PII detection | Python Regular Expressions |
| Policy configuration | YAML |
| Database | SQLite |
| ORM | SQLAlchemy |
| Dashboard | Streamlit |
| Testing | Pytest, Hypothesis |

## Project Structure

```text
voiceguard/
├── src/
│   └── voiceguard/
│       ├── api/
│       ├── detection/
│       ├── engine/
│       ├── ingestion/
│       ├── storage/
│       └── models.py
├── data/
│   └── policies/
├── dashboard/
│   └── app.py
├── tests/
├── benchmarks/
│   └── benchmark_audit.py
├── Dockerfile
├── pyproject.toml
├── requirements.lock
└── README.md
```

## Getting Started

### Requirements

- Python 3.13
- pip

### 1. Clone the repository

```bash
git clone https://github.com/avnikochar-30/VoiceGuard.git
cd VoiceGuard
```

### 2. Create a virtual environment

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
python -m pip install -e ".[dev]"
```

### 4. Configure the Python path

```powershell
$env:PYTHONPATH = "src"
```

### 5. Start the API

```powershell
python -m uvicorn voiceguard.api.main:app --host 127.0.0.1 --port 8000
```

API documentation:

http://127.0.0.1:8000/docs

Health endpoint:

http://127.0.0.1:8000/health

### 6. Start the dashboard

Open another terminal, activate the virtual environment, and run:

```powershell
python -m streamlit run dashboard/app.py
```

Dashboard:

http://localhost:8501

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Service health check |
| POST | `/audits` | Submit a transcript for auditing |
| GET | `/audits/{call_id}` | Retrieve the latest audit for a call |

## Risk Scoring

VoiceGuard uses severity-weighted confidence scoring.

| Severity | Weight |
|---|---:|
| CRITICAL | 100 |
| HIGH | 75 |
| MEDIUM | 40 |
| LOW | 15 |

The risk score is calculated using the maximum weighted finding:

`Risk Score = min(100, max(severity weight × confidence))`

## Safety Invariants

- Invalid transcript inputs are rejected by schema validation.
- Every generated finding must contain evidence and a policy reference.
- Every audit result records its policy version.
- Repeated submissions with the same call ID, input content, and policy version are handled idempotently.
- Processing errors result in PROCESSING_FAILED rather than SAFE.
- Customer PII observations are kept separate from agent policy violations.

## Testing

Run the automated test suite:

```powershell
python -m pytest -q
```

Latest local test result:

**44 passed, 1 warning**

## Performance Benchmark

Run:

```powershell
python benchmarks/benchmark_audit.py --iterations 1000
```

Latest local in-process benchmark:

| Metric | Result |
|---|---:|
| Operations | 1,000 |
| Average latency | 0.0178 ms |
| P50 latency | 0.0153 ms |
| P95 latency | 0.0349 ms |
| Throughput | 54,718.36 audits/sec |

These measurements cover the in-process audit engine only. They exclude database writes, HTTP requests, dashboard rendering, concurrency, and deployment overhead. The results should not be interpreted as production capacity.

## Limitations

- PII detection currently uses regular-expression patterns and does not establish whether an identifier is genuine.
- Agent-side PII matches are potential disclosure findings and require contextual review.
- The current policy engine uses deterministic rules rather than full semantic understanding.
- SQLite is intended for the prototype; larger deployments require production database and concurrency testing.
- The current implementation does not provide a complete production-grade adversarial prompt-injection classifier.

## Future Improvements

- Context-aware detection of policy violations.
- Multilingual transcript analysis.
- Advanced adversarial prompt-injection detection.
- Stronger privacy controls and evidence redaction.
- Concurrent load testing and scalable persistence.
- Human-review workflows and audit analytics.

## Project Status

Prototype implementation with automated tests, a REST API, persistent audit storage, a dashboard, and a local performance benchmark.
