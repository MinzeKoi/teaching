# Good Learning

一个用于 AI agent 的学习与备考 skill：根据考纲、教材、真题和可用时间建立知识清单、备考计划与每日课程，再依据真实作答整理错题并调整后续安排

## 能做什么

- 分别制作知识清单和备考计划，保留知识点编号、验收标准及来源
- 按零基础或复习模式生成自成体系的每日课程，包括逐步展示的例题、举一反三、原地折叠提示与逐步解析，以及可按学科定制的交互组件
- 根据用户的实际作答制作可互动错题本，支持按日期点击记录复做结果与就地完成再做一题；演示错误会标为模拟，不计入真实掌握状态
- 为当日复盘绘制 SVG 思维导图，可选生成 PNG 预览
- 将知识清单、备考计划、每日课程和错题本渲染为单文件可互动 HTML（支持 KaTeX 公式渲染与本地进度保存）；科目目录存放主 HTML，每日课程按日期独立成夹，JSON 源文件与学习记录放在对应的 `源文件` 子目录

## 输出目录

```text
科目或比赛/
├── 知识清单.html
├── 备考计划.html
├── 错题本.html
├── 源文件/
└── 每日学习/
    └── D001-YYYY-MM-DD/
        ├── 今日课程.html
        └── 源文件/  课程 JSON、导图配置与当日学习记录
```

后续课程按真实学习进度逐日建立，用户提交作答或错题后更新对应日期的记录，并调整尚未完成的学习任务

## 安装

以codex为示例：把仓库克隆或复制为 Codex skills 目录下的 `good-learning` 文件夹，重启 Codex 或重新加载 skills 后即可使用

```text
~/.codex/skills/good-learning/SKILL.md
```

示例请求：

```text
我准备参加一项数学竞赛，每天能学三小时，请帮我制定知识清单和备考计划
我是零基础，开始今天的学习
这里是我的作答，请核对并制作错题本
根据今天的知识和错题绘制总结思维导图
```

## 运行环境

- Python 3.10 或更新版本（HTML 渲染只需 Python 标准库）
- 总结图 PNG：Pillow，使用 `pip install -r requirements.txt` 安装
- 总结图 SVG：只需 Python 标准库
- 生成 PNG 时需提供中文字体；脚本可自动查找常见字体，也可用 `--font` 和 `--bold-font` 指定

## 脚本

```text
scripts/render_study_html.py     结构化 JSON → 单文件可互动 HTML
scripts/render_summary_map.py    JSON → SVG，可选 PNG
```

示例渲染命令：

```text
python scripts/render_study_html.py examples/day-lesson.json 今日课程.html
python scripts/render_summary_map.py examples/summary-map.json summary.svg --png summary.png
```

总结图输入为 JSON，包含 `eyebrow`、`title`、`subtitle`、`status`、`description`、`core_label`、`core_title`、`core_subtitle`、`core_foot`、`workload`、`error_count`、`legend`、`note_legend`、`footer`，以及 4—6 个 `branches`；每个分支填写 `side`、`category`、`title`、`rule`、`detail`，如有错题再填写 `error.number`、`error.label`、`error.mistake`、`error.fix`；无错题时填写 `check` 与 `check_fix`

```text
python scripts/render_summary_map.py examples/summary-map.json summary.svg --png summary.png
```

具体工作流程见 [SKILL.md](SKILL.md)，设计与资料检索规则见 [references](references)

## 内容边界

仓库只包含 skill 指令和生成脚本，不包含教材、历年试卷、用户作答或生成的个人学习文件；使用资料时请核对来源与授权

## 许可证

[MIT](LICENSE)
