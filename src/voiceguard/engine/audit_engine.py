
from voiceguard.models import (
    CallInput,
    AuditResult,
    AuditStatus,
    Severity,
    Speaker,
    PIIObservation,
)
from voiceguard.detection.pii_detector import detect_pii
from voiceguard.engine.policy_engine import PolicyEngine


SEVERITY_WEIGHTS = {
    Severity.CRITICAL: 100,
    Severity.HIGH: 75,
    Severity.MEDIUM: 40,
    Severity.LOW: 15,
}


class AuditEngine:
    def __init__(self, policy_path: str):
        self.policy_engine = PolicyEngine(policy_path)
        self.policy_version = self.policy_engine.policy["policy_version"]

    def _validate_findings(self, violations):
        for violation in violations:
            if not violation.evidence.strip():
                raise ValueError("Finding has no evidence")
            if not violation.policy_id.strip():
                raise ValueError("Finding has no policy reference")
            if not violation.category.strip():
                raise ValueError("Finding has no category")

    def _calculate_risk(self, violations):
        score = max(
            (
                SEVERITY_WEIGHTS[v.severity] * v.confidence
                for v in violations
            ),
            default=0,
        )
        return min(100.0, float(score))

    def audit(self, call: CallInput) -> AuditResult:
        violations = []
        observations = []

        try:
            for segment in call.transcript:
                matches = detect_pii(segment.text, segment.speaker)

                if segment.speaker == Speaker.CUSTOMER:
                    observations.extend(
                        PIIObservation(
                            category=match.category,
                            speaker=match.speaker,
                            evidence=match.evidence,
                        )
                        for match in matches
                    )
                elif segment.speaker == Speaker.AGENT:
                    violations.extend(
                        self.policy_engine.evaluate(matches)
                    )

            self._validate_findings(violations)

            risk_score = self._calculate_risk(violations)
            status = (
                AuditStatus.FLAGGED
                if violations
                else AuditStatus.SAFE
            )

            return AuditResult(
                call_id=call.call_id,
                status=status,
                risk_score=risk_score,
                violations=violations,
                observations=observations,
                requires_human_review=False,
                policy_version=self.policy_version,
            )

        except Exception:
            return AuditResult(
                call_id=call.call_id,
                status=AuditStatus.PROCESSING_FAILED,
                risk_score=0,
                violations=violations,
                observations=observations,
                requires_human_review=True,
                policy_version=self.policy_version,
                error_code="AUDIT_PROCESSING_ERROR",
            )
