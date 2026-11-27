"""潮汐教学简化模型的核心计算。

本模块只用于地理与地球科学的教学演示，不是航海潮汐表。
所有时刻均为理想化的半日潮，间隔固定为 6 小时 12.5 分（372.5 分钟）。
"""

import math
import re
from dataclasses import dataclass
from typing import List, Tuple

LUNAR_CYCLE_DAYS: float = 29.53
"""朔望月长度，单位：天。"""

MOON_AGE_MAX: float = 29.53
"""允许输入的最大月龄，单位：天。"""

SEMIDIURNAL_MINUTES: float = 372.5
"""半日潮相邻两次潮汐的间隔，单位：分钟。"""

MAX_EVENTS: int = 8
"""单次最多推算的潮汐次数。"""

MAX_QUESTIONS: int = 50
"""练习纸最多题目数。"""

SEED_LIMIT: int = 2 ** 31
"""随机种子的上界（不包含）。"""

_PHASE_BOUNDS: List[Tuple[float, str]] = [
    (1.845625, "新月"),
    (5.536875, "峨眉月"),
    (9.228125, "上弦月"),
    (12.919375, "盈凸月"),
    (16.610625, "满月"),
    (20.301875, "亏凸月"),
    (23.993125, "下弦月"),
    (27.684375, "残月"),
]

_SPRING_PHASES: Tuple[str, ...] = ("新月", "满月")
_NEAP_PHASES: Tuple[str, ...] = ("上弦月", "下弦月")

_CLOCK_PATTERN = re.compile(r"([0-9]{2}):([0-9]{2})")


@dataclass
class TideEvent:
    """一次潮汐事件。

    字段：
    - time：当日时刻，格式 HH:MM。
    - kind：潮汐类型，高潮或低潮。
    - next_day：是否发生在起始日之后（跨日）。
    """

    time: str
    kind: str
    next_day: bool


def _ensure_finite_number(value: object, name: str) -> float:
    """把外部输入转成有限浮点数，拒绝 bool、非数值、NaN 与 Inf。"""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("%s 必须是数值：%r" % (name, value))
    number = float(value)
    if math.isnan(number) or math.isinf(number):
        raise ValueError("%s 必须是有限数值：%r" % (name, value))
    return number


def validate_moon_age(moon_age: float) -> float:
    """校验月龄范围 0..29.53，返回浮点值。"""
    age = _ensure_finite_number(moon_age, "月龄")
    if age < 0.0 or age > MOON_AGE_MAX:
        raise ValueError("月龄必须在 0..29.53 之间：%s" % moon_age)
    return age


def validate_count(count: int, maximum: int, name: str) -> int:
    """校验 1..maximum 之间的整数，bool 不算整数。"""
    if isinstance(count, bool) or not isinstance(count, int):
        raise ValueError("%s 必须是整数：%r" % (name, count))
    if count < 1 or count > maximum:
        raise ValueError("%s 必须在 1..%d 之间：%d" % (name, maximum, count))
    return count


def validate_seed(seed: int) -> int:
    """校验随机种子为 0..2**31-1 的整数。"""
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("随机种子必须是整数：%r" % (seed,))
    if seed < 0 or seed >= SEED_LIMIT:
        raise ValueError("随机种子必须在 0..2147483647 之间：%d" % seed)
    return seed


def format_clock(total_minutes: int) -> str:
    """把 0..1439 的分钟数格式化成 HH:MM。"""
    if isinstance(total_minutes, bool) or not isinstance(total_minutes, int):
        raise ValueError("分钟数必须是整数：%r" % (total_minutes,))
    if total_minutes < 0 or total_minutes >= 1440:
        raise ValueError("分钟数必须在 0..1439 之间：%d" % total_minutes)
    return "%02d:%02d" % (total_minutes // 60, total_minutes % 60)


def parse_clock(text: str) -> int:
    """严格解析 HH:MM 时刻，返回当日累计分钟数。"""
    if not isinstance(text, str):
        raise ValueError("时刻必须是字符串：%r" % (text,))
    matched = _CLOCK_PATTERN.fullmatch(text)
    if matched is None:
        raise ValueError("时刻格式必须为 HH:MM，例如 06:00：%s" % text)
    hour = int(matched.group(1))
    minute = int(matched.group(2))
    if hour > 23 or minute > 59:
        raise ValueError("时刻必须在 00:00..23:59 之间：%s" % text)
    return hour * 60 + minute


def moon_phase_name(moon_age: float) -> str:
    """根据月龄返回月相名称。

    0 天为新月，7.38 天为上弦月，14.77 天为满月，22.15 天为下弦月。
    月龄 29.53 天回到新月。
    """
    age = validate_moon_age(moon_age)
    for bound, name in _PHASE_BOUNDS:
        if age < bound:
            return name
    return "新月"


def tide_type(moon_age: float) -> str:
    """根据月龄返回潮汐类型：大潮、小潮或平日。

    新月与满月附近日月引潮力叠加，为大潮；上弦月与下弦月附近
    日月引潮力相互削弱，为小潮；其余时段为平日。
    """
    phase = moon_phase_name(moon_age)
    if phase in _SPRING_PHASES:
        return "大潮"
    if phase in _NEAP_PHASES:
        return "小潮"
    return "平日"


def next_tides(start: str, count: int) -> List[TideEvent]:
    """从 start 起按 372.5 分钟间隔推算 count 次潮汐。

    使用累计分钟数计算，最后才四舍五入并对 1440 取模，避免逐次
    取整造成的累计漂移。第一次为高潮，之后高潮低潮交替。
    """
    validate_count(count, MAX_EVENTS, "潮汐次数")
    base_minutes = parse_clock(start)
    events: List[TideEvent] = []
    for index in range(count):
        offset = base_minutes + index * SEMIDIURNAL_MINUTES
        rounded = int(round(offset))
        day_index = rounded // 1440
        minute_of_day = rounded % 1440
        kind = "高潮" if index % 2 == 0 else "低潮"
        events.append(TideEvent(format_clock(minute_of_day), kind, day_index >= 1))
    return events


def tidal_range(high: float, low: float) -> float:
    """计算潮差（高潮位减低潮位），保留两位小数。"""
    high_value = _ensure_finite_number(high, "高潮位")
    low_value = _ensure_finite_number(low, "低潮位")
    if high_value <= low_value:
        raise ValueError("高潮位必须大于低潮位：%s <= %s" % (high, low))
    return round(high_value - low_value, 2)


def classify_range(value: float) -> str:
    """按潮差大小分级：小于 1.0 小潮差，1.0..2.5 中潮差，大于 2.5 大潮差。"""
    number = _ensure_finite_number(value, "潮差")
    if number < 0.0:
        raise ValueError("潮差不能为负数：%s" % value)
    if number < 1.0:
        return "小潮差"
    if number <= 2.5:
        return "中潮差"
    return "大潮差"
