
from pathlib import Path

import yaml

from voiceguard.detection.pii_detector import PIIMatch
from voiceguard.models import Severity, Speaker, Violation


class PolicyEngine:
    REQUIRED_FIELDS = {
        "policy_id",
        "name",
        "category",
        "severity",
        "applies_to",
        "description",
    }

    ALLOWED_SPEAKERS = {speaker.value for speaker in Speaker}

    def __init__(self, policy_path: str):
        self.policy_path = Path(policy_path)
        self.policy = self._load_policy()

    def _load_policy(self):
        if not self.policy_path.is_file():
            raise FileNotFoundError(
                f"Policy file not found: {self.policy_path}"
            )

        try:
            with self.policy_path.open("r", encoding="utf-8") as file:
                policy = yaml.safe_load(file)
        except yaml.YAMLError as exc:
            raise ValueError("Invalid YAML policy configuration") from exc

        if not isinstance(policy, dict):
            raise ValueError("Policy configuration must be a YAML mapping")

        version = policy.get("policy_version")
        if not isinstance(version, str) or not version.strip():
            raise ValueError("A valid policy_version is required")

        rules = policy.get("rules")
        if not isinstance(rules, list):
            raise ValueError("Policy configuration must contain a rules list")

        seen_ids = set()

        for index, rule in enumerate(rules):
            if not isinstance(rule, dict):
                raise ValueError(f"Rule {index} must be a mapping")

            missing = self.REQUIRED_FIELDS - rule.keys()
            unknown = rule.keys() - self.REQUIRED_FIELDS

            if missing:
                raise ValueError(
                    f"Rule {index} is missing fields: {sorted(missing)}"
                )

            if unknown:
                raise ValueError(
                    f"Rule {index} contains unknown fields: {sorted(unknown)}"
                )

            for field in self.REQUIRED_FIELDS:
                value = rule[field]
                if not isinstance(value, str) or not value.strip():
                    raise ValueError(
                        f"Rule {index} has an invalid {field}"
                    )

            policy_id = rule["policy_id"]

            if policy_id in seen_ids:
                raise ValueError(
                    f"Duplicate policy ID: {policy_id}"
                )

            seen_ids.add(policy_id)

            if rule["applies_to"] not in self.ALLOWED_SPEAKERS:
                raise ValueError(
                    f"Invalid speaker in rule {policy_id}"
                )

            try:
                Severity(rule["severity"])
            except ValueError as exc:
                raise ValueError(
                    f"Invalid severity in rule {policy_id}"
                ) from exc

        return policy

    def evaluate(self, matches: list[PIIMatch]) -> list[Violation]:
        violations = []

        for match in matches:
            for rule in self.policy["rules"]:
                if match.speaker.value != rule["applies_to"]:
                    continue

                violations.append(
                    Violation(
                        category=rule["category"],
                        severity=Severity(rule["severity"]),
                        speaker=match.speaker,
                        evidence=match.evidence,
                        confidence=1.0,
                        policy_id=rule["policy_id"],
                    )
                )

        return violations
