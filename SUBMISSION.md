# Problem 4 – AI Voice Agent Safety & Invariant Verification

**Candidate Name:** Avni Kochar  
**Institution & Roll Identifier:** VIT Chennai | 23BAI1495  
**GitHub Repository Link:** https://github.com/avnikochar-30/VoiceGuard  
**Target Commit Hash:** 85d1312de25f2e632ced871084a8af20cf677e03

## 1. Problem Definition

AI voice agents can unintentionally disclose sensitive customer information or violate organizational policies during conversations. At the scale of 100,000 daily calls, manual auditing becomes difficult and inconsistent.

VoiceGuard is a deterministic auditing framework that validates voice-agent transcripts, detects potential PII exposure, evaluates configurable policies, calculates risk scores, and maintains traceable audit records.

## 2. Solution Approach with Use Case

1. An auditor submits a call ID and structured conversation transcript through the dashboard or REST API.
2. Pydantic validates the input structure and required fields.
3. The detection engine identifies email addresses, phone numbers, PAN-like identifiers, and Aadhaar-like identifiers.
4. Customer-side PII is recorded as an observation, while agent-side matches are evaluated against configured policy rules.
5. The audit engine calculates a risk score and produces a structured result.
6. Results are stored in SQLite and can be retrieved through the dashboard or API.

Deterministic regular-expression detection and YAML policies were selected for predictable, explainable results and easier validation. Contextual interpretation is retained as a future improvement.

## 3. User Interface Design

The Streamlit dashboard provides:
- Overview with audit statistics, KPI cards, and visual summaries.
- New Audit interface for structured transcript submission.
- Audit Explorer for searching, filtering, and inspecting stored results.
- Risk scores, policy references, severity indicators, and masked PII findings.

FastAPI provides the backend interface between audit submissions and persistent storage.

## 4. System Architecture & Technical Approach

The processing pipeline is:

**Transcript → Pydantic Validation → PII Detection → Policy Evaluation → Risk Scoring → Audit Result → SQLite Persistence**

Technology stack: Python 3.13, FastAPI, Pydantic, SQLAlchemy, SQLite, YAML, Streamlit, Pytest, and Hypothesis.

PII detection uses pattern-based matching. Policy configurations are versioned YAML files validated for required fields, severity, speaker applicability, and unique policy IDs.

Risk scoring uses the maximum severity-weighted confidence:

**Risk = min(100, max(weight × confidence))**

Severity weights are CRITICAL = 100, HIGH = 75, MEDIUM = 40, and LOW = 15.

Input hashes and policy versions support idempotent audit persistence.

## 5. Invariants, Concurrency & Edge Conditions

The implementation enforces:
- Invalid transcript structures are rejected through schema validation.
- Findings contain evidence and policy references.
- Every audit result records its policy version.
- Processing failures produce PROCESSING_FAILED rather than SAFE.
- Customer PII observations remain separate from agent-side violations.
- Repeated submissions with the same call ID, input content, and policy version are handled idempotently.

The automated suite contains 44 tests covering models, PII detection, policy validation, audit logic, API behaviour, and adversarial inputs. SQLite uniqueness constraints protect duplicate audit records. Production-scale concurrent processing has not yet been load-tested.

## 6. Empirical Benchmarks & Performance Metrics

A local in-process benchmark executed 1,000 audit operations.

| Metric | Result |
|---|---:|
| Average latency | 0.0178 ms |
| P50 latency | 0.0153 ms |
| P95 latency | 0.0349 ms |
| Maximum latency | 0.2110 ms |
| Throughput | 54,718.36 operations/sec |

Environment: Windows development environment, Python 3.13.7, 1,000 benchmark iterations. The benchmark measures the local audit engine only; it excludes API, database, network, dashboard, and concurrent execution overhead. Hardware specifications were not recorded. These results are not production throughput guarantees.

Automated test result: 44 passed, 1 warning.

## 7. Trade-Off Analysis & Scalability Limits

Regular expressions and deterministic rules provide explainability and low processing overhead but cannot fully interpret conversational context. SQLite simplifies prototype deployment but may introduce write contention under high concurrency.

At 10× workload, database writes, synchronous API processing, and single-instance execution are expected bottlenecks. Proposed improvements include PostgreSQL, asynchronous task queues, horizontally scaled API instances, and distributed audit workers.

The current prototype has not demonstrated 100,000-call daily capacity or production-scale concurrency.

## 8. AI Assistance Audit Log

**AI tool used:** ChatGPT.

ChatGPT assisted with architecture brainstorming, code generation, debugging, test design, dashboard styling, and documentation.

One incorrect assumption during development was that speaker labels pasted into transcript text would automatically determine structured speaker roles. Dashboard testing revealed that the form required explicit speaker selection for each transcript segment. The input contract was inspected, and the test procedure was corrected to assign CUSTOMER and AGENT roles through the structured interface. Subsequent tests verified SAFE and FLAGGED outcomes.

All implementation decisions and test results were reviewed through execution and manual verification. The candidate remains responsible for understanding and defending the submitted system.