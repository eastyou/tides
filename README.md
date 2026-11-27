# tides

[![CI](https://github.com/eastyou/tides/actions/workflows/ci.yml/badge.svg)](https://github.com/eastyou/tides/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.9%2B-brightgreen.svg)](pyproject.toml)

## 简介

`tides` 是一个用于初中地理与地球科学课堂的潮汐教学简化模型。它根据月龄判断月相和潮汐类型，按固定的半日潮间隔推算潮汐时刻，计算并分级潮差，还能生成潮汐时刻表、A4 练习纸和演示页。

本工具不是航海潮汐表，不能用于真实航行、渔业、港口作业或任何安全相关的决策。模型把潮汐简化为理想半日潮，固定相邻两次潮汐间隔 6 小时 12.5 分（372.5 分钟），不考虑海岸地形、水深、风向、气压、洋流和天文参数修正。

模型中涉及的物理背景：

- 月球引潮力：月球对地球不同位置的引力存在差异，使海水在朝向月球与背向月球的两侧隆起。地球自转经过隆起处形成高潮，经过低洼处形成低潮。太阳的引潮力约为月球的 46%，也参与塑造潮汐。
- 大潮与朔望：新月（朔）和满月（望）时，太阳、地球、月球接近一条直线，日月引潮力叠加，潮差较大，形成大潮。
- 小潮与上下弦：上弦月和下弦月时，太阳、地球、月球成直角，日月引潮力部分抵消，潮差较小，形成小潮。

月龄与月相的对应关系：

| 月龄（天） | 月相 | 潮汐类型 |
| --- | --- | --- |
| 0 | 新月 | 大潮 |
| 7.38 | 上弦月 | 小潮 |
| 14.77 | 满月 | 大潮 |
| 22.15 | 下弦月 | 小潮 |
| 29.53 | 新月 | 大潮 |

介于上述位置之间的月相依次为峨眉月、盈凸月、亏凸月和残月，对应潮汐类型为平日。

## 特性

- 根据月龄 0..29.53 天判断八种月相，并给出大潮、小潮或平日。
- 潮时推算使用累计分钟数计算，最后才四舍五入并对 1440 取模，避免逐次取整造成的累计漂移。
- 自动处理跨日回绕，并在输出中标注「次日」。
- 计算潮差并分成小潮差、中潮差、大潮差三级。
- 生成包含月相、潮汐类型和四次潮汐的 HTML 时刻表。
- 生成 A4 可打印练习纸，支持四类题型和可选参考答案页。
- 生成日地月位置、大潮小潮示意图和半日潮时间轴的 SVG 演示页。
- 全部使用 Python 标准库，零第三方依赖，兼容 Python 3.9 及以上版本。

## 安装

需要 Python 3.9 或更高版本。项目没有第三方依赖。

直接运行：

```bash
python3 -m tides --help
```

也可以安装为命令行工具：

```bash
python3 -m pip install -e .
tides --help
```

## 使用

### 查看帮助

```text
$ python3 -m tides --help
usage: tides [-h] {phase,times,range,table,sheet,demo} ...

潮汐教学简化模型（不是航海潮汐表）

positional arguments:
  {phase,times,range,table,sheet,demo}
    phase               根据月龄判断月相与潮汐类型
    times               推算连续潮汐时刻
    range               计算潮差并分级
    table               生成当日潮汐时刻表
    sheet               生成 A4 练习纸
    demo                生成潮汐演示页

options:
  -h, --help            show this help message and exit
```

### 判断月相与潮汐类型

```text
$ python3 -m tides phase --moon-age 0
新月，大潮
```

```text
$ python3 -m tides phase --moon-age 7.38
上弦月，小潮
```

```text
$ python3 -m tides phase --moon-age 14.77
满月，大潮
```

```text
$ python3 -m tides phase --moon-age 22.15
下弦月，小潮
```

### 推算潮汐时刻

```text
$ python3 -m tides times --start 06:00 --count 4
06:00 高潮
12:12 低潮
18:25 高潮
00:38 低潮（次日）
```

```text
$ python3 -m tides times --start 23:50 --count 3
23:50 高潮
06:02 低潮（次日）
12:15 高潮（次日）
```

### 计算潮差并分级

```text
$ python3 -m tides range --high 3.60 --low 1.20
潮差 2.40 m，中潮差
```

```text
$ python3 -m tides range --high 1.40 --low 0.70
潮差 0.70 m，小潮差
```

### 生成潮汐时刻表

```text
$ python3 -m tides table --moon-age 0 -o table.html
已写入 table.html
```

省略 `-o` 时，HTML 直接输出到标准输出。

### 生成练习纸

```text
$ python3 -m tides sheet --count 8 --seed 1 -o sheet.html
已写入 sheet.html
```

加 `--answers` 时在练习纸后附加参考答案页：

```text
$ python3 -m tides sheet --count 8 --seed 1 -o sheet.html --answers
已写入 sheet.html
```

同一个 `--seed` 生成的题目完全一致，便于教师复现和打印。

### 生成演示页

```text
$ python3 -m tides demo -o demo.html
已写入 demo.html
```

演示页包含日地月位置示意图、大潮与小潮对比图、半日潮时间轴。

### 参数

| 子命令 | 参数 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `phase` | `--moon-age DAYS` | 是 | 月龄，范围 0..29.53 天 |
| `times` | `--start HH:MM` | 否 | 起始时刻，默认 `06:00`，必须严格为 00:00..23:59 |
| `times` | `--count N` | 否 | 潮汐次数，1..8，默认 4 |
| `range` | `--high M` | 是 | 高潮位，单位米，必须大于低潮位 |
| `range` | `--low M` | 是 | 低潮位，单位米 |
| `table` | `--moon-age DAYS` | 否 | 月龄，默认 0 |
| `table` | `-o PATH` | 否 | 输出 HTML 文件，省略则打印到标准输出 |
| `sheet` | `--count N` | 否 | 题目数量，1..50，默认 8 |
| `sheet` | `--seed SEED` | 否 | 随机种子，0..2147483647，默认 1 |
| `sheet` | `-o PATH` | 否 | 输出 HTML 文件，省略则打印到标准输出 |
| `sheet` | `--answers` | 否 | 附加参考答案页 |
| `demo` | `-o PATH` | 否 | 输出 HTML 文件，省略则打印到标准输出 |

### 退出码

| 退出码 | 含义 |
| --- | --- |
| 0 | 执行成功 |
| 2 | 输入非法（月龄、时刻、次数、潮位、种子等不合法）或文件写入失败；错误信息写到标准错误 |

## 作为库使用

```python
from tides import (
    classify_range,
    moon_phase_name,
    next_tides,
    tidal_range,
    tide_type,
)

print(moon_phase_name(0.0), tide_type(0.0))
for event in next_tides("06:00", 4):
    print(event.time, event.kind, event.next_day)

value = tidal_range(3.60, 1.20)
print("%.2f" % value, classify_range(value))
```

输出：

```text
新月 大潮
06:00 高潮 False
12:12 低潮 False
18:25 高潮 False
00:38 低潮 True
2.40 中潮差
```

也可以直接生成页面：

```python
from tides import make_questions, render_demo, render_sheet, render_table

with open("table.html", "w", encoding="utf-8") as handle:
    handle.write(render_table(0.0))

with open("sheet.html", "w", encoding="utf-8") as handle:
    handle.write(render_sheet(make_questions(8, 1), True))

with open("demo.html", "w", encoding="utf-8") as handle:
    handle.write(render_demo())
```

## 开发与测试

测试只使用 unittest，共 130 个测试方法，覆盖正常值、边界值、非法输入、HTML/SVG 解析、种子复现和全部子命令。

```bash
python3 -m unittest discover -s tests -v
```

本机验证结果：

- Python 3.9.6：`Ran 130 tests ... OK`
- Python 3.15.2：`Ran 130 tests ... OK`

命令行冒烟检查：

```bash
python3 -m tides --help
python3 -m tides phase --moon-age 0
python3 -m tides times --start 06:00 --count 4
python3 -m tides range --high 3.60 --low 1.20
python3 -m tides table --moon-age 0 -o table.html
python3 -m tides sheet --count 8 --seed 1 -o sheet.html --answers
python3 -m tides demo -o demo.html
```

## License

[MIT](LICENSE) © 2026 eastyou
