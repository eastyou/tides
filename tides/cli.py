"""tides 命令行入口。"""

import argparse
import math
import sys
from typing import List, Optional, Sequence

from .core import (
    classify_range,
    moon_phase_name,
    next_tides,
    tidal_range,
    tide_type,
)
from .questions import make_questions
from .render import render_demo, render_sheet, render_table


def _ensure_utf8_console() -> None:
    """尽力把标准输出与标准错误切换为 UTF-8，失败时忽略。"""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is None:
            continue
        try:
            reconfigure(encoding="utf-8")
        except (ValueError, OSError):
            continue


def _as_float(text: str, name: str) -> float:
    try:
        value = float(text)
    except (TypeError, ValueError):
        raise ValueError("%s 必须是数值：%s" % (name, text))
    if math.isnan(value) or math.isinf(value):
        raise ValueError("%s 必须是有限数值：%s" % (name, text))
    return value


def _as_int(text: str, name: str) -> int:
    try:
        value = int(text)
    except (TypeError, ValueError):
        raise ValueError("%s 必须是整数：%s" % (name, text))
    return value


def _write_text(path: str, text: str) -> None:
    try:
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)
    except OSError as exc:
        raise ValueError("无法写入文件 %s：%s" % (path, exc))


def _emit(path: Optional[str], text: str) -> None:
    if path is None:
        sys.stdout.write(text)
        if not text.endswith("\n"):
            sys.stdout.write("\n")
        return
    _write_text(path, text)
    print("已写入 %s" % path)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="tides",
        description="潮汐教学简化模型（不是航海潮汐表）",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    phase = subparsers.add_parser("phase", help="根据月龄判断月相与潮汐类型")
    phase.add_argument("--moon-age", required=True, metavar="DAYS", help="月龄，0..29.53 天")

    times = subparsers.add_parser("times", help="推算连续潮汐时刻")
    times.add_argument("--start", default="06:00", metavar="HH:MM", help="起始时刻，默认 06:00")
    times.add_argument("--count", default="4", metavar="N", help="推算次数，1..8，默认 4")

    range_parser = subparsers.add_parser("range", help="计算潮差并分级")
    range_parser.add_argument("--high", required=True, metavar="M", help="高潮位，单位米")
    range_parser.add_argument("--low", required=True, metavar="M", help="低潮位，单位米")

    table = subparsers.add_parser("table", help="生成当日潮汐时刻表")
    table.add_argument("--moon-age", default="0", metavar="DAYS", help="月龄，0..29.53 天")
    table.add_argument("-o", "--output", default=None, metavar="PATH", help="输出 HTML 文件")

    sheet = subparsers.add_parser("sheet", help="生成 A4 练习纸")
    sheet.add_argument("--count", default="8", metavar="N", help="题目数量，1..50，默认 8")
    sheet.add_argument("--seed", default="1", metavar="SEED", help="随机种子，默认 1")
    sheet.add_argument("-o", "--output", default=None, metavar="PATH", help="输出 HTML 文件")
    sheet.add_argument("--answers", action="store_true", help="附加参考答案页")

    demo = subparsers.add_parser("demo", help="生成潮汐演示页")
    demo.add_argument("-o", "--output", default=None, metavar="PATH", help="输出 HTML 文件")

    return parser


def _run(args: argparse.Namespace) -> int:
    command = args.command

    if command == "phase":
        age = _as_float(args.moon_age, "月龄")
        print("%s，%s" % (moon_phase_name(age), tide_type(age)))
        return 0

    if command == "times":
        start = args.start
        count = _as_int(args.count, "潮汐次数")
        events = next_tides(start, count)
        lines: List[str] = []
        for event in events:
            suffix = "（次日）" if event.next_day else ""
            lines.append("%s %s%s" % (event.time, event.kind, suffix))
        sys.stdout.write("\n".join(lines) + "\n")
        return 0

    if command == "range":
        high = _as_float(args.high, "高潮位")
        low = _as_float(args.low, "低潮位")
        value = tidal_range(high, low)
        print("潮差 %.2f m，%s" % (value, classify_range(value)))
        return 0

    if command == "table":
        age = _as_float(args.moon_age, "月龄")
        _emit(args.output, render_table(age))
        return 0

    if command == "sheet":
        count = _as_int(args.count, "题目数量")
        seed = _as_int(args.seed, "随机种子")
        questions = make_questions(count, seed)
        _emit(args.output, render_sheet(questions, bool(args.answers)))
        return 0

    if command == "demo":
        _emit(args.output, render_demo())
        return 0

    raise ValueError("未知子命令：%s" % command)


def main(argv: Optional[Sequence[str]] = None) -> int:
    """命令行主函数，成功返回 0，输入非法或写文件失败返回 2。"""
    _ensure_utf8_console()
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        return _run(args)
    except (TypeError, ValueError) as exc:
        print("错误：%s" % exc, file=sys.stderr)
        return 2
