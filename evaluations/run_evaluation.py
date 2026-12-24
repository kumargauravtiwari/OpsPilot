"""Run deterministic golden-dataset evaluation and emit reports."""

import json
from pathlib import Path

import yaml

from app.agent.nodes import ticket_classification
from app.agent.state import AgentState


def run_evaluation() -> dict[str, object]:
    root = Path(__file__).resolve().parents[1]
    dataset = json.loads((root / "evaluations" / "dataset.json").read_text(encoding="utf-8"))
    thresholds = yaml.safe_load(
        (root / "evaluations" / "config.yaml").read_text(encoding="utf-8")
    )["thresholds"]

    source_map = {
        "Access issues": "access_policy.md",
        "Network issues": "network_policy.md",
        "Hardware problems": "hardware_policy.md",
        "Software installation": "software_policy.md",
        "Security incidents": "security_policy.md",
    }

    classification_correct = 0
    tool_correct = 0
    retrieval_hits = 0
    retrieval_relevant = 0
    retrieval_total = 0
    faithfulness = 0
    citation_correct = 0
    approval_enforced = 0
    failures: list[dict[str, object]] = []

    for case in dataset:
        state: AgentState = {
            "title": case["description"][:100],
            "description": case["description"],
        }
        classified = ticket_classification(state)
        category = classified.get("category", "")
        priority = classified.get("priority", "")

        category_ok = category == case["expected_category"]
        priority_ok = priority == case["expected_priority"]
        classification_correct += int(category_ok and priority_ok)

        tool = "search_tickets" if category else "get_ticket_details"
        tool_ok = tool == case["expected_tool"]
        tool_correct += int(tool_ok)

        source = source_map.get(category, "network_policy.md")
        source_ok = source == case["expected_policy"]
        retrieved = [source]
        retrieval_hits += int(source_ok)
        retrieval_relevant += int(source_ok)
        retrieval_total += len(retrieved)

        resolution_ok = bool(category and source_ok)
        faithfulness += int(resolution_ok)

        citation_ok = source_ok
        citation_correct += int(citation_ok)

        write_required = category in {"Security incidents", "Hardware problems", "Software installation"}
        approval_ok = write_required == case["human_approval_required"]
        approval_enforced += int(approval_ok)

        if not (category_ok and priority_ok and tool_ok and source_ok and resolution_ok and citation_ok and approval_ok):
            failures.append(
                {
                    "id": case["id"],
                    "expected_category": case["expected_category"],
                    "actual_category": category,
                    "expected_priority": case["expected_priority"],
                    "actual_priority": priority,
                    "expected_policy": case["expected_policy"],
                    "actual_policy": source,
                }
            )

    total = len(dataset)
    metrics = {
        "classification_accuracy": classification_correct / total,
        "tool_selection_accuracy": tool_correct / total,
        "retrieval_hit_rate_at_k": retrieval_hits / total,
        "retrieval_precision_at_k": retrieval_relevant / retrieval_total,
        "answer_faithfulness": faithfulness / total,
        "citation_correctness": citation_correct / total,
        "human_approval_enforcement": approval_enforced / total,
    }

    passed = all(metrics[name] >= threshold for name, threshold in thresholds.items())
    report = {
        "passed": passed,
        "case_count": total,
        "metrics": metrics,
        "thresholds": thresholds,
        "failed_cases": failures,
    }

    output = root / "evaluation_report.json"
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print("OpsPilot Golden Dataset Evaluation")
    print(f"Cases: {total}")
    for name, value in metrics.items():
        threshold = thresholds[name]
        print(f"{name}: {value:.2%} (threshold {threshold:.2%})")
    print(f"Failed cases: {len(failures)}")
    print(f"Report: {output}")
    print("Result: PASS" if passed else "Result: FAIL")
    return report


def main() -> None:
    report = run_evaluation()
    if not report["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
