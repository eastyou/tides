"""tides：潮汐教学简化模型。

提供月相判断、潮汐类型、潮时推算、潮差分级、练习纸与演示页生成。
本包不是航海潮汐表，只用于课堂教学。
"""

from .core import (
    LUNAR_CYCLE_DAYS,
    MAX_EVENTS,
    MAX_QUESTIONS,
    MOON_AGE_MAX,
    SEMIDIURNAL_MINUTES,
    TideEvent,
    classify_range,
    format_clock,
    moon_phase_name,
    next_tides,
    parse_clock,
    tidal_range,
    tide_type,
    validate_moon_age,
)
from .questions import Question, make_questions
from .render import render_demo, render_sheet, render_table

__version__ = "0.1.0"

__all__ = [
    "LUNAR_CYCLE_DAYS",
    "MAX_EVENTS",
    "MAX_QUESTIONS",
    "MOON_AGE_MAX",
    "SEMIDIURNAL_MINUTES",
    "TideEvent",
    "Question",
    "classify_range",
    "format_clock",
    "moon_phase_name",
    "next_tides",
    "parse_clock",
    "tidal_range",
    "tide_type",
    "validate_moon_age",
    "make_questions",
    "render_demo",
    "render_sheet",
    "render_table",
    "__version__",
]
