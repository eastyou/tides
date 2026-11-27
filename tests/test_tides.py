"""tides 的单元测试，仅使用标准库 unittest。"""

import html
import html.parser
import io
import math
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from typing import List, Tuple

import tides
from tides import (
    MAX_EVENTS,
    TideEvent,
    Question,
    classify_range,
    format_clock,
    make_questions,
    moon_phase_name,
    next_tides,
    parse_clock,
    render_demo,
    render_sheet,
    render_table,
    tidal_range,
    tide_type,
)
from tides.cli import main


class _TrackingParser(html.parser.HTMLParser):
    def __init__(self) -> None:
        html.parser.HTMLParser.__init__(self)
        self.tags: List[str] = []

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, str]]) -> None:
        self.tags.append(tag)


def parse_html(text: str) -> List[str]:
    parser = _TrackingParser()
    parser.feed(text)
    parser.close()
    return parser.tags


def run_cli(argv: List[str]) -> Tuple[int, str, str]:
    out = io.StringIO()
    err = io.StringIO()
    code = 0
    with redirect_stdout(out), redirect_stderr(err):
        try:
            code = main(argv)
        except SystemExit as exc:
            code = int(exc.code) if exc.code is not None else 0
    return code, out.getvalue(), err.getvalue()


class TestMoonPhase(unittest.TestCase):
    def test_new_moon(self) -> None:
        self.assertEqual(moon_phase_name(0.0), "新月")

    def test_first_quarter(self) -> None:
        self.assertEqual(moon_phase_name(7.38), "上弦月")

    def test_full_moon(self) -> None:
        self.assertEqual(moon_phase_name(14.77), "满月")

    def test_last_quarter(self) -> None:
        self.assertEqual(moon_phase_name(22.15), "下弦月")

    def test_waxing_crescent(self) -> None:
        self.assertEqual(moon_phase_name(3.69), "峨眉月")

    def test_waxing_gibbous(self) -> None:
        self.assertEqual(moon_phase_name(11.07), "盈凸月")

    def test_waning_gibbous(self) -> None:
        self.assertEqual(moon_phase_name(18.46), "亏凸月")

    def test_waning_crescent(self) -> None:
        self.assertEqual(moon_phase_name(25.84), "残月")

    def test_cycle_end_is_new_moon(self) -> None:
        self.assertEqual(moon_phase_name(29.53), "新月")

    def test_integer_age_accepted(self) -> None:
        self.assertEqual(moon_phase_name(0), "新月")

    def test_negative_age_rejected(self) -> None:
        with self.assertRaises(ValueError):
            moon_phase_name(-0.01)

    def test_too_large_age_rejected(self) -> None:
        with self.assertRaises(ValueError):
            moon_phase_name(29.54)

    def test_nan_rejected(self) -> None:
        with self.assertRaises(ValueError):
            moon_phase_name(float("nan"))

    def test_inf_rejected(self) -> None:
        with self.assertRaises(ValueError):
            moon_phase_name(float("inf"))

    def test_bool_rejected(self) -> None:
        with self.assertRaises(ValueError):
            moon_phase_name(True)

    def test_text_rejected(self) -> None:
        with self.assertRaises(ValueError):
            moon_phase_name("0")  # type: ignore[arg-type]

    def test_phase_boundary_just_below_quarter(self) -> None:
        self.assertEqual(moon_phase_name(5.5), "峨眉月")

    def test_phase_boundary_just_above_quarter(self) -> None:
        self.assertEqual(moon_phase_name(5.6), "上弦月")


class TestTideType(unittest.TestCase):
    def test_new_moon_is_spring(self) -> None:
        self.assertEqual(tide_type(0.0), "大潮")

    def test_full_moon_is_spring(self) -> None:
        self.assertEqual(tide_type(14.77), "大潮")

    def test_first_quarter_is_neap(self) -> None:
        self.assertEqual(tide_type(7.38), "小潮")

    def test_last_quarter_is_neap(self) -> None:
        self.assertEqual(tide_type(22.15), "小潮")

    def test_mid_cycle_is_ordinary(self) -> None:
        self.assertEqual(tide_type(11.07), "平日")

    def test_waning_crescent_is_ordinary(self) -> None:
        self.assertEqual(tide_type(25.84), "平日")

    def test_invalid_age_rejected(self) -> None:
        with self.assertRaises(ValueError):
            tide_type(30.0)


