
import hashlib
import json
from pathlib import Path

from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy import select, desc
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from voiceguard.models import CallInput, AuditResult
from voiceguard.engine.audit_engine import AuditEngine
from voiceguard.storage.database import AuditRecord, create_database


PROJECT_ROOT = Path(__file__).resolve().parents[3]

DEFAULT_POLICY = (
    PROJECT_ROOT
    / "data"
    / "policies"
    / "default_policy.yaml"
)


def calculate_input_hash(call: CallInput) -> str:
    canonical_input = json.dumps(
        call.model_dump(mode="json"),
        sort_keys=True,
        separators=(",", ":"),
    )

    return hashlib.sha256(
        canonical_input.encode("utf-8")
    ).hexdigest()


def create_app(
    database_url: str = "sqlite:///./voiceguard.db",
    policy_path: str = str(DEFAULT_POLICY),
):
    app = FastAPI(
        title="VoiceGuard API",
        description="AI Voice Agent Safety and Compliance Auditing",
        version="1.0.0",
    )

    _, SessionLocal = create_database(database_url)
    audit_engine = AuditEngine(policy_path)

    def get_db():
        db = SessionLocal()
        try:
            yield db
        finally:
            db.close()

    @app.get("/health")
    def health_check():
        return {
            "status": "healthy",
            "service": "VoiceGuard",
        }

    @app.post("/audits", response_model=AuditResult)
    def create_audit(
        call: CallInput,
        db: Session = Depends(get_db),
    ):
        input_hash = calculate_input_hash(call)
        policy_version = audit_engine.policy_version

        # Return an existing result for an identical request.
        existing = db.scalar(
            select(AuditRecord).where(
                AuditRecord.call_id == call.call_id,
                AuditRecord.input_hash == input_hash,
                AuditRecord.policy_version == policy_version,
            )
        )

        if existing:
            return AuditResult.model_validate_json(existing.result_json)

        # Run the audit.
        result = audit_engine.audit(call)

        record = AuditRecord(
            call_id=call.call_id,
            input_hash=input_hash,
            policy_version=policy_version,
            result_json=result.model_dump_json(),
        )

        db.add(record)

        try:
            db.commit()
        except IntegrityError:
            # Another request may have inserted the same audit.
            db.rollback()

            existing = db.scalar(
                select(AuditRecord).where(
                    AuditRecord.call_id == call.call_id,
                    AuditRecord.input_hash == input_hash,
                    AuditRecord.policy_version == policy_version,
                )
            )

            if existing:
                return AuditResult.model_validate_json(
                    existing.result_json
                )

            raise HTTPException(
                status_code=409,
                detail="Could not save audit record",
            )

        return result

    @app.get("/audits/{call_id}", response_model=AuditResult)
    def get_audit(
        call_id: str,
        db: Session = Depends(get_db),
    ):
        record = db.scalar(
            select(AuditRecord)
            .where(AuditRecord.call_id == call_id)
            .order_by(desc(AuditRecord.created_at), desc(AuditRecord.id))
        )

        if not record:
            raise HTTPException(
                status_code=404,
                detail="Audit record not found",
            )

        return AuditResult.model_validate_json(record.result_json)

    return app


app = create_app()
