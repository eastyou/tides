"""潮汐表格、练习纸与演示页的 HTML/SVG 渲染。

所有动态文本都经过 html.escape，HTML 与 SVG 均通过字符串拼接生成。
"""

import html
from typing import List, Sequence

from .core import (
    SEMIDIURNAL_MINUTES,
    TideEvent,
    moon_phase_name,
    next_tides,
    tide_type,
    validate_moon_age,
)
from .questions import Question

_BASE_STYLE = """
* { box-sizing: border-box; }
body {
  margin: 0;
  padding: 24px;
  background: #eef3f8;
  color: #22313f;
  font-family: "Noto Sans CJK SC", "PingFang SC", "Microsoft YaHei", sans-serif;
  line-height: 1.65;
}
.page {
  width: 210mm;
  min-height: 297mm;
  margin: 0 auto 24px auto;
  padding: 18mm 16mm;
  background: #ffffff;
  box-shadow: 0 8px 24px rgba(22, 48, 74, 0.12);
}
h1 { font-size: 26px; margin: 0 0 6px 0; color: #123a5c; }
h2 { font-size: 20px; margin: 22px 0 10px 0; color: #15527f; }
.meta { color: #51667a; margin: 0 0 16px 0; }
table { width: 100%; border-collapse: collapse; margin: 12px 0 18px 0; }
th, td { border: 1px solid #b7c7d6; padding: 8px 10px; text-align: center; }
th { background: #dce9f5; color: #123a5c; }
.note { background: #f4f8fb; border-left: 4px solid #4a86b8; padding: 10px 14px; margin: 12px 0; }
.question { margin: 0 0 22px 0; padding-bottom: 12px; border-bottom: 1px dashed #c3d2df; }
.q-head { display: flex; justify-content: space-between; align-items: center; }
.badge { background: #dce9f5; color: #15527f; border-radius: 10px; padding: 2px 10px; font-size: 13px; }
.q-no { color: #51667a; font-size: 14px; }
.q-prompt { margin: 8px 0 12px 0; }
.answer-lines { height: 56px; border-bottom: 1px solid #d7e1ea; }
.answer-list { list-style: none; padding: 0; }
.answer-list li { margin: 0 0 12px 0; padding-bottom: 8px; border-bottom: 1px dashed #d7e1ea; }
.a-no { color: #51667a; }
.answer-note { color: #51667a; font-size: 14px; }
figure { margin: 16px 0; }
figcaption { color: #51667a; font-size: 14px; text-align: center; }
svg { display: block; max-width: 100%; height: auto; margin: 0 auto; }
@media print {
  body { background: #ffffff; padding: 0; }
  .page { box-shadow: none; margin: 0; page-break-after: always; }
}
"""


def _document(title: str, body: str, extra_style: str = "") -> str:
    """包装成完整的 HTML 文档。"""
    safe_title = html.escape(title, quote=True)
    return (
        "<!DOCTYPE html>\n"
        '<html lang="zh-CN">\n'
        "<head>\n"
        '<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        "<title>%s</title>\n"
        "<style>%s%s</style>\n"
        "</head>\n"
        "<body>\n%s\n</body>\n"
        "</html>\n"
    ) % (safe_title, _BASE_STYLE, extra_style, body)


def _event_text(event: TideEvent) -> str:
    suffix = "（次日）" if event.next_day else ""
    return html.escape("%s %s%s" % (event.time, event.kind, suffix))


def render_table(moon_age: float) -> str:
    """生成当日四次潮汐时刻表与月相、潮汐类型说明。"""
    age = validate_moon_age(moon_age)
    phase = moon_phase_name(age)
    kind = tide_type(age)
    events = next_tides("06:00", 4)

    rows: List[str] = []
    for index, event in enumerate(events, start=1):
        rows.append(
            "<tr><td>%d</td><td>%s</td><td>%s</td><td>%s</td></tr>"
            % (
                index,
                html.escape(event.time),
                html.escape(event.kind),
                "是" if event.next_day else "否",
            )
        )

    if kind == "大潮":
        explanation = (
            "新月或满月前后，太阳、地球、月球接近一条直线，"
            "太阳与月球的引潮力相互叠加，潮差达到较大值，称为大潮。"
        )
    elif kind == "小潮":
        explanation = (
            "上弦月或下弦月前后，太阳、地球、月球成直角，"
            "太阳与月球的引潮力部分抵消，潮差较小，称为小潮。"
        )
    else:
        explanation = (
            "月相介于新月、满月与上下弦月之间，日、地、月的位置关系居中，"
            "潮差介于大潮与小潮之间，称为平日。"
        )

    body = (
        '<main class="page">\n'
        "<h1>潮汐时刻表</h1>\n"
        '<p class="meta">月龄 %.2f 天 · %s · %s</p>\n'
        "<table>\n"
        "<thead><tr><th>序号</th><th>时刻</th><th>潮汐类型</th><th>次日</th></tr></thead>\n"
        "<tbody>\n%s\n</tbody>\n"
        "</table>\n"
        '<div class="note"><strong>半日潮：</strong>相邻两次潮汐间隔约 '
        "6 小时 12.5 分（372.5 分钟），一天通常出现两次高潮和两次低潮。</div>\n"
        '<div class="note"><strong>%s说明：</strong>%s</div>\n'
        "<p>本表为教学简化模型，固定从 06:00 起算，不考虑实际海岸地形、"
        "风向、气压与天文大潮的修正，不能作为航海潮汐表使用。</p>\n"
        "</main>"
    ) % (
        age,
        html.escape(phase),
        html.escape(kind),
        "\n".join(rows),
        html.escape(kind),
        html.escape(explanation),
    )
    return _document("潮汐时刻表", body)


