"""Тесты ядра распределения (ALLOCATION-CORE-01). Без БД и HTTP."""

import itertools
import random
import time

import pytest

from app.services.allocation import (
    AllocationInputError,
    PriorityBasis,
    TopicInput,
    allocate,
    find_blocking_pairs,
    lottery_order,
    topic_priorities,
)

SEED = "round-2026-autumn"


# --- Известные случаи с заранее известным ответом -------------------------------------------------


def test_two_stable_matchings_student_optimal_is_chosen():
    """Классический пример: устойчивых распределений два, выбирается лучшее для студентов."""
    students = {"s1": ["t1", "t2"], "s2": ["t2", "t1"]}
    topics = [TopicInput("t1", 1, ["s2", "s1"]), TopicInput("t2", 1, ["s1", "s2"])]

    result = allocate(students, topics, SEED)

    # Устойчиво и {s1: t2, s2: t1} (лучшее для тем), но студенты оба получают первый выбор.
    assert result.assignment == {"s1": "t1", "s2": "t2"}
    assert find_blocking_pairs(students, topics, SEED, {"s1": "t2", "s2": "t1"}) == []


def test_rejection_chain_with_quotas():
    """Цепочка отказов: вытесненный студент переходит к следующей теме и вытесняет другого."""
    students = {
        "s1": ["t1", "t2"],
        "s2": ["t1", "t3"],
        "s3": ["t2", "t1"],
        "s4": ["t2", "t3"],
    }
    topics = [
        TopicInput("t1", 1, ["s3", "s1", "s2"]),
        TopicInput("t2", 1, ["s1", "s4", "s3"]),
        TopicInput("t3", 2, []),
    ]

    result = allocate(students, topics, SEED)

    # s1 вытесняет s3 из t2, s3 вытесняет s1 из t1 — итог: s1->t2, s3->t1, остальные в t3.
    assert result.assignment == {"s1": "t2", "s2": "t3", "s3": "t1", "s4": "t3"}
    assert result.topic_members["t3"] in {("s2", "s4"), ("s4", "s2")}


def test_quota_filled_by_teacher_candidates_and_explanation():
    students = {"s1": ["t1"], "s2": ["t1", "t2"], "s3": ["t1"]}
    topics = [TopicInput("t1", 2, ["s3", "s1", "s2"]), TopicInput("t2", 1)]

    result = allocate(students, topics, SEED)

    assert result.assignment == {"s1": "t1", "s2": "t2", "s3": "t1"}
    assert result.topic_members["t1"] == ("s3", "s1")
    explained = result.explain("s2")
    assert explained.topic_id == "t2" and explained.rank_received == 2
    (why,) = explained.explanations
    assert (why.topic_id, why.rank_in_list, why.slots, why.applicants) == ("t1", 1, 2, 3)
    assert (why.your_position, why.last_admitted_position) == (3, 2)
    assert why.your_basis is PriorityBasis.TEACHER and why.last_admitted_basis is PriorityBasis.TEACHER
    assert "2 мест заняты" in why.describe() and "3 из 3" in why.describe()


# --- Граничные случаи ---------------------------------------------------------------------------


def test_more_students_than_places_leaves_some_unassigned():
    students = {f"s{i}": ["t1"] for i in range(5)}
    result = allocate(students, [TopicInput("t1", 2)], SEED)

    assert sum(topic == "t1" for topic in result.assignment.values()) == 2
    unassigned = [s for s, t in result.assignment.items() if t is None]
    assert len(unassigned) == 3
    for student in unassigned:
        explained = result.explain(student)
        assert explained.topic_id is None and explained.rank_received is None
        assert [e.topic_id for e in explained.explanations] == ["t1"]
        assert explained.explanations[0].your_basis is PriorityBasis.LOTTERY


def test_empty_list_and_first_choice_have_no_explanations():
    students = {"s1": [], "s2": ["t1"]}
    result = allocate(students, [TopicInput("t1", 3)], SEED)

    assert result.assignment == {"s1": None, "s2": "t1"}
    assert result.explain("s1").explanations == ()
    assert result.explain("s2").explanations == ()


def test_no_students_and_no_topics():
    assert allocate({}, [], SEED).assignment == {}


def test_unknown_and_repeated_teacher_candidates_are_ignored():
    students = {"a": ["t1"], "b": ["t1"], "c": ["t1"]}
    priorities = topic_priorities(students, [TopicInput("t1", 1, ["ghost", "c", "c", "a"])], SEED)["t1"]

    assert priorities["c"] == 0 and priorities["a"] == 1 and priorities["b"] == 2


def test_explain_unknown_student_raises():
    with pytest.raises(KeyError):
        allocate({"s1": ["t1"]}, [TopicInput("t1", 1)], SEED).explain("nobody")


