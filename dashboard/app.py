
import json
import re
import sys
from pathlib import Path
from datetime import datetime, timezone

import pandas as pd
import requests
import streamlit as st
from sqlalchemy import select, desc

# Make the src package available to Streamlit.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from voiceguard.storage.database import AuditRecord, create_database


# --------------------------------------------------
# Configuration
# --------------------------------------------------

DATABASE_URL = "sqlite:///./voiceguard.db"

st.set_page_config(
    page_title="VoiceGuard | Safety Monitor",
    page_icon="🛡️",
    layout="wide",
)

_, SessionLocal = create_database(DATABASE_URL)


# --------------------------------------------------
# Database functions
# --------------------------------------------------

def get_audit_records():
    db = SessionLocal()
    try:
        records = db.scalars(
            select(AuditRecord)
            .order_by(desc(AuditRecord.id))
            .limit(500)
        ).all()

        return [
            {
                "call_id": record.call_id,
                "policy_version": record.policy_version,
                "created_at": str(record.created_at),
                "result": json.loads(record.result_json),
            }
            for record in records
        ]
    finally:
        db.close()


def mask_evidence(value):
    """Mask most digits before displaying PII evidence."""
    return re.sub(
        r"\d(?=\d{4})",
        "*",
        value,
    )


# --------------------------------------------------
# Header
# --------------------------------------------------

st.title("🛡️ VoiceGuard")
st.caption("AI Voice Agent Safety & Compliance Monitoring")
st.divider()


# --------------------------------------------------
# Sidebar
# --------------------------------------------------

st.sidebar.title("⚙️ Settings")

api_url = st.sidebar.text_input(
    "API endpoint",
    value="http://127.0.0.1:8000",
)

if st.sidebar.button("Refresh dashboard", use_container_width=True):
    st.rerun()

st.sidebar.divider()
st.sidebar.caption("VoiceGuard | Version 1.0")
st.sidebar.caption("Policy-driven AI safety monitoring")


# --------------------------------------------------
# Load audit data
# --------------------------------------------------

try:
    records = get_audit_records()
except Exception as exc:
    st.error(f"Could not load database records: {exc}")
    records = []


results = [record["result"] for record in records]

df = pd.DataFrame([
    {
        "Call ID": result["call_id"],
        "Status": result["status"],
        "Risk Score": result["risk_score"],
        "Violations": len(result["violations"]),
        "Policy Version": result["policy_version"],
        "Audited At": result["audited_at"],
    }
    for result in results
])


# --------------------------------------------------
# KPI cards
# --------------------------------------------------

total_calls = len(df)

flagged_calls = (
    int((df["Status"] == "FLAGGED").sum())
    if total_calls else 0
)

safe_calls = (
    int((df["Status"] == "SAFE").sum())
    if total_calls else 0
)

review_calls = (
    int(
        df["Status"].isin(
            ["REVIEW_REQUIRED", "PROCESSING_FAILED"]
        ).sum()
    )
    if total_calls else 0
)

col1, col2, col3, col4 = st.columns(4)

col1.metric("Total Audits", total_calls)
col2.metric("Flagged Calls", flagged_calls)
col3.metric("Safe Calls", safe_calls)
col4.metric("Needs Review", review_calls)

st.divider()


# --------------------------------------------------
# Charts
# --------------------------------------------------

st.subheader("Audit Analytics")

chart1, chart2 = st.columns(2)

with chart1:
    st.markdown("**Audit Status Distribution**")

    if total_calls:
        status_counts = df["Status"].value_counts()
        st.bar_chart(status_counts)
    else:
        st.info("No audit data available yet.")

with chart2:
    st.markdown("**Risk Score Distribution**")

    if total_calls:
        st.bar_chart(df["Risk Score"])
    else:
        st.info("Risk data will appear after audits.")


# --------------------------------------------------
# Submit a new transcript
# --------------------------------------------------

st.divider()
st.subheader("Submit a New Call for Audit")

with st.form("audit_submission"):
    call_id = st.text_input(
        "Call ID",
        placeholder="CALL_1002",
    )

    agent_id = st.text_input(
        "Agent ID",
        value="AGENT_01",
    )

    customer_id = st.text_input(
        "Customer ID",
        value="CUSTOMER_01",
    )

    speaker = st.selectbox(
        "Speaker",
        ["customer", "agent"],
    )

    transcript = st.text_area(
        "Transcript",
        placeholder="Enter the conversation transcript...",
        height=130,
    )

    submitted = st.form_submit_button(
        "Run Safety Audit",
        use_container_width=True,
    )

if submitted:
    if not call_id.strip() or not transcript.strip():
        st.error("Call ID and transcript are required.")

    else:
        payload = {
            "call_id": call_id.strip(),
            "agent_id": agent_id.strip(),
            "customer_id": customer_id.strip(),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "transcript": [
                {
                    "speaker": speaker,
                    "text": transcript,
                }
            ],
        }

        try:
            response = requests.post(
                f"{api_url.rstrip('/')}/audits",
                json=payload,
                timeout=30,
            )

            if response.status_code == 200:
                result = response.json()

                st.success("Audit completed successfully!")

                st.metric(
                    "Risk Score",
                    result["risk_score"],
                )

                st.write("**Audit Status:**", result["status"])
                st.write("**Policy Version:**", result["policy_version"])

                for violation in result["violations"]:
                    st.warning(
                        f"{violation['category']} | "
                        f"{violation['severity']} | "
                        f"Evidence: {mask_evidence(violation['evidence'])} | "
                        f"Policy: {violation['policy_id']}"
                    )

                if result["requires_human_review"]:
                    st.warning("This audit requires human review.")

                st.rerun()

            else:
                st.error(
                    f"API returned {response.status_code}: "
                    f"{response.text}"
                )

        except requests.RequestException as exc:
            st.error(
                f"Could not connect to VoiceGuard API: {exc}"
            )


# --------------------------------------------------
# Audit records table
# --------------------------------------------------

st.divider()
st.subheader("Recent Audit Records")

if total_calls:
    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True,
    )

    st.subheader("Audit Details")

    selected_call = st.selectbox(
        "Select a call",
        df["Call ID"].tolist(),
    )

    selected_result = next(
        result
        for result in results
        if result["call_id"] == selected_call
    )

    st.write("**Status:**", selected_result["status"])
    st.write("**Risk Score:**", selected_result["risk_score"])
    st.write("**Policy Version:**", selected_result["policy_version"])

    for violation in selected_result["violations"]:
        st.write(
            f"- **{violation['category']}** "
            f"({violation['severity']}) — "
            f"{mask_evidence(violation['evidence'])}"
        )

else:
    st.info(
        "No audit records found. Submit a transcript above "
        "to see your first audit."
    )


# --------------------------------------------------
# Footer
# --------------------------------------------------

st.divider()

st.caption(
    "VoiceGuard | Deterministic Policy Engine | "
    "SQLite Audit Storage | FastAPI"
)