class TestClock(unittest.TestCase):
    def test_parse_midnight(self) -> None:
        self.assertEqual(parse_clock("00:00"), 0)

    def test_parse_last_minute(self) -> None:
        self.assertEqual(parse_clock("23:59"), 1439)

    def test_parse_six(self) -> None:
        self.assertEqual(parse_clock("06:00"), 360)

    def test_parse_single_digit_hour_rejected(self) -> None:
        with self.assertRaises(ValueError):
            parse_clock("6:00")

    def test_parse_bad_hour_rejected(self) -> None:
        with self.assertRaises(ValueError):
            parse_clock("24:00")

    def test_parse_bad_minute_rejected(self) -> None:
        with self.assertRaises(ValueError):
            parse_clock("12:60")

    def test_parse_space_rejected(self) -> None:
        with self.assertRaises(ValueError):
            parse_clock("06:00 ")

    def test_parse_empty_rejected(self) -> None:
        with self.assertRaises(ValueError):
            parse_clock("")

    def test_parse_non_string_rejected(self) -> None:
        with self.assertRaises(ValueError):
            parse_clock(600)  # type: ignore[arg-type]

    def test_format_clock_zero(self) -> None:
        self.assertEqual(format_clock(0), "00:00")

    def test_format_clock_noon(self) -> None:
        self.assertEqual(format_clock(720), "12:00")

    def test_format_clock_out_of_range(self) -> None:
        with self.assertRaises(ValueError):
            format_clock(1440)

    def test_format_clock_bool_rejected(self) -> None:
        with self.assertRaises(ValueError):
            format_clock(True)  # type: ignore[arg-type]


class TestNextTides(unittest.TestCase):
    def test_standard_four_events(self) -> None:
        events = next_tides("06:00", 4)
        self.assertEqual(
            [(event.time, event.kind) for event in events],
            [("06:00", "高潮"), ("12:12", "低潮"), ("18:25", "高潮"), ("00:38", "低潮")],
        )

    def test_next_day_flags(self) -> None:
        events = next_tides("06:00", 4)
        self.assertEqual([event.next_day for event in events], [False, False, False, True])

    def test_count_one(self) -> None:
        events = next_tides("09:10", 1)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].time, "09:10")
        self.assertEqual(events[0].kind, "高潮")

    def test_count_maximum(self) -> None:
        events = next_tides("06:00", MAX_EVENTS)
        self.assertEqual(len(events), MAX_EVENTS)

    def test_count_zero_rejected(self) -> None:
        with self.assertRaises(ValueError):
            next_tides("06:00", 0)

    def test_count_too_many_rejected(self) -> None:
        with self.assertRaises(ValueError):
            next_tides("06:00", 9)

    def test_count_float_rejected(self) -> None:
        with self.assertRaises(ValueError):
            next_tides("06:00", 4.0)  # type: ignore[arg-type]

    def test_count_bool_rejected(self) -> None:
        with self.assertRaises(ValueError):
            next_tides("06:00", True)

    def test_start_non_string_rejected(self) -> None:
        with self.assertRaises(ValueError):
            next_tides(600, 2)  # type: ignore[arg-type]

    def test_midnight_wrap(self) -> None:
        events = next_tides("23:59", 3)
        self.assertEqual(events[0].time, "23:59")
        self.assertEqual(events[1].time, "06:12")
        self.assertTrue(events[1].next_day)
        self.assertTrue(events[2].next_day)

    def test_alternating_kinds(self) -> None:
        events = next_tides("00:30", 6)
        self.assertEqual(
            [event.kind for event in events],
            ["高潮", "低潮", "高潮", "低潮", "高潮", "低潮"],
        )

    def test_no_cumulative_drift(self) -> None:
        events = next_tides("06:00", 8)
        self.assertEqual(
            [event.time for event in events],
            ["06:00", "12:12", "18:25", "00:38", "06:50", "13:02", "19:15", "01:28"],
        )

    def test_second_day_flag_identifies_wrap(self) -> None:
        events = next_tides("22:00", 2)
        self.assertFalse(events[0].next_day)
        self.assertTrue(events[1].next_day)
        self.assertEqual(events[1].time, "04:12")

    def test_event_dataclass_fields(self) -> None:
        event = next_tides("06:00", 1)[0]
        self.assertIsInstance(event, TideEvent)
        self.assertIsInstance(event.time, str)
        self.assertIsInstance(event.kind, str)
        self.assertIsInstance(event.next_day, bool)

    def test_all_times_in_valid_range(self) -> None:
        for event in next_tides("00:00", 8):
            self.assertGreaterEqual(parse_clock(event.time), 0)
            self.assertLessEqual(parse_clock(event.time), 1439)