def _validate_questions(questions: Sequence[Question]) -> List[Question]:
    try:
        length = len(questions)
    except TypeError:
        raise ValueError("题目列表必须是非空序列")
    if length == 0:
        raise ValueError("题目列表不能为空")
    result: List[Question] = []
    for item in questions:
        if not isinstance(item, Question):
            raise ValueError("题目列表只能包含 Question 对象")
        result.append(item)
    return result


def render_sheet(questions: Sequence[Question], answers: bool) -> str:
    """生成 A4 练习纸，answers 为 True 时附参考答案页。"""
    items = _validate_questions(questions)
    blocks: List[str] = []
    for index, question in enumerate(items, start=1):
        blocks.append(
            '<li class="question">\n'
            '<div class="q-head"><span class="q-no">第 %d 题</span>'
            '<span class="badge">%s</span></div>\n'
            '<p class="q-prompt">%s</p>\n'
            '<div class="answer-lines"></div>\n'
            "</li>"
            % (
                index,
                html.escape(question.kind),
                html.escape(question.prompt),
            )
        )

    body = (
        '<main class="page">\n'
        "<h1>潮汐练习纸</h1>\n"
        '<p class="meta">共 %d 题 · 姓名：____________ · 班级：____________ · 日期：____________</p>\n'
        '<ol class="question-list">\n%s\n</ol>\n'
        "</main>"
    ) % (len(items), "\n".join(blocks))

    if answers:
        answer_items: List[str] = []
        for index, question in enumerate(items, start=1):
            note = ""
            if question.note:
                note = ' <span class="answer-note">%s</span>' % html.escape(question.note)
            answer_items.append(
                '<li><span class="a-no">第 %d 题：</span><strong>%s</strong>%s</li>'
                % (index, html.escape(question.answer), note)
            )
        body += (
            '\n<main class="page answers">\n'
            "<h1>参考答案</h1>\n"
            '<p class="meta">共 %d 题</p>\n'
            '<ol class="answer-list">\n%s\n</ol>\n'
            "</main>"
        ) % (len(items), "\n".join(answer_items))

    return _document("潮汐练习纸", body)


def _scene_spring() -> str:
    return (
        '<svg viewBox="0 0 640 240" role="img" aria-label="大潮时日月地接近一条直线">'
        '<rect x="0" y="0" width="640" height="240" fill="#f7fbff"/>'
        '<text x="320" y="30" text-anchor="middle" font-size="18" fill="#123a5c">'
        "大潮：日、地、月接近一条直线</text>"
        '<circle cx="80" cy="130" r="36" fill="#f6c343"/>'
        '<text x="80" y="196" text-anchor="middle" font-size="14" fill="#6b5a17">太阳</text>'
        '<line x1="118" y1="130" x2="300" y2="130" stroke="#8aa6bd" stroke-width="2" stroke-dasharray="6 5"/>'
        '<circle cx="330" cy="130" r="27" fill="#4a90d9"/>'
        '<text x="330" y="196" text-anchor="middle" font-size="14" fill="#1f5785">地球</text>'
        '<line x1="360" y1="130" x2="520" y2="130" stroke="#8aa6bd" stroke-width="2" stroke-dasharray="6 5"/>'
        '<circle cx="548" cy="130" r="15" fill="#9aa5b1"/>'
        '<text x="548" y="196" text-anchor="middle" font-size="14" fill="#51667a">月球</text>'
        '<text x="320" y="222" text-anchor="middle" font-size="13" fill="#51667a">'
        "日月引潮力叠加，潮差较大</text>"
        "</svg>"
    )


