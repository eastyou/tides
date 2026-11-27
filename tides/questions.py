"""潮汐练习纸的题目生成。"""

import random
from dataclasses import dataclass
from typing import Callable, Dict, List

from .core import (
    MAX_QUESTIONS,
    MOON_AGE_MAX,
    format_clock,
    moon_phase_name,
    next_tides,
    tide_type,
    tidal_range,
    classify_range,
    validate_count,
    validate_seed,
)


@dataclass
class Question:
    """一道练习纸题目。"""

    kind: str
    prompt: str
    answer: str
    note: str = ""


def _question_phase(rng: random.Random) -> Question:
    age = round(rng.uniform(0.0, MOON_AGE_MAX), 2)
    phase = moon_phase_name(age)
    kind = tide_type(age)
    prompt = "月龄 %.2f 天时，月相名称和潮汐类型分别是什么？" % age
    return Question(
        "月相与潮汐类型",
        prompt,
        "%s，%s" % (phase, kind),
        "月龄 0 天为新月，14.77 天附近为满月；新月和满月附近为大潮。",
    )


def _question_times(rng: random.Random) -> Question:
    start = format_clock(rng.randrange(0, 24 * 60))
    step = rng.randint(1, 3)
    events = next_tides(start, step + 1)
    target = events[step]
    suffix = "（次日）" if target.next_day else ""
    prompt = (
        "某地半日潮相邻两次潮汐间隔 6 小时 12.5 分。已知 %s 为高潮，"
        "第 %d 次潮汐是什么类型，出现在什么时刻？（四舍五入到分钟）"
        % (start, step + 1)
    )
    answer = "%s %s%s" % (target.time, target.kind, suffix)
    return Question(
        "潮时推算",
        prompt,
        answer,
        "起始分钟加上（次数-1）乘 372.5，再对 1440 取模。",
    )


def _question_range(rng: random.Random) -> Question:
    high = round(rng.uniform(1.0, 5.0), 2)
    max_drop = min(high - 0.2, 2.8)
    low = round(high - rng.uniform(0.3, max_drop), 2)
    value = tidal_range(high, low)
    grade = classify_range(value)
    prompt = (
        "某地高潮位为 %.2f m，低潮位为 %.2f m，求潮差（保留两位小数）"
        "并判断潮差等级。" % (high, low)
    )
    return Question(
        "潮差计算",
        prompt,
        "%.2f m，%s" % (value, grade),
        "潮差 = 高潮位 - 低潮位；小于 1.0 m 为小潮差，1.0..2.5 m 为中潮差，大于 2.5 m 为大潮差。",
    )


def _question_table(rng: random.Random) -> Question:
    age = round(rng.uniform(0.0, MOON_AGE_MAX), 2)
    start = format_clock(rng.randrange(0, 24 * 60))
    events = next_tides(start, 4)
    rendered = "；".join(
        "%s %s%s" % (event.time, event.kind, "（次日）" if event.next_day else "")
        for event in events
    )
    choice = rng.randint(0, 3)
    if choice == 0:
        suffix = "（次日）" if events[1].next_day else ""
        sub_question = "第 2 次潮汐出现在什么时刻？"
        answer = "%s%s" % (events[1].time, suffix)
    elif choice == 1:
        sub_question = "第 3 次潮汐是高潮还是低潮？"
        answer = events[2].kind
    elif choice == 2:
        sub_question = "第 4 次潮汐是否发生在次日？"
        answer = "是" if events[3].next_day else "否"
    else:
        sub_question = "该月龄对应的潮汐类型是什么？"
        answer = tide_type(age)
    prompt = "潮汐表（月龄 %.2f 天，%s 起算，共 4 次）：%s。%s" % (
        age,
        start,
        rendered,
        sub_question,
    )
    return Question(
        "读潮汐表",
        prompt,
        answer,
        "从表中直接读取时刻、潮汐类型与是否跨日。",
    )


_BUILDERS: Dict[str, Callable[[random.Random], Question]] = {
    "phase": _question_phase,
    "times": _question_times,
    "range": _question_range,
    "table": _question_table,
}


def make_questions(count: int, seed: int) -> List[Question]:
    """按种子生成 count 道练习纸题目，同一种子结果一致。"""
    count_value = validate_count(count, MAX_QUESTIONS, "题目数量")
    seed_value = validate_seed(seed)
    rng = random.Random(seed_value)
    order = ["phase", "times", "range", "table"]
    rng.shuffle(order)
    questions: List[Question] = []
    for index in range(count_value):
        key = order[index % 4]
        questions.append(_BUILDERS[key](rng))
    return questions