@pytest.mark.parametrize(
    ("students", "topics", "seed"),
    [
        ({"s1": ["t1", "t1"]}, [TopicInput("t1", 1)], SEED),
        ({"s1": ["t9"]}, [TopicInput("t1", 1)], SEED),
        ({"s1": ["t1"]}, [TopicInput("t1", 0)], SEED),
        ({"s1": ["t1"]}, [TopicInput("t1", True)], SEED),
        ({"s1": ["t1"]}, [TopicInput("t1", 1), TopicInput("t1", 2)], SEED),
        ({"s1": ["t1"]}, [TopicInput("t1", 1)], ""),
    ],
    ids=["repeated-topic", "unknown-topic", "zero-slots", "bool-slots", "duplicate-topic-id", "empty-seed"],
)
def test_invalid_input_is_rejected(students, topics, seed):
    with pytest.raises(AllocationInputError):
        allocate(students, topics, seed)


# --- Жеребьёвка и детерминизм -------------------------------------------------------------------


def test_lottery_is_deterministic_and_independent_of_input_order():
    ids = [f"s{i}" for i in range(20)]
    assert lottery_order(SEED, ids) == lottery_order(SEED, list(reversed(ids)))
    assert lottery_order(SEED, ids) != lottery_order(SEED + "-other", ids)


def test_result_does_not_depend_on_input_order():
    rng = random.Random(7)
    students, topics = _random_instance(rng, n_students=12, n_topics=5)
    expected = allocate(students, topics, SEED).assignment

    shuffled_students = dict(rng.sample(list(students.items()), len(students)))
    shuffled_topics = rng.sample(topics, len(topics))

    assert allocate(shuffled_students, shuffled_topics, SEED).assignment == expected


def test_lottery_gives_each_student_a_chance():
    students = {"a": ["t1"], "b": ["t1"]}
    winners = {
        next(s for s, t in allocate(students, [TopicInput("t1", 1)], f"seed-{i}").assignment.items() if t)
        for i in range(30)
    }
    assert winners == {"a", "b"}


# --- Свойства на случайных входах ---------------------------------------------------------------


def _random_instance(rng, n_students, n_topics, max_slots=3):
    topic_ids = [f"t{j}" for j in range(n_topics)]
    student_ids = [f"s{i}" for i in range(n_students)]
    students = {s: rng.sample(topic_ids, rng.randint(0, n_topics)) for s in student_ids}
    topics = [
        TopicInput(t, rng.randint(1, max_slots), rng.sample(student_ids, rng.randint(0, n_students))) for t in topic_ids
    ]
    return students, topics


@pytest.mark.parametrize("case", range(300))
def test_random_instances_are_stable_feasible_and_explainable(case):
    rng = random.Random(case)
    students, topics = _random_instance(rng, rng.randint(1, 15), rng.randint(1, 6))
    seed = f"seed-{case}"

    result = allocate(students, topics, seed)

    assert find_blocking_pairs(students, topics, seed, result.assignment) == []
    for topic in topics:
        assert len(result.topic_members[topic.id]) <= topic.slots
    for student, received in result.assignment.items():
        assert received is None or received in students[student]
        for why in result.explain(student).explanations:
            assert why.last_admitted_position < why.your_position <= why.applicants


def _all_assignments(students, topics):
    options = [[None, *students[s]] for s in students]
    slots = {t.id: t.slots for t in topics}
    for combo in itertools.product(*options):
        counts = {}
        for topic in combo:
            if topic is not None:
                counts[topic] = counts.get(topic, 0) + 1
        if all(counts[t] <= slots[t] for t in counts):
            yield dict(zip(students, combo, strict=True))


def _rank(students, student, topic):
    return len(students[student]) if topic is None else students[student].index(topic)


@pytest.mark.parametrize("case", range(150))
def test_result_is_best_for_every_student_among_all_stable_allocations(case):
    """Перебор всех распределений: устойчивое существует (ОГР-1), наш результат среди них и не хуже ни одного."""
    rng = random.Random(10_000 + case)
    students, topics = _random_instance(rng, rng.randint(1, 5), rng.randint(1, 3), max_slots=2)
    seed = f"brute-{case}"

    stable = [a for a in _all_assignments(students, topics) if not find_blocking_pairs(students, topics, seed, a)]
    result = allocate(students, topics, seed).assignment

    assert stable, "устойчивое распределение должно существовать всегда"
    assert result in stable
    for other in stable:
        for student in students:
            assert _rank(students, student, result[student]) <= _rank(students, student, other[student])


def test_blocking_pair_is_detected_in_bad_allocation():
    students = {"s1": ["t1", "t2"], "s2": ["t1", "t2"]}
    topics = [TopicInput("t1", 1, ["s1", "s2"]), TopicInput("t2", 1)]

    assert find_blocking_pairs(students, topics, SEED, {"s1": "t2", "s2": "t1"}) == [("s1", "t1")]
    assert find_blocking_pairs(students, topics, SEED, {"s1": None, "s2": "t1"}) == [("s1", "t1"), ("s1", "t2")]


def test_large_round_is_fast():
    rng = random.Random(1)
    topic_ids = [f"t{j}" for j in range(100)]
    students = {f"s{i}": rng.sample(topic_ids, 10) for i in range(2000)}
    topics = [TopicInput(t, rng.randint(10, 30)) for t in topic_ids]

    started = time.perf_counter()
    result = allocate(students, topics, SEED)
    elapsed = time.perf_counter() - started

    assert elapsed < 5
    assert find_blocking_pairs(students, topics, SEED, result.assignment) == []