def _scene_neap() -> str:
    return (
        '<svg viewBox="0 0 640 240" role="img" aria-label="小潮时日月地成直角">'
        '<rect x="0" y="0" width="640" height="240" fill="#f7fbff"/>'
        '<text x="320" y="30" text-anchor="middle" font-size="18" fill="#123a5c">'
        "小潮：日、地、月成直角</text>"
        '<circle cx="80" cy="130" r="36" fill="#f6c343"/>'
        '<text x="80" y="196" text-anchor="middle" font-size="14" fill="#6b5a17">太阳</text>'
        '<line x1="118" y1="130" x2="300" y2="130" stroke="#8aa6bd" stroke-width="2" stroke-dasharray="6 5"/>'
        '<circle cx="330" cy="130" r="27" fill="#4a90d9"/>'
        '<text x="330" y="196" text-anchor="middle" font-size="14" fill="#1f5785">地球</text>'
        '<line x1="330" y1="100" x2="330" y2="58" stroke="#8aa6bd" stroke-width="2" stroke-dasharray="6 5"/>'
        '<circle cx="330" cy="46" r="15" fill="#9aa5b1"/>'
        '<text x="378" y="51" text-anchor="middle" font-size="14" fill="#51667a">月球</text>'
        '<text x="320" y="222" text-anchor="middle" font-size="13" fill="#51667a">'
        "日月引潮力部分抵消，潮差较小</text>"
        "</svg>"
    )


def _timeline() -> str:
    events = next_tides("06:00", 4)
    parts: List[str] = [
        '<svg viewBox="0 0 720 170" role="img" aria-label="半日潮时间轴">',
        '<rect x="0" y="0" width="720" height="170" fill="#f7fbff"/>',
        '<text x="360" y="28" text-anchor="middle" font-size="18" fill="#123a5c">'
        "半日潮时间轴（从 06:00 起算）</text>",
        '<line x1="60" y1="88" x2="660" y2="88" stroke="#4a86b8" stroke-width="3"/>',
    ]
    step = 600.0 / 3.0
    for index, event in enumerate(events):
        x = 60.0 + step * index
        color = "#d1495b" if event.kind == "高潮" else "#2a9d8f"
        parts.append(
            '<circle cx="%.1f" cy="88" r="7" fill="%s"/>' % (x, color)
        )
        parts.append(
            '<text x="%.1f" y="66" text-anchor="middle" font-size="14" fill="#22313f">%s</text>'
            % (x, html.escape(event.time))
        )
        parts.append(
            '<text x="%.1f" y="116" text-anchor="middle" font-size="13" fill="%s">%s</text>'
            % (x, color, html.escape(event.kind))
        )
        if event.next_day:
            parts.append(
                '<text x="%.1f" y="138" text-anchor="middle" font-size="12" fill="#51667a">次日</text>'
                % x
            )
    parts.append("</svg>")
    return "".join(parts)


def render_demo() -> str:
    """生成日地月位置、大潮小潮示意图与半日潮时间轴。"""
    body = (
        '<main class="page">\n'
        "<h1>潮汐演示：月球引潮力与大潮小潮</h1>\n"
        '<p class="meta">教学简化模型 · 半日潮间隔 %.1f 分钟</p>\n'
        "<h2>一、月球引潮力</h2>\n"
        "<p>月球对地球不同位置的引力大小和方向略有差异，这种差异形成引潮力，"
        "使海水在朝向月球和背向月球的两侧隆起。地球自转经过这两个隆起时，"
        "就出现高潮；经过两个低洼处时，就出现低潮。太阳的引潮力约为月球的 46%%，"
        "同样参与塑造潮汐。</p>\n"
        "<h2>二、大潮与小潮</h2>\n"
        '<figure><figcaption>大潮示意图</figcaption>%s</figure>\n'
        '<figure><figcaption>小潮示意图</figcaption>%s</figure>\n'
        '<div class="note">朔望（新月、满月）时日月地接近一线，引潮力叠加，形成大潮；'
        "上下弦时日月地成直角，引潮力部分抵消，形成小潮。</div>\n"
        "<h2>三、半日潮时间轴</h2>\n"
        "%s\n"
        '<div class="note">固定间隔 372.5 分钟依次出现高潮、低潮、高潮、低潮；'
        "跨过午夜后时刻回绕到 00:00..23:59，并标记为次日。</div>\n"
        "<p>本页仅用于课堂演示，不是航海潮汐表。</p>\n"
        "</main>"
    ) % (SEMIDIURNAL_MINUTES, _scene_spring(), _scene_neap(), _timeline())
    return _document("潮汐演示", body)
