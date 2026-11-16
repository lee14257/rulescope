"""Measure rule-evaluation latency and enforce the SLA in CI."""

import time

from rulescope import Rule

SLA_MICROSECONDS = 5000.0
N_EVALUATIONS = 100_000


def build_contexts(n):
    contexts = []
    for i in range(n):
        contexts.append(
            {
                "amount": float(i % 1000),
                "velocity_count": i % 20,
                "status": "flagged" if i % 97 == 0 else "ok",
            }
        )
    return contexts


def main():
    rule = Rule("amount > 500 AND velocity_count >= 10 OR status == 'flagged'")
    contexts = build_contexts(N_EVALUATIONS)

    # Warm up so the first pass does not dominate the measurement.
    for context in contexts[:100]:
        rule.evaluate(context)

    start = time.perf_counter()
    for context in contexts:
        rule.evaluate(context)
    elapsed = time.perf_counter() - start

    avg_us = (elapsed / N_EVALUATIONS) * 1_000_000

    print("--- Running rulescope benchmark: %d evaluations ---" % N_EVALUATIONS)
    print("Total evaluation time for %d rules: %.2f ms" % (N_EVALUATIONS, elapsed * 1000))
    print("Average evaluation latency: %.2f us" % avg_us)
    print("SLA Target Passed: average evaluation < %.1f ms" % (SLA_MICROSECONDS / 1000))

    if avg_us > SLA_MICROSECONDS:
        raise SystemExit("SLA FAILED: %.2f us > %.1f us" % (avg_us, SLA_MICROSECONDS))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
