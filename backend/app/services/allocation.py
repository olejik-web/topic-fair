"""Ядро распределения студентов по темам без блокирующих пар (ALLOCATION-CORE-01).

Модуль не зависит от БД и FastAPI: на вход — списки тем студентов, темы с квотами и необязательными
предпочтениями преподавателя, зерно жеребьёвки; на выход — распределение и объяснения для студентов.

Правила (BRD: профильная задача, BR-06, ОГР-1…ОГР-3):

* студент получает не более одной темы и только из своего списка, тема — не больше ``slots`` студентов;
* приоритет студентов у темы: сначала кандидаты преподавателя в его порядке, затем остальные по жребию;
* жребий детерминирован зерном, зафиксированным заранее: одно зерно — один и тот же результат;
* распределение строится студентопредлагающим алгоритмом отложенного согласия (Гейл — Шепли, задача с квотами).
  Результат не содержит блокирующих пар, наилучший для каждого студента среди всех таких распределений,
  не зависит от порядка входных данных и строится за полиномиальное время.

Блокирующая пара — студент ``s`` и тема ``t``, которые предпочли бы друг друга тому, что получили:
``t`` стоит в списке ``s`` выше полученной темы (или ``s`` без темы), а у ``t`` есть свободное место
или принятый студент с приоритетом ниже ``s``.
"""

from __future__ import annotations

import hashlib
from collections import deque
from collections.abc import Hashable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum

StudentId = Hashable
TopicId = Hashable
StudentLists = Mapping[StudentId, Sequence[TopicId]]


class AllocationInputError(ValueError):
    """Некорректные входные данные распределения."""


class PriorityBasis(StrEnum):
    """Почему студент занимает своё место в приоритете темы."""

    TEACHER = "teacher"
    LOTTERY = "lottery"


@dataclass(frozen=True)
class TopicInput:
    """Тема: квота мест и необязательный упорядоченный список кандидатов преподавателя."""

    id: TopicId
    slots: int
    candidate_prefs: Sequence[StudentId] = ()


@dataclass(frozen=True)
class TopicExplanation:
    """Почему тема из списка студента (выше полученной) ему не досталась."""

    topic_id: TopicId
    rank_in_list: int  # место темы в списке студента, с 1
    slots: int
    applicants: int  # сколько студентов поставили тему в список
    your_position: int  # ваше место среди подавших заявку в порядке приоритета темы, с 1
    last_admitted_position: int  # место последнего принятого студента в том же порядке
    your_basis: PriorityBasis
    last_admitted_basis: PriorityBasis

    def describe(self) -> str:
        basis = {PriorityBasis.TEACHER: "предпочтение преподавателя", PriorityBasis.LOTTERY: "жеребьёвка"}
        return (
            f"Все {self.slots} мест заняты студентами, которые у этой темы стоят выше вас. "
            f"Ваше место в очереди темы — {self.your_position} из {self.applicants} "
            f"(основание: {basis[self.your_basis]}), последнее принятое место — {self.last_admitted_position} "
            f"(основание: {basis[self.last_admitted_basis]})."
        )


@dataclass(frozen=True)
class StudentResult:
    """Результат студента: полученная тема и объяснения по темам списка выше неё."""

    student_id: StudentId
    topic_id: TopicId | None
    rank_received: int | None  # место полученной темы в списке студента, с 1
    explanations: tuple[TopicExplanation, ...]


def lottery_key(seed: str, student: StudentId) -> str:
    """Ключ жребия студента: SHA-256 от зерна и id. Не зависит от порядка входных данных."""
    return hashlib.sha256(f"{seed}\x1f{student}".encode()).hexdigest()


def lottery_order(seed: str, students: Iterable[StudentId]) -> list[StudentId]:
    """Порядок жребия: детерминирован зерном, при совпадении ключей — по строковому id."""
    _check_seed(seed)
    return sorted(set(students), key=lambda s: (lottery_key(seed, s), str(s)))


def topic_priorities(
    students: StudentLists, topics: Sequence[TopicInput], seed: str
) -> dict[TopicId, dict[StudentId, int]]:
    """Приоритет студентов у каждой темы (меньше — выше): кандидаты преподавателя, затем жребий."""
    _validate(students, topics, seed)
    lottery = lottery_order(seed, students)
    priorities: dict[TopicId, dict[StudentId, int]] = {}
    for topic in topics:
        order: dict[StudentId, int] = {}
        for candidate in topic.candidate_prefs:
            if candidate in students and candidate not in order:
                order[candidate] = len(order)
        for student in lottery:
            if student not in order:
                order[student] = len(order)
        priorities[topic.id] = order
    return priorities


