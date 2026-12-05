
import html
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests
import streamlit as st
from sqlalchemy import select, desc

# --------------------------------------------------
# Project configuration
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from voiceguard.storage.database import AuditRecord, create_database


DATABASE_URL = "sqlite:///./voiceguard.db"

st.set_page_config(
    page_title="VoiceGuard | Security Intelligence",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

_, SessionLocal = create_database(DATABASE_URL)


# --------------------------------------------------
# Premium dashboard styling
# --------------------------------------------------

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Space+Grotesk:wght@400;500;600;700&display=swap');

    :root {
        --background: #080D19;
        --surface: #101829;
        --surface-light: #162238;
        --border: rgba(148, 163, 184, 0.13);
        --text: #F1F5F9;
        --muted: #91A1B8;
        --teal: #42D6C5;
        --violet: #A78BFA;
        --red: #FB7185;
        --amber: #FBBF64;
    }

    .stApp {
        background:
            radial-gradient(ellipse at 10% 0%, rgba(45, 212, 191, 0.07), transparent 32%),
            radial-gradient(ellipse at 90% 5%, rgba(139, 92, 246, 0.08), transparent 30%),
            var(--background);
        color: var(--text);
        font-family: 'DM Sans', sans-serif;
    }

    html, body, [class*="css"] {
        font-family: 'DM Sans', sans-serif;
    }

    h1, h2, h3 {
        font-family: 'Space Grotesk', sans-serif !important;
        letter-spacing: -0.7px;
    }

    .block-container {
        padding-top: 2.1rem;
        padding-bottom: 3rem;
        max-width: 1500px;
    }

    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #101A2D 0%, #0B1220 100%);
        border-right: 1px solid var(--border);
    }

    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
        color: #A7B6CC;
    }

    [data-testid="stSidebar"] h1,
    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3 {
        color: #F1F5F9;
    }

    [data-testid="stHeader"] {
        background: transparent;
    }

    [data-testid="stMetric"] {
        background: transparent;
    }

    [data-testid="stMetricLabel"] {
        color: #A3B2C7 !important;
        font-size: 0.84rem !important;
    }

    [data-testid="stMetricValue"] {
        color: #F8FAFC !important;
        font-family: 'Space Grotesk', sans-serif;
        font-size: 2rem !important;
        font-weight: 700;
    }

    [data-testid="stMetricDelta"] {
        font-size: 0.76rem;
    }

    div[data-testid="stVerticalBlockBorderWrapper"] {
        background: rgba(16, 24, 41, 0.78);
        border: 1px solid var(--border);
        border-radius: 16px;
    }

    .vg-brand {
        display: flex;
        align-items: center;
        gap: 13px;
        margin-bottom: 12px;
    }

    .vg-logo {
        width: 48px;
        height: 48px;
        border-radius: 15px;
        display: flex;
        align-items: center;
        justify-content: center;
        background: linear-gradient(135deg, #123C48, #1B3155);
        border: 1px solid rgba(66, 214, 197, 0.28);
        font-size: 25px;
        box-shadow: 0 0 28px rgba(66, 214, 197, 0.12);
    }

    .vg-brand-name {
        font-family: 'Space Grotesk', sans-serif;
        color: #F8FAFC;
        font-size: 1.55rem;
        font-weight: 700;
        letter-spacing: 1px;
        line-height: 1.2;
    }

    .vg-brand-sub {
        color: #8FA3BC;
        font-size: 0.68rem;
        letter-spacing: 2px;
        font-weight: 600;
        margin-top: 3px;
    }

    .vg-eyebrow {
        color: var(--teal);
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 2.2px;
        text-transform: uppercase;
        margin-bottom: 7px;
    }

    .vg-heading {
        font-family: 'Space Grotesk', sans-serif;
        color: #F8FAFC;
        font-size: 2.1rem;
        font-weight: 700;
        letter-spacing: -1.1px;
        margin-bottom: 5px;
    }

    .vg-subheading {
        color: #94A3B8;
        font-size: 0.91rem;
        margin-bottom: 20px;
    }

    .vg-status {
        display: inline-flex;
        align-items: center;
        gap: 8px;
        border: 1px solid rgba(66, 214, 197, 0.25);
        background: rgba(66, 214, 197, 0.09);
        color: #65E6D6;
        padding: 8px 13px;
        border-radius: 30px;
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 1px;
    }

    .vg-dot {
        width: 7px;
        height: 7px;
        border-radius: 50%;
        background: #42D6C5;
        box-shadow: 0 0 10px #42D6C5;
    }

    .vg-card {
        background: linear-gradient(145deg, #142137, #101827);
        border: 1px solid rgba(148, 163, 184, 0.14);
        border-radius: 17px;
        padding: 20px;
        min-height: 145px;
        position: relative;
        overflow: hidden;
    }

    .vg-card::after {
        content: "";
        position: absolute;
        width: 110px;
        height: 110px;
        border-radius: 50%;
        right: -48px;
        top: -50px;
        background: var(--glow, rgba(66,214,197,0.10));
        filter: blur(2px);
    }

    .vg-card-top {
        display: flex;
        align-items: center;
        justify-content: space-between;
        position: relative;
        z-index: 1;
    }

    .vg-card-label {
        color: #9DAFC5;
        font-size: 0.75rem;
        font-weight: 700;
        letter-spacing: 1.1px;
        text-transform: uppercase;
    }

    .vg-card-icon {
        width: 36px;
        height: 36px;
        border-radius: 11px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 18px;
        background: var(--icon-bg, rgba(66,214,197,0.12));
    }

    .vg-card-value {
        color: #F8FAFC;
        font-family: 'Space Grotesk', sans-serif;
        font-size: 2.15rem;
        font-weight: 700;
        margin-top: 14px;
        position: relative;
        z-index: 1;
    }

    .vg-card-note {
        color: #8294AC;
        font-size: 0.78rem;
        margin-top: 2px;
        position: relative;
        z-index: 1;
    }

    .vg-section-title {
        color: #F1F5F9;
        font-family: 'Space Grotesk', sans-serif;
        font-size: 1.17rem;
        font-weight: 700;
        margin-bottom: 3px;
    }

    .vg-section-caption {
        color: #8294AC;
        font-size: 0.82rem;
        margin-bottom: 16px;
    }

    .vg-empty {
        border: 1px dashed rgba(148, 163, 184, 0.25);
        background: rgba(16, 24, 41, 0.5);
        border-radius: 15px;
        padding: 30px;
        text-align: center;
        color: #94A3B8;
    }

    .vg-empty-icon {
        font-size: 30px;
        margin-bottom: 8px;
    }

    .vg-footer {
        color: #71839C;
        font-size: 0.76rem;
        text-align: center;
        padding-top: 20px;
        letter-spacing: 0.3px;
    }

    .stButton > button,
    .stFormSubmitButton > button {
        border-radius: 10px;
        border: 1px solid rgba(66, 214, 197, 0.3);
        background: linear-gradient(110deg, #147F7A, #256B83);
        color: white;
        font-weight: 700;
        min-height: 42px;
        transition: all 0.2s ease;
    }

    .stButton > button:hover,
    .stFormSubmitButton > button:hover {
        border-color: #42D6C5;
        background: linear-gradient(110deg, #16988F, #287C9B);
        color: white;
        box-shadow: 0 0 20px rgba(66, 214, 197, 0.16);
    }

    .stTextInput input,
    .stTextArea textarea,
    .stSelectbox div[data-baseweb="select"] > div {
        background: #111D30 !important;
        color: #F1F5F9 !important;
        border-color: rgba(148, 163, 184, 0.2) !important;
        border-radius: 10px !important;
    }

    [data-testid="stDataFrame"] {
        border: 1px solid var(--border);
        border-radius: 12px;
        overflow: hidden;
    }

    hr {
        border-color: rgba(148, 163, 184, 0.13) !important;
    }

    [data-testid="stAlert"] {
        border-radius: 12px;
    }

    </style>
    """,
    unsafe_allow_html=True,
)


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
                "id": record.id,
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
    """Mask sensitive identifiers before displaying evidence."""

    if not isinstance(value, str):
        return str(value)

    # Mask email addresses.
    value = re.sub(
        r"\b([A-Z0-9._%+-])[A-Z0-9._%+-]*@([A-Z0-9.-]+\.[A-Z]{2,})\b",
        r"\1***@\2",
        value,
        flags=re.IGNORECASE,
    )

    # Mask PAN-like identifiers, retaining the last three characters.
    value = re.sub(
        r"\b([A-Z]{2})[A-Z]{3}\d{4}([A-Z])\b",
        r"\1*****\2",
        value,
        flags=re.IGNORECASE,
    )

    # Mask numeric identifiers, retaining the last four digits.
    value = re.sub(
        r"(?<!\d)(\+?91[\s-]?)?(\d[\d\s-]{5,}\d)(?!\d)",
        lambda match: (
            (match.group(1) or "")
            + re.sub(
                r"\d(?=\d{4})",
                "*",
                match.group(2),
            )
        ),
        value,
    )

    return value


def safe_value(value, default="—"):
    if value is None or value == "":
        return default
    return value


def status_color(status):
    return {
        "SAFE": "#42D6C5",
        "FLAGGED": "#FB7185",
        "REVIEW_REQUIRED": "#FBBF64",
        "PROCESSING_FAILED": "#F97373",
    }.get(status, "#A78BFA")


def show_section(title, caption=None):
    st.markdown(
        f'<div class="vg-section-title">{html.escape(title)}</div>',
        unsafe_allow_html=True,
    )

    if caption:
        st.markdown(
            f'<div class="vg-section-caption">{html.escape(caption)}</div>',
            unsafe_allow_html=True,
        )


# --------------------------------------------------
# Sidebar
# --------------------------------------------------

with st.sidebar:

    st.markdown(
        """
        <div class="vg-brand">
            <div class="vg-logo">🛡️</div>
            <div>
                <div class="vg-brand-name">VOICEGUARD</div>
                <div class="vg-brand-sub">SAFETY INTELLIGENCE</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("---")

    st.markdown("### Workspace")

    page = st.radio(
        "Navigation",
        [
            "Overview",
            "New Audit",
            "Audit Explorer",
        ],
        label_visibility="collapsed",
    )

    st.markdown("---")

    st.markdown("### API Configuration")

    api_url = st.text_input(
        "API endpoint",
        value="http://127.0.0.1:8000",
        help="Address of your running VoiceGuard FastAPI server.",
    )

    if st.button("↻ Refresh dashboard", use_container_width=True):
        st.rerun()

    st.markdown("---")

    st.markdown(
        """
        <div style="
            background:rgba(66,214,197,0.07);
            border:1px solid rgba(66,214,197,0.17);
            border-radius:12px;
            padding:13px;
        ">
            <div style="color:#42D6C5;font-size:0.7rem;
                        font-weight:700;letter-spacing:1px;">
                PLATFORM
            </div>
            <div style="color:#E2E8F0;font-size:0.86rem;
                        margin-top:6px;font-weight:600;">
                VoiceGuard v1.0
            </div>
            <div style="color:#8294AC;font-size:0.73rem;
                        margin-top:4px;">
                Deterministic policy monitoring
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        """
        <div style="color:#64748B;font-size:0.7rem;
                    margin-top:25px;text-align:center;">
            BUILT FOR TRUSTWORTHY AI
        </div>
        """,
        unsafe_allow_html=True,
    )


# --------------------------------------------------
# Load database records
# --------------------------------------------------

database_error = None

try:
    records = get_audit_records()

except Exception as exc:
    records = []
    database_error = str(exc)


results = [record["result"] for record in records]

df = pd.DataFrame(
    [
        {
            "Call ID": result.get("call_id", "Unknown"),
            "Status": result.get("status", "UNKNOWN"),
            "Risk Score": result.get("risk_score", 0),
            "Violations": len(result.get("violations", [])),
            "Policy Version": result.get("policy_version", "—"),
            "Audited At": record["created_at"],
        }
        for record, result in zip(records, results)
    ]
)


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


# --------------------------------------------------
# Header
# --------------------------------------------------

header_left, header_right = st.columns([5, 1.5])

with header_left:

    st.markdown(
        """
        <div class="vg-eyebrow">AI SECURITY OPERATIONS</div>
        <div class="vg-heading">Security Overview</div>
        <div class="vg-subheading">
            Monitor voice agent compliance, identify risks,
            and inspect audit activity.
        </div>
        """,
        unsafe_allow_html=True,
    )

with header_right:

    st.markdown(
        """
        <div style="display:flex;justify-content:flex-end;
                    padding-top:15px;">
            <div class="vg-status">
                <span class="vg-dot"></span>
                MONITORING
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


if database_error:
    st.error(
        f"Could not load audit records from the database: {database_error}"
    )


# --------------------------------------------------
# KPI cards
# --------------------------------------------------

def render_kpi(label, value, icon, note, color, icon_bg):
    st.markdown(
        f"""
        <div class="vg-card"
             style="--glow:{color}20;--icon-bg:{icon_bg};">
            <div class="vg-card-top">
                <div class="vg-card-label">{label}</div>
                <div class="vg-card-icon">{icon}</div>
            </div>
            <div class="vg-card-value">{value:,}</div>
            <div class="vg-card-note">{note}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


if page == "Overview":

    show_section(
        "Platform at a glance",
        "Live figures calculated from stored audit records.",
    )

    k1, k2, k3, k4 = st.columns(4)

    with k1:
        render_kpi(
            "Total audits",
            total_calls,
            "📊",
            "Stored audit records",
            "#42D6C5",
            "rgba(66,214,197,0.13)",
        )

    with k2:
        render_kpi(
            "Flagged calls",
            flagged_calls,
            "🚨",
            "Calls with policy findings",
            "#FB7185",
            "rgba(251,113,133,0.13)",
        )

    with k3:
        render_kpi(
            "Safe calls",
            safe_calls,
            "✓",
            "No detected policy findings",
            "#42D6C5",
            "rgba(66,214,197,0.13)",
        )

    with k4:
        render_kpi(
            "Needs review",
            review_calls,
            "⚠️",
            "Review or processing failure",
            "#FBBF64",
            "rgba(251,191,100,0.13)",
        )

    st.markdown("<br>", unsafe_allow_html=True)

    # --------------------------------------------------
    # Analytics
    # --------------------------------------------------

    show_section(
        "Audit analytics",
        "Understand audit outcomes and risk patterns.",
    )

    chart1, chart2 = st.columns(2)

    with chart1:

        with st.container(border=True):

            st.markdown("**Audit status distribution**")

            if total_calls:

                status_counts = (
                    df["Status"]
                    .value_counts()
                    .rename_axis("Status")
                    .to_frame("Audits")
                )

                st.bar_chart(
                    status_counts,
                    color="#42D6C5",
                    height=260,
                )

            else:

                st.markdown(
                    """
                    <div class="vg-empty">
                        <div class="vg-empty-icon">📊</div>
                        No audit data available yet.
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    with chart2:

        with st.container(border=True):

            st.markdown("**Risk score distribution**")

            if total_calls:

                risk_data = df["Risk Score"].astype(float)

                risk_distribution = (
                    risk_data
                    .value_counts()
                    .sort_index()
                    .rename_axis("Risk Score")
                    .to_frame("Audits")
                )

                st.bar_chart(
                    risk_distribution,
                    color="#A78BFA",
                    height=260,
                )

                st.caption(
                    f"Average recorded risk score: "
                    f"{risk_data.mean():.2f} / 100"
                )

            else:

                st.markdown(
                    """
                    <div class="vg-empty">
                        <div class="vg-empty-icon">📈</div>
                        Risk analytics will appear after audits.
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    st.markdown("<br>", unsafe_allow_html=True)

    # --------------------------------------------------
    # Recent activity
    # --------------------------------------------------

    show_section(
        "Recent activity",
        "The latest stored audit results.",
    )

    if total_calls:

        recent_df = df.head(8).copy()

        st.dataframe(
            recent_df,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Risk Score": st.column_config.ProgressColumn(
                    "Risk Score",
                    min_value=0,
                    max_value=100,
                    format="%.1f",
                ),
                "Violations": st.column_config.NumberColumn(
                    "Violations",
                    format="%d",
                ),
            },
        )

        if st.button(
            "Open audit explorer →",
            key="overview_explorer",
        ):
            st.session_state["dashboard_page"] = "Audit Explorer"
            st.rerun()

    else:

        st.markdown(
            """
            <div class="vg-empty">
                <div class="vg-empty-icon">🛡️</div>
                <b>No audit records yet</b><br>
                Submit your first transcript to start monitoring.
            </div>
            """,
            unsafe_allow_html=True,
        )


# --------------------------------------------------
# New audit page
# --------------------------------------------------

elif page == "New Audit":

    st.markdown(
        """
        <div class="vg-eyebrow">TRANSCRIPT ANALYSIS</div>
        <div class="vg-heading">Create a new audit</div>
        <div class="vg-subheading">
            Submit a voice conversation for policy and PII analysis.
        </div>
        """,
        unsafe_allow_html=True,
    )

    left, right = st.columns([1.65, 1])

    with left:

        with st.container(border=True):

            st.markdown("### Conversation details")
            st.caption("Provide the call metadata and transcript.")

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

                st.markdown("---")

                speaker = st.selectbox(
                    "Speaker",
                    ["customer", "agent"],
                    help=(
                        "Choose who is speaking in this transcript "
                        "segment."
                    ),
                )

                transcript = st.text_area(
                    "Conversation transcript",
                    placeholder=(
                        "Enter the conversation transcript here...\n\n"
                        "Example: Your phone number is 9876543210."
                    ),
                    height=190,
                )

                submitted = st.form_submit_button(
                    "🛡️ Run Safety Audit",
                    use_container_width=True,
                )

    with right:

        with st.container(border=True):

            st.markdown("### What gets analyzed?")

            st.markdown(
                """
                <div style="padding:8px 0;">
                    <div style="color:#42D6C5;font-weight:700;">
                        01 · PII DETECTION
                    </div>
                    <div style="color:#94A3B8;font-size:0.83rem;">
                        Email, phone, PAN-like and Aadhaar-like patterns.
                    </div>
                </div>
                <hr>
                <div style="padding:8px 0;">
                    <div style="color:#A78BFA;font-weight:700;">
                        02 · POLICY EVALUATION
                    </div>
                    <div style="color:#94A3B8;font-size:0.83rem;">
                        Versioned YAML rules and speaker applicability.
                    </div>
                </div>
                <hr>
                <div style="padding:8px 0;">
                    <div style="color:#FBBF64;font-weight:700;">
                        03 · RISK SCORING
                    </div>
                    <div style="color:#94A3B8;font-size:0.83rem;">
                        Severity-weighted findings and audit outcomes.
                    </div>
                </div>
                <hr>
                <div style="padding:8px 0;">
                    <div style="color:#42D6C5;font-weight:700;">
                        04 · AUDIT STORAGE
                    </div>
                    <div style="color:#94A3B8;font-size:0.83rem;">
                        Structured results with policy version tracking.
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            st.caption(
                "Pattern-based findings may require contextual human review."
            )

    if submitted:

        if not call_id.strip() or not transcript.strip():
            st.error("Call ID and transcript are required.")

        elif not agent_id.strip() or not customer_id.strip():
            st.error("Agent ID and Customer ID are required.")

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

                with st.spinner(
                    "Analyzing transcript and evaluating policies..."
                ):

                    response = requests.post(
                        f"{api_url.rstrip('/')}/audits",
                        json=payload,
                        timeout=30,
                    )

                if response.status_code == 200:

                    result = response.json()

                    st.success("Audit processing completed.")

                    st.markdown("### Audit result")

                    result1, result2, result3 = st.columns(3)

                    result1.metric(
                        "Risk score",
                        f"{result.get('risk_score', 0):.1f} / 100",
                    )

                    result2.metric(
                        "Audit status",
                        result.get("status", "UNKNOWN"),
                    )

                    result3.metric(
                        "Violations",
                        len(result.get("violations", [])),
                    )

                    status = result.get("status", "UNKNOWN")

                    if status == "SAFE":
                        st.success(
                            "No policy violations were detected "
                            "by the configured checks."
                        )

                    elif status == "FLAGGED":
                        st.error(
                            "Potential policy violations were detected."
                        )

                    else:
                        st.warning(
                            "This audit requires attention or human review."
                        )

                    if result.get("requires_human_review"):
                        st.warning(
                            "Human review is required for this audit."
                        )

                    violations = result.get("violations", [])

                    if violations:

                        st.markdown("#### Detected findings")

                        for violation in violations:

                            evidence = mask_evidence(
                                violation.get("evidence", "")
                            )

                            severity = violation.get(
                                "severity",
                                "UNKNOWN",
                            )

                            with st.container(border=True):

                                st.markdown(
                                    f"**{html.escape(violation.get('category', 'Unknown'))}**"
                                )

                                st.write(
                                    f"Severity: {severity}"
                                )

                                st.code(evidence)

                                st.caption(
                                    "Policy reference: "
                                    + str(
                                        violation.get(
                                            "policy_id",
                                            "—",
                                        )
                                    )
                                )

                    observations = result.get("observations", [])

                    if observations:

                        with st.expander(
                            "Customer PII observations"
                        ):

                            for observation in observations:

                                st.write(
                                    f"**{observation.get('category', 'Unknown')}** — "
                                    f"{mask_evidence(observation.get('evidence', ''))}"
                                )

                    st.caption(
                        "Policy version: "
                        + str(result.get("policy_version", "—"))
                    )

                    st.info(
                        "The result has been submitted to the audit API. "
                        "Refresh the dashboard to view the stored record."
                    )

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
# Audit explorer page
# --------------------------------------------------

elif page == "Audit Explorer":

    st.markdown(
        """
        <div class="vg-eyebrow">AUDIT INTELLIGENCE</div>
        <div class="vg-heading">Audit explorer</div>
        <div class="vg-subheading">
            Search, inspect, and review stored audit records.
        </div>
        """,
        unsafe_allow_html=True,
    )

    if total_calls:

        search_query = st.text_input(
            "Search by Call ID",
            placeholder="Enter a call ID...",
        )

        status_options = [
            "All statuses",
            "SAFE",
            "FLAGGED",
            "REVIEW_REQUIRED",
            "PROCESSING_FAILED",
        ]

        selected_status = st.selectbox(
            "Filter by status",
            status_options,
        )

        filtered_df = df.copy()

        if search_query.strip():

            filtered_df = filtered_df[
                filtered_df["Call ID"]
                .str.contains(
                    search_query.strip(),
                    case=False,
                    na=False,
                )
            ]

        if selected_status != "All statuses":

            filtered_df = filtered_df[
                filtered_df["Status"] == selected_status
            ]

        st.caption(
            f"Showing {len(filtered_df)} of {total_calls} stored records."
        )

        st.dataframe(
            filtered_df,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Risk Score": st.column_config.ProgressColumn(
                    "Risk Score",
                    min_value=0,
                    max_value=100,
                    format="%.1f",
                ),
            },
        )

        if not filtered_df.empty:

            st.markdown("### Inspect an audit")

            # Use record indices rather than call IDs, because
            # the same call ID may have multiple audit versions.
            filtered_indices = filtered_df.index.tolist()

            selected_index = st.selectbox(
                "Select an audit record",
                filtered_indices,
                format_func=lambda index: (
                    f"{df.loc[index, 'Call ID']} · "
                    f"{df.loc[index, 'Status']} · "
                    f"Risk {df.loc[index, 'Risk Score']}"
                ),
            )

            selected_result = results[selected_index]
            selected_record = records[selected_index]

            status = selected_result.get("status", "UNKNOWN")
            risk = float(selected_result.get("risk_score", 0))
            violations = selected_result.get("violations", [])

            st.markdown("---")

            detail1, detail2, detail3 = st.columns(3)

            detail1.metric("Risk score", f"{risk:.1f} / 100")
            detail2.metric("Status", status)
            detail3.metric("Violations", len(violations))

            st.markdown(
                f"""
                <div style="
                    display:inline-block;
                    border:1px solid {status_color(status)}55;
                    background:{status_color(status)}15;
                    color:{status_color(status)};
                    padding:7px 13px;
                    border-radius:25px;
                    font-size:0.78rem;
                    font-weight:700;
                    margin:5px 0 15px 0;
                ">
                    {html.escape(status)}
                </div>
                """,
                unsafe_allow_html=True,
            )

            info1, info2 = st.columns(2)

            with info1:
                st.write(
                    "**Call ID:**",
                    selected_result.get("call_id", "—"),
                )

                st.write(
                    "**Policy version:**",
                    selected_result.get("policy_version", "—"),
                )

            with info2:
                st.write(
                    "**Stored at:**",
                    selected_record["created_at"],
                )

                st.write(
                    "**Human review:**",
                    (
                        "Required"
                        if selected_result.get("requires_human_review")
                        else "Not required"
                    ),
                )

            if violations:

                st.markdown("#### Policy findings")

                for violation in violations:

                    with st.container(border=True):

                        st.markdown(
                            f"**{violation.get('category', 'Unknown')}**"
                        )

                        st.write(
                            f"Severity: {violation.get('severity', 'Unknown')}"
                        )

                        st.write(
                            f"Speaker: {violation.get('speaker', 'Unknown')}"
                        )

                        st.code(
                            mask_evidence(
                                violation.get("evidence", "")
                            )
                        )

                        st.caption(
                            "Policy ID: "
                            + str(violation.get("policy_id", "—"))
                            + " | Confidence: "
                            + str(violation.get("confidence", "—"))
                        )

            else:

                st.info("No policy findings are stored for this audit.")

            observations = selected_result.get("observations", [])

            if observations:

                with st.expander("Customer PII observations"):

                    for observation in observations:

                        st.write(
                            f"**{observation.get('category', 'Unknown')}** — "
                            f"{mask_evidence(observation.get('evidence', ''))}"
                        )

            if selected_result.get("error_code"):

                st.error(
                    "Processing error: "
                    + str(selected_result["error_code"])
                )

        else:

            st.info("No records match the selected filters.")

    else:

        st.markdown(
            """
            <div class="vg-empty">
                <div class="vg-empty-icon">🔎</div>
                <b>No audit records available</b><br>
                Submit a transcript to populate the audit explorer.
            </div>
            """,
            unsafe_allow_html=True,
        )


# --------------------------------------------------
# Footer
# --------------------------------------------------

st.markdown(
    """
    <div class="vg-footer">
        VOICEGUARD &nbsp;·&nbsp; AI SAFETY INTELLIGENCE
        <br>
        Deterministic Policy Engine &nbsp;·&nbsp;
        FastAPI &nbsp;·&nbsp; SQLite
    </div>
    """,
    unsafe_allow_html=True,
)