class TestTidalRange(unittest.TestCase):
    def test_basic_range(self) -> None:
        self.assertEqual(tidal_range(3.60, 1.20), 2.40)

    def test_range_is_float(self) -> None:
        self.assertIsInstance(tidal_range(3, 1), float)

    def test_small_range(self) -> None:
        self.assertAlmostEqual(tidal_range(1.05, 0.80), 0.25, places=2)

    def test_equal_rejected(self) -> None:
        with self.assertRaises(ValueError):
            tidal_range(2.0, 2.0)

    def test_low_greater_rejected(self) -> None:
        with self.assertRaises(ValueError):
            tidal_range(1.0, 2.0)

    def test_nan_rejected(self) -> None:
        with self.assertRaises(ValueError):
            tidal_range(float("nan"), 1.0)

    def test_inf_rejected(self) -> None:
        with self.assertRaises(ValueError):
            tidal_range(3.0, float("-inf"))

    def test_bool_rejected(self) -> None:
        with self.assertRaises(ValueError):
            tidal_range(True, 0.5)

    def test_text_rejected(self) -> None:
        with self.assertRaises(ValueError):
            tidal_range("3.6", 1.2)  # type: ignore[arg-type]

    def test_classify_zero(self) -> None:
        self.assertEqual(classify_range(0.0), "小潮差")

    def test_classify_small(self) -> None:
        self.assertEqual(classify_range(0.99), "小潮差")

    def test_classify_exact_one(self) -> None:
        self.assertEqual(classify_range(1.0), "中潮差")

    def test_classify_middle(self) -> None:
        self.assertEqual(classify_range(2.0), "中潮差")

    def test_classify_exact_two_five(self) -> None:
        self.assertEqual(classify_range(2.5), "中潮差")

    def test_classify_large(self) -> None:
        self.assertEqual(classify_range(2.51), "大潮差")

    def test_classify_negative_rejected(self) -> None:
        with self.assertRaises(ValueError):
            classify_range(-0.1)

    def test_classify_nan_rejected(self) -> None:
        with self.assertRaises(ValueError):
            classify_range(float("nan"))

    def test_classify_bool_rejected(self) -> None:
        with self.assertRaises(ValueError):
            classify_range(False)


class TestQuestions(unittest.TestCase):
    def test_same_seed_reproducible(self) -> None:
        first = make_questions(20, 7)
        second = make_questions(20, 7)
        self.assertEqual(
            [(item.kind, item.prompt, item.answer, item.note) for item in first],
            [(item.kind, item.prompt, item.answer, item.note) for item in second],
        )

    def test_different_seed_differs(self) -> None:
        first = make_questions(8, 1)
        second = make_questions(8, 2)
        self.assertNotEqual([item.prompt for item in first], [item.prompt for item in second])

    def test_count_one(self) -> None:
        self.assertEqual(len(make_questions(1, 0)), 1)

    def test_count_maximum(self) -> None:
        self.assertEqual(len(make_questions(50, 1)), 50)

    def test_count_zero_rejected(self) -> None:
        with self.assertRaises(ValueError):
            make_questions(0, 1)

    def test_count_too_many_rejected(self) -> None:
        with self.assertRaises(ValueError):
            make_questions(51, 1)

    def test_seed_negative_rejected(self) -> None:
        with self.assertRaises(ValueError):
            make_questions(4, -1)

    def test_seed_too_large_rejected(self) -> None:
        with self.assertRaises(ValueError):
            make_questions(4, 2 ** 31)

    def test_seed_not_integer_rejected(self) -> None:
        with self.assertRaises(ValueError):
            make_questions(4, 1.5)  # type: ignore[arg-type]

    def test_seed_bool_rejected(self) -> None:
        with self.assertRaises(ValueError):
            make_questions(4, True)

    def test_count_not_integer_rejected(self) -> None:
        with self.assertRaises(ValueError):
            make_questions(4.0, 1)  # type: ignore[arg-type]

    def test_all_kinds_covered(self) -> None:
        kinds = {item.kind for item in make_questions(4, 1)}
        self.assertEqual(kinds, {"月相与潮汐类型", "潮时推算", "潮差计算", "读潮汐表"})

    def test_question_fields_non_empty(self) -> None:
        for item in make_questions(30, 3):
            self.assertIsInstance(item, Question)
            self.assertTrue(item.kind)
            self.assertTrue(item.prompt)
            self.assertTrue(item.answer)
            self.assertTrue(item.note)

    def test_range_answers_include_grade(self) -> None:
        for item in make_questions(20, 5):
            if item.kind == "潮差计算":
                self.assertTrue(
                    item.answer.endswith("小潮差")
                    or item.answer.endswith("中潮差")
                    or item.answer.endswith("大潮差")
                )

    def test_table_questions_mention_table(self) -> None:
        for item in make_questions(16, 4):
            if item.kind == "读潮汐表":
                self.assertIn("潮汐表", item.prompt)