class Allocation:
    """Результат распределения. Создаётся функцией :func:`allocate`."""

    def __init__(
        self,
        students: StudentLists,
        topics: Sequence[TopicInput],
        seed: str,
        assignment: dict[StudentId, TopicId | None],
        priorities: dict[TopicId, dict[StudentId, int]],
    ) -> None:
        self.seed = seed
        self.assignment = assignment
        self._students = {s: tuple(lst) for s, lst in students.items()}
        self._topics = {t.id: t for t in topics}
        self._priorities = priorities
        self._candidates = {t.id: {c for c in t.candidate_prefs if c in students} for t in topics}
        members: dict[TopicId, list[StudentId]] = {t.id: [] for t in topics}
        for student, topic in assignment.items():
            if topic is not None:
                members[topic].append(student)
        self.topic_members: dict[TopicId, tuple[StudentId, ...]] = {
            t: tuple(sorted(lst, key=priorities[t].__getitem__)) for t, lst in members.items()
        }

    def explain(self, student: StudentId) -> StudentResult:
        """Объяснение для студента по каждой теме его списка выше полученной (BR-06)."""
        if student not in self._students:
            raise KeyError(student)
        own_list = self._students[student]
        received = self.assignment[student]
        received_rank = own_list.index(received) + 1 if received is not None else None
        above = own_list if received is None else own_list[: received_rank - 1]
        return StudentResult(
            student_id=student,
            topic_id=received,
            rank_received=received_rank,
            explanations=tuple(self._explain_topic(student, t, own_list.index(t) + 1) for t in above),
        )

    def _basis(self, topic: TopicId, student: StudentId) -> PriorityBasis:
        return PriorityBasis.TEACHER if student in self._candidates[topic] else PriorityBasis.LOTTERY

    def _explain_topic(self, student: StudentId, topic: TopicId, rank: int) -> TopicExplanation:
        priority = self._priorities[topic]
        applicants = sorted((s for s, lst in self._students.items() if topic in lst), key=priority.__getitem__)
        members = self.topic_members[topic]
        slots = self._topics[topic].slots
        last_admitted = members[-1] if members else None
        # Отсутствие блокирующих пар гарантирует: тема заполнена, и все принятые стоят выше студента.
        if len(members) < slots or last_admitted is None or priority[last_admitted] > priority[student]:
            raise RuntimeError("Нарушено свойство распределения: найдена блокирующая пара")
        return TopicExplanation(
            topic_id=topic,
            rank_in_list=rank,
            slots=slots,
            applicants=len(applicants),
            your_position=applicants.index(student) + 1,
            last_admitted_position=applicants.index(last_admitted) + 1,
            your_basis=self._basis(topic, student),
            last_admitted_basis=self._basis(topic, last_admitted),
        )


def allocate(students: StudentLists, topics: Sequence[TopicInput], seed: str) -> Allocation:
    """Строит распределение студентопредлагающим алгоритмом отложенного согласия.

    Каждый свободный студент предлагает себя следующей теме своего списка; тема держит не больше ``slots``
    лучших по своему приоритету предложений и отклоняет худшее. Сложность — O(сумма длин списков × max(slots)).
    """
    priorities = topic_priorities(students, topics, seed)
    slots = {t.id: t.slots for t in topics}
    next_choice = dict.fromkeys(students, 0)
    held: dict[TopicId, list[StudentId]] = {t.id: [] for t in topics}
    free = deque(lottery_order(seed, students))

    while free:
        student = free.popleft()
        own_list = students[student]
        if next_choice[student] >= len(own_list):
            continue  # список исчерпан: студент остаётся без темы
        topic = own_list[next_choice[student]]
        next_choice[student] += 1
        held[topic].append(student)
        if len(held[topic]) > slots[topic]:
            rejected = max(held[topic], key=priorities[topic].__getitem__)
            held[topic].remove(rejected)
            free.append(rejected)

    assignment: dict[StudentId, TopicId | None] = dict.fromkeys(students)
    for topic, members in held.items():
        for student in members:
            assignment[student] = topic
    return Allocation(students, topics, seed, assignment, priorities)


def find_blocking_pairs(
    students: StudentLists,
    topics: Sequence[TopicInput],
    seed: str,
    assignment: Mapping[StudentId, TopicId | None],
) -> list[tuple[StudentId, TopicId]]:
    """Возвращает все блокирующие пары распределения (пустой список — распределение устойчиво)."""
    priorities = topic_priorities(students, topics, seed)
    slots = {t.id: t.slots for t in topics}
    members: dict[TopicId, list[StudentId]] = {t.id: [] for t in topics}
    for student, topic in assignment.items():
        if topic is not None:
            members[topic].append(student)

    pairs = []
    for student, own_list in students.items():
        received = assignment.get(student)
        better = own_list if received is None else own_list[: list(own_list).index(received)]
        for topic in better:
            priority = priorities[topic]
            has_room = len(members[topic]) < slots[topic]
            if has_room or any(priority[other] > priority[student] for other in members[topic]):
                pairs.append((student, topic))
    return pairs


def _check_seed(seed: str) -> None:
    if not isinstance(seed, str) or not seed:
        raise AllocationInputError("зерно жеребьёвки должно быть непустой строкой")


def _validate(students: StudentLists, topics: Sequence[TopicInput], seed: str) -> None:
    _check_seed(seed)
    topic_ids: set[TopicId] = set()
    for topic in topics:
        if topic.id in topic_ids:
            raise AllocationInputError(f"тема {topic.id!r} указана дважды")
        if not isinstance(topic.slots, int) or isinstance(topic.slots, bool) or topic.slots <= 0:
            raise AllocationInputError(f"квота темы {topic.id!r} должна быть целым числом больше 0")
        topic_ids.add(topic.id)
    for student, own_list in students.items():
        if len(set(own_list)) != len(own_list):
            raise AllocationInputError(f"в списке студента {student!r} тема повторяется: порядок должен быть строгим")
        unknown = [t for t in own_list if t not in topic_ids]
        if unknown:
            raise AllocationInputError(f"в списке студента {student!r} неизвестные темы: {unknown!r}")
