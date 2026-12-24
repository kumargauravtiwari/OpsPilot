"""Metric functions for OpsPilot deterministic golden-dataset evaluation."""


def accuracy(correct: int, total: int) -> float:
    return correct / total if total else 0.0


def hit_rate(hit_count: int, total: int) -> float:
    return accuracy(hit_count, total)


def precision_at_k(relevant_retrieved: int, retrieved_total: int) -> float:
    return accuracy(relevant_retrieved, retrieved_total)


def binary_rate(passing: int, total: int) -> float:
    return accuracy(passing, total)