class TestRender(unittest.TestCase):
    def test_table_parses(self) -> None:
        page = render_table(0.0)
        self.assertIn("html", parse_html(page))

    def test_table_contains_phase_and_type(self) -> None:
        page = render_table(14.77)
        self.assertIn("满月", page)
        self.assertIn("大潮", page)

    def test_table_contains_four_events(self) -> None:
        page = render_table(0.0)
        self.assertIn("06:00", page)
        self.assertIn("12:12", page)
        self.assertIn("18:25", page)
        self.assertIn("00:38", page)

    def test_table_invalid_age_rejected(self) -> None:
        with self.assertRaises(ValueError):
            render_table(30.0)

    def test_table_notes_not_navigation(self) -> None:
        page = render_table(0.0)
        self.assertIn("不能作为航海潮汐表使用", page)

    def test_sheet_parses(self) -> None:
        page = render_sheet(make_questions(4, 1), False)
        self.assertIn("html", parse_html(page))

    def test_sheet_answers_shown(self) -> None:
        page = render_sheet(make_questions(4, 1), True)
        self.assertIn("参考答案", page)

    def test_sheet_answers_hidden(self) -> None:
        page = render_sheet(make_questions(4, 1), False)
        self.assertNotIn("参考答案", page)

    def test_sheet_numbering(self) -> None:
        page = render_sheet(make_questions(3, 1), False)
        self.assertIn("第 1 题", page)
        self.assertIn("第 3 题", page)

    def test_sheet_escapes_prompt_and_answer(self) -> None:
        question = Question(
            "测试",
            "题目 <script>alert(1)</script>",
            "答案 ZQX_ONLY",
            "提示 <b>加粗</b>",
        )
        page = render_sheet([question], True)
        self.assertNotIn("<script>", page)
        self.assertIn("&lt;script&gt;", page)
        self.assertIn("ZQX_ONLY", page)
        self.assertNotIn("<b>加粗</b>", page)

    def test_sheet_hides_answer_text_without_answers(self) -> None:
        question = Question("测试", "题目内容", "ZQX_ONLY", "")
        page = render_sheet([question], False)
        self.assertNotIn("ZQX_ONLY", page)

    def test_sheet_empty_rejected(self) -> None:
        with self.assertRaises(ValueError):
            render_sheet([], False)

    def test_sheet_wrong_type_rejected(self) -> None:
        with self.assertRaises(ValueError):
            render_sheet(["not a question"], False)  # type: ignore[list-item]

    def test_demo_parses(self) -> None:
        page = render_demo()
        self.assertIn("html", parse_html(page))

    def test_demo_contains_svg(self) -> None:
        self.assertIn("<svg", render_demo())

    def test_demo_mentions_spring_and_neap(self) -> None:
        page = render_demo()
        self.assertIn("大潮", page)
        self.assertIn("小潮", page)
        self.assertIn("372.5", page)

    def test_table_escapes_moon_age_display(self) -> None:
        page = render_table(0.0)
        self.assertIn("月龄 0.00 天", page)


