# HTML 导出

本 skill 产出的每一份学习材料均以结构化 JSON 为源文件，通过 [`scripts/render_study_html.py`](../scripts/render_study_html.py) 生成自包含的单文件可互动 HTML。主文件（`知识清单.html`、`备考计划.html`、`错题本.html`）放在科目或比赛文件夹顶层，每日课程 `今日课程.html` 放在各自的 `每日学习/D001-YYYY-MM-DD/` 文件夹顶层；对应的 `.json` 源文件保存在同级 `源文件/` 子目录中，便于增量更新后直接重渲染。

## 渲染命令与 Schema 查看

```text
python scripts/render_study_html.py 科目/源文件/知识清单.json 科目/知识清单.html --kind knowledge
python scripts/render_study_html.py 科目/源文件/备考计划.json 科目/备考计划.html --kind plan
python scripts/render_study_html.py 科目/每日学习/D001-YYYY-MM-DD/源文件/今日课程.json 科目/每日学习/D001-YYYY-MM-DD/今日课程.html --kind day
python scripts/render_study_html.py 科目/源文件/错题本.json 科目/错题本.html --kind errors
```

若 JSON 顶层已包含 `"kind"` 字段，可省略 `--kind`。需要查看任意类型的完整示例 JSON 时，直接运行：

```text
python scripts/render_study_html.py --schema day
```

## 四类文档结构

1. **`knowledge`（知识清单）**：包含 `title`、`subject`、`status`、`evidence_note`、可选 `map`（`modules` 含 `id`/`name`/`summary`/`requires`/`items`）及 `items`（每项含 `id`、`module`、`title`、`priority`、`status`、`prerequisites`、`concept`、`conditions`、`tasks`、`verification`、`source`）。页面支持按模块、优先级与状态筛选、点击前置编号跳转以及本地保存掌握状态。
2. **`plan`（备考计划）**：包含 `title`、`subject`、`exam_date`、`date_range`、`daily_budget`、`baseline`、`missing_materials`、`phases`（`id`/`name`/`dates`/`goal`/`gate`）、`days`（`id`/`date`/`phase`/`title`/`knowledge_ids`/`duration`/`quota`/`deliverable`/`tasks`）、`review_metrics` 与 `adjustment_rules`。页面支持阶段筛选、勾选每日子任务并实时统计总进度。
3. **`day`（每日课程）**：包含 `title`、`date`、`mode`、`duration`、`goals`、`prerequisites`、`completion_criteria`、可选 `map`、`units`、`mixed_exercises` 与 `review_points`。每个单元包括 `explanation`、`pitfalls`、可选 `widgets`、`examples`（含分步 `action`/`reason`、`check`、`boundaries`）及 `exercises`（含 `type`、`source`、`prompt`、`comparison`、`hints`、`solution`）。所有练习都在题卡内部提供作答方式切换（「Typst 输入」支持 `$$...$$` / `$...$` 实时渲染预览，或点击「答案在图片上」在 HTML 上留出带题号的占位空位，便于完成后整页截图并另附手写/图片答案）、默认折叠的渐进提示与逐步解析，以及自评与一键复制作答反馈功能；参考示例见 [`examples/day-lesson.json`](../examples/day-lesson.json)。
4. **`errors`（错题本）**：直接从第一条错题进入内容。`items` 中每条记录包含 `id`、`title`、`simulated`（模拟演示时设为 `true`）、`source`、`topic`、`error_type`、`prompt`、`user_attempt`、`wrong_step`、`cause`、`first_step`、`correction`、`mastery`、`redo_dates` 及内联 `redo`（`prompt`/`hints`/`solution`）。页面支持按错因与掌握状态筛选、按日期点击记录复做结果，以及就地展开复做题提示与解析。

## 文本、数学公式与自定义交互组件

- **富文本与公式**：所有正文文本字段均支持传入字符串或字符串列表，支持段落、列表、表格、`**粗体**`、`*斜体*`、`` `行内代码` ``、`[链接](url)`，以及 `$...$` 和 `$$...$$` LaTeX 公式（页面通过 KaTeX 自动渲染）。
- **学习者作答输入与图片占位约定**：页面内的练习/复做题卡支持在「Typst 输入」与「答案在图片上」之间切换。Typst 模式通过 `tex2typst` + KaTeX 实时识别 `$$...$$` 与 `$...$` 并渲染预览；选择「答案在图片上」后在 HTML 中显示带题号的占位空位，便于整页截图与另附图片按题号对应批改；点击复制作答反馈时保留原始多行结构并自动标注「答案在图片上」。
- **自定义交互组件（`widgets`）**：在 `knowledge`、`plan` 顶层或 `day` 课程的 `units` / 顶层中，可传入 `widgets` 列表（元素为 `{"title", "caption", "html"}` 或 HTML 字符串），用于嵌入函数滑块图、物理受力演示、语法交互卡片等学科专属控件。编写自定义组件时将 DOM ID、样式和 `<script>` 用 IIFE 封装在独立容器内，保持自包含并适配浅色页面风格。

## 交付前检查

- 确认 JSON 源文件保存在对应 `源文件/` 子目录，并执行 `render_study_html.py` 成功生成目标 `.html`。
- 核对题目、公式定界符（`$...$` / `$$...$$`）、来源标签和自定义 `widgets` 语法完整，无未闭合标签或残留占位符。
