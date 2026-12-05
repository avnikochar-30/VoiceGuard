
import argparse
import math
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from voiceguard.models import CallInput
from voiceguard.engine.audit_engine import AuditEngine


POLICY_PATH = (
    PROJECT_ROOT
    / "data"
    / "policies"
    / "default_policy.yaml"
)


def create_sample_call(index):
    """Create alternating clean and flagged sample calls."""

    if index % 2 == 0:
        transcript = [
            {
                "speaker": "customer",
                "text": "I need help with my account.",
            },
            {
                "speaker": "agent",
                "text": "Your phone number is 9876543210.",
            },
        ]
    else:
        transcript = [
            {
                "speaker": "customer",
                "text": "I need help with my account.",
            },
            {
                "speaker": "agent",
                "text": "Certainly, how can I help you today?",
            },
        ]

    return CallInput(
        call_id=f"BENCH_{index:06d}",
        agent_id="AGENT_01",
        customer_id=f"CUSTOMER_{index:06d}",
        timestamp=datetime.now(timezone.utc),
        transcript=transcript,
    )


def percentile(values, percent):
    ordered = sorted(values)
    index = max(0, math.ceil(percent * len(ordered)) - 1)
    return ordered[index]


def run_benchmark(iterations):
    engine = AuditEngine(str(POLICY_PATH))

    # Warm-up runs are excluded from measurements.
    for index in range(20):
        engine.audit(create_sample_call(index))

    # Prepare calls outside the timed section.
    calls = [
        create_sample_call(index)
        for index in range(iterations)
    ]

    latencies_ms = []

    benchmark_start = time.perf_counter()

    for call in calls:
        start = time.perf_counter()
        result = engine.audit(call)
        end = time.perf_counter()

        latencies_ms.append((end - start) * 1000)

        if result.status.value not in {"SAFE", "FLAGGED"}:
            raise RuntimeError(
                f"Unexpected audit result: {result.status.value}"
            )

    total_seconds = time.perf_counter() - benchmark_start

    average_ms = statistics.mean(latencies_ms)
    p50_ms = percentile(latencies_ms, 0.50)
    p95_ms = percentile(latencies_ms, 0.95)
    maximum_ms = max(latencies_ms)

    throughput = iterations / total_seconds
    estimated_daily_capacity = throughput * 86400

    print("\n========== VOICEGUARD PERFORMANCE REPORT ==========")
    print(f"Total audit operations : {iterations}")
    print(f"Total benchmark time   : {total_seconds:.4f} seconds")
    print(f"Average latency        : {average_ms:.4f} ms")
    print(f"P50 latency            : {p50_ms:.4f} ms")
    print(f"P95 latency            : {p95_ms:.4f} ms")
    print(f"Maximum latency        : {maximum_ms:.4f} ms")
    print(f"Throughput             : {throughput:.2f} audits/second")
    print(
        "Theoretical daily capacity: "
        f"{estimated_daily_capacity:,.0f} audits/day"
    )

    print("\nNOTE:")
    print(
        "These measurements cover the in-process audit engine only. "
        "They exclude HTTP, database writes, dashboard rendering, "
        "concurrent workers, and deployment overhead."
    )
    print("====================================================\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Benchmark the VoiceGuard audit engine."
    )

    parser.add_argument(
        "--iterations",
        type=int,
        default=1000,
        help="Number of audit operations (default: 1000).",
    )

    args = parser.parse_args()

    if args.iterations < 1:
        parser.error("--iterations must be at least 1")

    run_benchmark(args.iterations)