class TestCli(unittest.TestCase):
    def test_help(self) -> None:
        code, out, _ = run_cli(["--help"])
        self.assertEqual(code, 0)
        self.assertIn("tides", out)

    def test_no_command_rejected(self) -> None:
        code, _, _ = run_cli([])
        self.assertEqual(code, 2)

    def test_unknown_command_rejected(self) -> None:
        code, _, _ = run_cli(["nope"])
        self.assertEqual(code, 2)

    def test_phase_ok(self) -> None:
        code, out, err = run_cli(["phase", "--moon-age", "0"])
        self.assertEqual(code, 0)
        self.assertIn("新月，大潮", out)
        self.assertEqual(err, "")

    def test_phase_invalid_range(self) -> None:
        code, _, err = run_cli(["phase", "--moon-age", "30"])
        self.assertEqual(code, 2)
        self.assertIn("错误：", err)

    def test_phase_non_numeric(self) -> None:
        code, _, err = run_cli(["phase", "--moon-age", "abc"])
        self.assertEqual(code, 2)
        self.assertIn("错误：", err)

    def test_phase_nan(self) -> None:
        code, _, err = run_cli(["phase", "--moon-age", "nan"])
        self.assertEqual(code, 2)
        self.assertIn("错误：", err)

    def test_times_ok(self) -> None:
        code, out, _ = run_cli(["times", "--start", "06:00", "--count", "4"])
        self.assertEqual(code, 0)
        self.assertIn("06:00 高潮", out)
        self.assertIn("12:12 低潮", out)
        self.assertIn("00:38 低潮（次日）", out)

    def test_times_invalid_start(self) -> None:
        code, _, err = run_cli(["times", "--start", "6:00", "--count", "2"])
        self.assertEqual(code, 2)
        self.assertIn("错误：", err)

    def test_times_count_too_large(self) -> None:
        code, _, err = run_cli(["times", "--start", "06:00", "--count", "9"])
        self.assertEqual(code, 2)
        self.assertIn("错误：", err)

    def test_times_count_non_numeric(self) -> None:
        code, _, err = run_cli(["times", "--start", "06:00", "--count", "x"])
        self.assertEqual(code, 2)
        self.assertIn("错误：", err)

    def test_range_ok(self) -> None:
        code, out, _ = run_cli(["range", "--high", "3.60", "--low", "1.20"])
        self.assertEqual(code, 0)
        self.assertIn("潮差 2.40 m", out)
        self.assertIn("中潮差", out)

    def test_range_invalid_order(self) -> None:
        code, _, err = run_cli(["range", "--high", "1.0", "--low", "2.0"])
        self.assertEqual(code, 2)
        self.assertIn("错误：", err)

    def test_range_non_numeric(self) -> None:
        code, _, err = run_cli(["range", "--high", "abc", "--low", "1.0"])
        self.assertEqual(code, 2)
        self.assertIn("错误：", err)

    def test_table_stdout(self) -> None:
        code, out, _ = run_cli(["table", "--moon-age", "0"])
        self.assertEqual(code, 0)
        self.assertIn("潮汐时刻表", out)

    def test_table_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "table.html")
            code, _, _ = run_cli(["table", "--moon-age", "0", "-o", path])
            self.assertEqual(code, 0)
            self.assertTrue(os.path.isfile(path))
            with open(path, "r", encoding="utf-8") as handle:
                self.assertIn("<!DOCTYPE html>", handle.read())

    def test_sheet_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "sheet.html")
            code, _, _ = run_cli(["sheet", "--count", "8", "--seed", "1", "-o", path])
            self.assertEqual(code, 0)
            self.assertTrue(os.path.isfile(path))

    def test_sheet_with_answers(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "sheet_answers.html")
            code, _, _ = run_cli(
                ["sheet", "--count", "4", "--seed", "2", "-o", path, "--answers"]
            )
            self.assertEqual(code, 0)
            with open(path, "r", encoding="utf-8") as handle:
                self.assertIn("参考答案", handle.read())

    def test_sheet_invalid_count(self) -> None:
        code, _, err = run_cli(["sheet", "--count", "0"])
        self.assertEqual(code, 2)
        self.assertIn("错误：", err)

    def test_sheet_invalid_seed(self) -> None:
        code, _, err = run_cli(["sheet", "--seed", "-1"])
        self.assertEqual(code, 2)
        self.assertIn("错误：", err)

    def test_demo_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "demo.html")
            code, _, _ = run_cli(["demo", "-o", path])
            self.assertEqual(code, 0)
            with open(path, "r", encoding="utf-8") as handle:
                self.assertIn("<svg", handle.read())

    def test_demo_stdout(self) -> None:
        code, out, _ = run_cli(["demo"])
        self.assertEqual(code, 0)
        self.assertIn("潮汐演示", out)

    def test_write_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "missing_dir", "table.html")
            code, _, err = run_cli(["table", "-o", path])
            self.assertEqual(code, 2)
            self.assertIn("错误：", err)


class TestApi(unittest.TestCase):
    def test_version(self) -> None:
        self.assertEqual(tides.__version__, "0.1.0")

    def test_exports_callable(self) -> None:
        for name in (
            "moon_phase_name",
            "tide_type",
            "next_tides",
            "tidal_range",
            "classify_range",
            "make_questions",
            "render_table",
            "render_sheet",
            "render_demo",
        ):
            self.assertTrue(callable(getattr(tides, name)))

    def test_question_dataclass(self) -> None:
        question = Question("类型", "题目", "答案")
        self.assertEqual(question.note, "")

    def test_escaped_text_is_safe(self) -> None:
        self.assertEqual(html.escape("<潮汐>"), "&lt;潮汐&gt;")


if __name__ == "__main__":
    unittest.main()
