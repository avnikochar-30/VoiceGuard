
# VoiceGuard — Problem 4 Submission
## AI Voice Agent Safety & Invariant Verification

### 1. Problem Understanding

AI voice agents interact with customers through natural conversations, creating risks such as accidental exposure of personally identifiable information (PII) and violations of organizational policies.

VoiceGuard addresses this problem by providing an auditable safety layer that analyzes voice-agent transcripts, identifies potential violations, evaluates risk, and generates structured audit results.

### 2. Proposed Solution

VoiceGuard uses a modular, rule-driven architecture consisting of:

1. **Input Validation:** Pydantic validates transcript structure, identifiers, timestamps, and speaker information.
2. **PII Detection:** Regular-expression patterns identify email addresses, phone numbers, PAN-like identifiers, and Aadhaar-like identifiers.
3. **Policy Evaluation:** A YAML-based policy engine evaluates detected information against versioned rules, including speaker applicability and severity.
4. **Risk Scoring:** Findings receive severity-weighted confidence scores, capped at 100.
5. **Invariant Verification:** Findings require evidence and policy references. Processing errors produce a failure status rather than a SAFE result.
6. **Persistence:** SQLAlchemy and SQLite store audit results. A unique combination of call ID, input hash, and policy version supports idempotent processing.
7. **Access and Visualization:** FastAPI exposes audit operations, while Streamlit provides an interactive dashboard.

### 3. Engineering Decisions

The implementation prioritizes deterministic and explainable checks for critical policy decisions.

Customer-side PII detections are stored as observations, separately from agent-side policy findings. This avoids treating every customer disclosure as an agent violation.

Policy configuration is validated at initialization. Invalid YAML, missing fields, duplicate policy IDs, unsupported severities, and invalid speaker values are rejected.

Audit outcomes distinguish SAFE, FLAGGED, and PROCESSING_FAILED. Processing failures require human review and are never represented as successful safe outcomes.

Identical inputs under the same policy version reuse existing audit records, while changed inputs or policy versions can produce separate records.

### 4. Technology Stack

- Python 3.13
- FastAPI
- Pydantic
- SQLAlchemy and SQLite
- PyYAML
- Streamlit
- Pytest and Hypothesis

### 5. Testing and Performance

The implementation currently passes 44 automated tests covering models, PII detection, policy validation, audit processing, API behavior, and adversarial input cases.

A local benchmark of 1,000 in-process audit operations reported:

| Metric | Result |
|---|---:|
| Average latency | 0.0178 ms |
| P50 latency | 0.0153 ms |
| P95 latency | 0.0349 ms |
| Throughput | 54,718.36 audits/second |

The benchmark measures the audit engine only. It excludes database operations, HTTP overhead, concurrency, and deployment infrastructure; therefore, it is not a production throughput measurement.

### 6. Current Limitations

PII detection is pattern-based and does not verify whether detected identifiers are genuine. Agent-side matches are potential disclosure findings and require contextual review.

The current prototype does not implement a complete semantic prompt-injection classifier, multilingual semantic analysis, or production-scale distributed processing.

### 7. Future Scope

- Context-aware policy violation detection.
- Adversarial prompt-injection classification.
- Multilingual transcript analysis.
- Stronger evidence redaction and privacy controls.
- Human-review workflows.
- Concurrent load testing and scalable database infrastructure.

### 8. Conclusion

VoiceGuard demonstrates a modular and explainable approach to AI voice-agent safety auditing. Its combination of deterministic detection, versioned policies, invariant-oriented processing, idempotent persistence, automated tests, and an interactive dashboard provides a foundation for further development into a production-grade auditing platform.
