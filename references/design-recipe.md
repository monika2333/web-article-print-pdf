# 设计配方：把长文做成一本薄刊

这不是一张“网页截图打印件”，而是一本可以放在桌上读、顺手写批注的小册子。下面记录 2026-12 为 Elad Gil《AI 10X in 2027》（3,337 词、24 节、12 张图）做 A4 阅读版时最终采用的设计系统；后面的文章可以沿用气质、按内容调节。

## 1. 成品长什么样

- **开本**：A4 纵向，210 × 297 mm。正文左右对称留白，适合单面或双面长边翻页。
- **页数**：无导读时 17 页 —— 封面 1、目录 1、正文 12、来源 2、笔记 1；补 5 页导读后为 22 页（封面 1、目录 1、导读 3–7、正文 8–19、来源 20–21、笔记 22）。奇数页完全可以；不要为了凑双面把内容撑开或加一张空页。
- **颜色**：白纸底，深海军蓝文字、珊瑚橙强调、暖灰说明文字、亚麻色细线。橙色只做小面积点缀（编号、图号、链接、短线），大面积保持白纸，打印省墨。
- **字体**：Newsreader（标题与引语）、Source Serif 4（正文）、Inter（标签/图注/页眉小字）、IBM Plex Mono（来源 URL）。高对比衬线大标题 + 稳重正文 + 干净无衬线元信息，是“杂志感”的来源。
- **版式记号**：三处反复出现的识别点 ——
  1. 章节上方一条细线，左边 7 mm 宽的小号橙色 **01–24**，右边是 Newsreader 标题；
  2. 图注左边小号橙色 **FIG. 01–12**，正文 7 pt 暖灰描述；
  3. 左上小号、宽字距的橙色栏目标签（如 `THE ESSAY`、`SOURCES & FURTHER READING`、`READING NOTES`）。

> 不要全篇居中、不要每段加色块、不要使用网页按钮/阴影/卡片圆角。高级感来自留白、字号层级、字距和细线，而不是装饰。

## 2. 页面几何

`@page` 的最终值：

```css
@page { size: A4; margin: 19mm 22mm 17mm 22mm; }
@page :first { margin: 0; }      /* 仅封面；下一页恢复正常页边距 */
```

- 正文块宽 **166 mm**，高 261 mm。10.55 pt 的 Source Serif 4 配 1.46 行高，一行约 80 多个字符，刚好适合连续阅读。
- 页脚由 Chrome 的 `footerTemplate` 画在底部 17 mm 留白里：左侧 `AI 10X IN 2027`，中间 `ELAD GIL · PRINT READING EDITION`，右侧 `2 / 22`（无导读版为 `2 / 17`）。小号 Arial/系统字即可，模板里不加载 webfont。  
- 封面不显示页码，页码从目录页开始（目录是 `2 / 22`）。导读、正文、来源、笔记的页脚连续。
- `@page :first { margin:0 }` 让 `.cover` 可以 210 × 297 mm 铺满整页；在 Chrome print CSS 中可用，但记得封面单独无页脚渲染后再合并（见 workflow 文档）。

## 3. 颜色与字体

```css
:root {
  --ink: #16263a;         /* 标题、正文深海军蓝 */
  --body: #1b2633;
  --accent: #c14f33;      /* 珊瑚橙：编号、图号、短线、链接下划线 */
  --accent-deep: #9d3d29; /* 正文链接文字 */
  --meta: #716858;        /* 图注、元信息暖灰 */
  --rule: #d7cdbb;        /* 章节线、页脚线 */
  --rule-light: #eae3d7;  /* 表格细线 */
  --paper-tint: #fbf8f1;  /* 仅小面积提示框 */
}
```

- 链接在正文中保留颜色 + 细下划线，打印黑白仍能看出是链接；下划线不要抢正文。
- 线条 0.4–0.65 pt，太粗会变成“表格文档”。
- **不要给整页铺底色**。只有目录页右下“READING & PRINTING”提示框用了很浅的暖色 `#fbf8f1`。

### 字体角色

| 角色 | 字体 | 典型设置 |
|---|---|---|
| 封面大标题 | Newsreader 600 / 500 italic | 88 pt / 0.86 行高 / -0.038em |
| 文章开篇 h1 | Newsreader 600 + italic | 46 pt / 0.98 |
| 节标题 h2 | Newsreader 600 | 16.2 pt / 1.15，`text-wrap: balance` |
| 引语、副标题 | Newsreader italic 400 | 13–17 pt |
| 正文 | Source Serif 4 400 | 10.55 pt / 1.46；`hyphens:auto`；两端对齐 |
| 小标签/图注 | Inter 500–650 | 6.1–7.1 pt，大写、字距 0.12–0.18em |
| 来源 URL | IBM Plex Mono 400 | 6.55 pt / 1.4 |

- 从 Google Fonts 取 **latin + latin-ext** 子集（`ő`、`–` 等会用到）；下载到 `assets/fonts/`，在 `assets/fonts.css` 中写 `@font-face`（见 pitfalls：路径相对 imported CSS）。  
- 字体不一定每种都要：没有 IBM Plex Mono 可用 Consolas；但正文/标题最好保持“衬线标题 + 衬线正文 + 无衬线小标签”的对比。
- 用 `display=block`，在打印前 `await document.fonts.load(...)` 并检查 `document.fonts.check(...)`。**先确认正文字体真的生效再开始调版面**；否则会白调一轮（这次踩过）。
- Chrome 常把 variable WOFF2 字体嵌成 **Type3 字形程序**（矢量，打印没问题；文件更大，某些提取空格有微小差异）。需要更紧凑/完全可检索的 TrueType 时改用静态 TTF/OTF；否则可以接受，不必被 PDF 字体列表里没出现字体名吓到。

## 4. 封面

`<section class="cover">` 是独立的第一页，内容分成四层：

1. **顶部**：左边橙色短线 + `ELAD BLOG`（Inter 7.3 pt，粗体，大字距）；右边 `PRINT READING EDITION`（暖灰、较轻）。
2. **标题**：两行大字。示例 `AI 10X` / `in 2027` —— 数字/关键词用橙色，`in 2027` 用斜体。字号 88 pt，行高 0.86，负字距。标题下是 16.5 pt 斜体副标题，宽约 139 mm。
3. **下半部两栏**（`grid-template-columns: 1fr 88mm; column-gap: 9mm;`）：
   - 左：`WORDS BY` → 作者（Newsreader 17 pt）→ 2×2 事实格（Published / Reading time / Extent）→ 橙色竖线引语 + `FROM THE ESSAY`。
   - 右：**第一篇 88 mm 方图**，下面 `FIG. 01` 图注。原文章的第一张图顺理成章成为封面图（这次是 “Math problems solved since 2000”）。没有合适首图时，也可以不用图，但保留两栏的呼吸感。
4. **底部**：细线；左边文章 URL（可点击），右边 `A4 · Print at 100% · Saved @@SAVED@@`。

- 标题/引语都保留纸面阅读的呼吸；不要在封面放摘要、目录、徽章。
- 引语从文章原文摘取，标 `FROM THE ESSAY`。
- 封面 `height: 297mm; overflow:hidden; break-after:page`；不要增加阴影或描边。

## 5. 目录（Contents）

目录页在正文前，自成 1 页：

- 顶部：橙色小字 `AI 10X IN 2027 · ELAD GIL`；大标题 `Contents`（Newsreader 38 pt）；右侧两行摘要：`24 sections · 12 figures` / `3,337 words · ≈ 18 min read`。
- 一条 1.15 pt 深蓝线。
- `00  Introduction` 单独一行（斜体标题、右端页码）。
- **两栏**各 12 节：`grid-template-columns: 1fr 1fr; column-gap: 11mm;`。每行是 `编号 / 标题 / 页码`；标题用 Newsreader 9.55 pt，编号 6.55 pt 橙色，行间用 0.4 pt 浅线。多行标题自然换行，不强行缩字号。编号仅用于导航；正文标题不重复编号。
- 底下 `A Sources & further reading` 与 `B Reading notes` 两项，各带真实页码。
- 页面下方“**A NOTE ON THIS EDITION**”与“**READING & PRINTING**”双栏：
  - 说明完整收录了什么、省略了什么（订阅提示、站内导航、原文页的相关文章列表）；说明编号/图注/前后记是编辑新增；说明开头图放在封面。
  - 写清链接可点击、来源从第几页开始、备注在第几页；打印 100%、A4、长边翻页，以及黑白仍可读。
  - 可加上 `Text and figures © @@AUTHOR@@. Prepared from the public web edition saved on @@SAVED@@, for personal study and reading.`

- 目录条目用 `<a href="#sec-01">` 包住标题，**页码放在目录渲染后再回填**，不能先随便估。真实页码一旦变化要重新回填并复检。
- 目录是 PDF 里一个很好的导航入口；同时给每一节加书签（见 workflow）。

## 6. 正文开篇与章节

### 开篇（只出现一次）

```
THE ESSAY  （橙色短线 + 小字）
AI 10X in 2027  （46 pt，10X 橙色，in 2027 italic）
副标题（15.2 pt italic Newsreader）
ELAD GIL · 17 DECEMBER 2026 · 3,337 WORDS · ≈ 18 MINUTES  （Inter 6.8 pt 大写）
细线
```

- 正文第一段的首字母放大：**用真实 span**（`<span class="dropcap">E</span>`）而不是 `::first-letter`。CSS 让 span 浮动，首字母约为 4.45em、珊瑚橙、Newsreader；这样视觉是 drop cap，HTML 文本仍是连续的。PDF 提取仍可能因浮动把首字母排在开篇标题前，这是 Chrome 的阅读顺序怪癖；正文完整性校验可容许这一处。
- 开篇的 `(ASIDE: ...)` 段落用 `.aside`：9.6 pt、斜体、浅暖灰、左侧 0.9 pt 竖线，像一条手写旁白。
- 首段之后就开始第 01 节，不必为“标题页”单独浪费一页。

### 每一节

```html
<section class="section" id="sec-01">
  <div class="section-head"><span class="sec-num">01</span><h2>…</h2></div>
  <p>…</p>
  <figure class="figure" style="width:154mm">…</figure>
</section>
```

- `.section { margin-top: 6.4mm; }`；`.section-head` 上方 0.65 pt 线，`break-after: avoid`，防止标题落在页底变孤儿。
- 标题长时（例如 “AI exponent. Communication & diffusion are linear, capability growth is exponential. 2 gaps are created”）自动两行，不强行缩短原文。
- 段落之间 5.2 pt；两端对齐 + `hyphens:auto`；`orphans:2; widows:2`；`text-wrap: pretty`。
- 列表：`<ol class="article-list">` / `<ul class="article-list">`；橙色小标记、1.35 mm 项间距。原作用 `*` 开头的连排段落（“TASTE 1/2…”）可改为真正的 `<ul>`，去掉星号。**不要给长列表加整体 `break-inside:avoid`**，否则会制造大块空白；通过缩图/调间距让最后一项留在同页。
- 作者原文中的 `Graph from here.` 是图 04 的来源句：把它放进对应 `<figure>` 内部（`figure > p.source-line`），避免翻页时与图分开。

## 7. 配图与图注

- 全文图像沿用原文顺序；这次 **图 01 放封面**，图 02–12 留正文。不要让编号乱序；每个图注 `FIG. 0N` 与编号一致。
- 宽度按可读性分配，不统一拉满：
  - 信息密集的宽图 150–160 mm（全宽约 160–164 mm）；
  - 较大的图表 132–148 mm；
  - 小型 meme/引用卡 96–140 mm；
  - 方形深色图按宽度缩放，不加白色底框以外的额外装饰。
  - 最终成品：图 2 154 mm、图 3 132 mm、图 4 150 mm、图 5 112 mm、图 6 140 mm、图 7 98 mm、图 8 144 mm、图 9 156 mm、图 10 152 mm、图 11 146 mm、图 12 128 mm。
- 图注是**编辑说明**，不是原文：一句 10–25 词的事实性描述；可出现数据标签/来源名（如 “Source: OpenRouter, data through 30 November 2026”），不写评论。图注在目录页的“A NOTE ON THIS EDITION”里说明为 editor 添加。
- 图注结构：橙色 `FIG. 0N` + 暖灰说明；图片细边 `0.4pt solid #e0d6c6`；图片不圆角。
- 所有图 `break-inside: avoid`，图注与图同块；`break-after` 也不应与图分离。
- 版面微调：大图放不下时不要硬缩到不可读；可尝试在**同一节内**或相邻节调整图的先后顺序（但保持图号顺序），让页面填满。也可以微调图宽、章节间距和列表间距；一次只动一个变量，重新渲染后看整份文档。
- **一定要逐张看图**：读得出数字、标签没被裁、深色底截图不是坏图，才写图注。

## 8. 来源页与笔记页

### Sources & further reading（2 页）

- 标题：橙色小字 `SOURCES & FURTHER READING`；Newsreader 33 pt `The essay, linked`；斜体副标题 `Every destination in the essay, gathered once and in order of first appearance.`；下方 1.15 pt 线。
- 简短说明：section marker 表示第一次出现的位置；标题沿用原文连接文字、只为印刷轻微规范化；重复目标只列一次；链接在 PDF 内可点。
- 条目（本次 30 条）：
  ```
  01  each year feels like 2 or 3 years in a normal cycle         INTRO
      https://www.amazon.com/...
  ```
  `src-num` 橙色；标题 9.35 pt Source Serif 600；右侧 `INTRO` / `§ 01` 等小标签；URL 用 IBM Plex Mono 6.55 pt、暗橙、可点击、自动换行；每条 0.4 pt 浅线，`break-inside:avoid`。
- 末尾右侧 `↑ Return to contents`（内部链接），左侧 `30 unique destinations · in order of first appearance`。
- 不要按域名分类或加未核实的来源标题；能用原文锚文本就用原文锚文本。若锚文本太短（“hated”“Method”），保持原样 + URL 即可。
- 来源数量＝**独立 URL**：忽略图片链接；同一目标多次出现只记第一次；封面与笔记里的 URL 不计入“文章链接数”。若同一 URL 对应多个锚文本，第一次出现的文字作为标题。

### Reading notes（1 页）

- 标题：`READING NOTES` 小字；Newsreader 33 pt `A page to think on`；斜体副标题 `Questions, counterarguments, and ideas to revisit after the last section.`。
- 日期/校对横线；三个固定区域：
  - `KEY CLAIMS & EVIDENCE`
  - `QUESTIONS & DISAGREEMENTS`
  - `IDEAS & FURTHER READING`
- 每个区域 5 条 8.7 mm 间距的横线（`repeating-linear-gradient`），手写刚好；区域之间 6.4 mm。不要填满花哨的提示语。
- 页底小字 colophon：制作日期、© 作者、原文 URL。
- 必须压在一页内；如果溢出，减行数或收紧节距，不要单独留一页只放两行。

## 9. 编辑边界

- 保留原文的拼写、标点、大小写和段落（包括作者口语化的 `doesnt`、`Dont`、`agentic-sigh-swarms` 等）。不要偷偷改语病或缩写。
- 只删除**站点外壳**：订阅按钮、登录/分享提示、站内导航、文末“OTHER POSTS”/推荐阅读列表。前端说明里写明删了什么。
- 编号、图号、图注、目录、来源页、笔记页、前后记是编辑新增。封面图可用原文章首图；若拆分章节/合并段落，需要在 note 里说明。
- 标题小改动仅限排版（如全角/半角间距），不改词。URL 只展示不加跟踪参数；原文带来的 `?utm_source=` 参数保持原链接即可。
- 对于付费墙/登录内容：只排用户有权访问的全文；不可绕过。对未取得全文的文章，不要假装“完整”。

## 10. 何时偏离这套配方

- 短文章（<1200 词）：不必强做 24 节目录；可一页目录 + 4–6 页正文，来源≤1 页。
- 超过 40 节/20 图：目录可能需两页，标题页重新计算；来源可分 2–3 页；图宽可整体缩 6–10%。
- 技术文/论文：可保留双栏或更多表格；但“封面 + 目录 + 编号章节 + 来源 + 笔记”的结构仍然可用。
- 中文文章：把正文字体换为思源宋体/Noto Serif SC、标题用 Noto Serif SC/思源宋体；西文/数字与排版标点保持同样层级；不要用纯仿宋公文风。
- 原文没有图：封面可用大标题 + 引语 + 细线构图；正文靠文字节奏，不要为了装饰加图库图。

## 11. 补充导读与阅读指南

当用户另给一份导读（本次 `AI-10X-in-2027-reading-guide.md`，1,627 词），**不要插进原文，也不要把其文字混进原文完整性校验**。它是一份独立 front-matter，放在目录之后、正文之前，读起来像一本薄刊的“读者手册”。本次导读 5 页：3–7；正文顺延到 8–19，总页数从 17 增至 22。

### 封面 / 目录上的标记

- 封面右上 `PRINT READING EDITION · WITH GUIDE`；`READING TIME` 写 `≈ 27 min total`（18 min 原文 + 9 min 导读）；`EXTENT` 写 `24 sections · 12 figures · reading guide`。这些是事实变化，不是装饰。
- 目录在 `Contents` 标题下加一条浅暖色的 guide feature（左橙竖线）：
  - 小字 `READER’S COMPANION · SUPPLEMENTAL READING GUIDE`
  - 标题 `A reading guide to AI 10X in 2027`（链接到 `#guide`）
  - 一行细目 `Main idea · Key points by theme · Glossary · Difficult ideas · Critical questions · Quiz`
  - 右侧是该指南起始页码（本次 03）。
  - 主目录 24 节仍保留；guide feature 加入后要把 TOC 行距从 2.05/2.2 mm 压到 1.55/1.65 mm、标题 38→36 pt、说明区收 3–4 mm，否则目录会溢出第二页。
- “A NOTE ON THIS EDITION” 加一句“A supplemental reading guide precedes the essay.”；版权句写“Text and figures © Elad Gil; the reading guide is reproduced as supplied.”；“Reading & printing” 给 4 个页码快捷索引：`Reading guide p. 03 · Essay p. 08 · Sources p. 20 · Notes p. 22`。
- 导读页内必须有三处“不是原文”的信号：kicker `READER’S COMPANION`、说明块下的 `SUPPLEMENTAL READING GUIDE · SUPPLIED FOR THIS EDITION · NOT PART OF THE ORIGINAL ESSAY`、以及正文前的目录说明。**不要把它署名成 Elad Gil 写的**；把 Markdown 的 `Author: Elad Gil` 处理为 `Essay by`。

### 导读开篇（第 3 页）

- 与 essay opener 同一家族，但明显区分：橙色短线 + `READER’S COMPANION`；大标题 `A reading guide`（Newsreader 41 pt）换行斜体 `to AI 10X in 2027`（10X 橙色）。副标题/导读：`Main idea, key points by theme, glossary, difficult ideas, critical questions and a self-check quiz.`（13.7 pt 斜体）。
- 元信息行：`ESSAY BY Elad Gil (Silicon Valley investor) · PUBLISHED 17 December 2026 · ORIGINAL blog.eladgil.com/p/ai-10x-in-2027`（原 URL 可点）。
- 浅暖色 note 块（左橙竖线）：小标 `A NOTE ON THIS GUIDE`，正文就是用户的免责声明 `This guide explains the essay in my own words. It is not a copy of the essay and does not replace it.`，下方小字 provenance。不要再写一段替代它的总结。
- 开篇之后紧接 `01 Start with the main idea`，不另起空白页；不到 5 页的导读不必单独做目录页，主目录中的 feature 已给出细目。

### 导读的正文样式

- `h2` 仍用 `.section` 的细线+橙色编号系统，但字号提高到 19 pt；读起来是独立的“第二部分”，不是原文章节。
- `Theme 1..4. xxx` 是 `h3`：橙色小字 `THEME 01` + Newsreader 14.8 pt 标题；紧跟的 `Sections: …` 行用小号 Inter，并把各引用做成指向正文章节的链接（本次 22 条 theme 引用 + 5 条 short-path）。`Sections` 是给读者导航用的，不要改引用文字。
- `Reading tip:` 变成浅暖色 callout（左橙竖线、小标 `READING TIP`）。四条 reading tip 分别接在 Theme 1–4 的列表后。
- `Two smaller topics`、`Weak RSI and strong RSI`、`Stacking S curves`、`Time displacement` 用 14.4 pt Newsreader `h3`，顶部细线分隔；`Three difficult ideas` 里每个 idea 是一个小节。
- 短路径框：`If you have limited time, read these sections first:` 整块用 `short-path` 浅暖色盒，上面 0.9 pt 橙线，5 个有序项（`01–05` 用 CSS counter，整体链接到 sec-02/04/11/09/24）；保留原句作标题。
- 列表沿用 `article-list` 的橙色小标记；正文仍 Source Serif 4 + 两端对齐；`Read critically` 用 `ol.article-list` + 大一点的项距。
- 导读的 `h3` 不放进主目录；但 **全部进 PDF 书签**（见下）。

### 术语表（Glossary）

- 24 行的两列表格，列宽约 38 mm / 余下；`th` 术语用 Inter 7.2 pt 深蓝，`td` 解释 Source Serif 8.7 pt；1.35 mm 上下 padding、0.4 pt 浅线，表头小号橙色大写字 `TERM` / `MEANING IN THE ESSAY`（thead 设 `display:table-header-group`，允许跨页重复）。
- 24 行约 17 行 + 7 行分跨第 5–6 页；不要强行压进一页，也不要让某行与表头分离导致读不出列。若一页放得下，可以整表留一页；本版自然流。

### 小测与答案（Quiz & Answers）

- 6 题：5 道三选一 + 1 道开放题。题干：左侧橙色 `01` 编号 + 深蓝加粗题干；选项用 **3 列 grid**（每列约 50 mm），小号字母 `A/B/C` 橙色，选项文字 8.65 pt。这样 5 题加答案可压在 1 页（本次第 7 页）。
- `Quiz` 前若上一页有 leftover，接受自然续页；`h2` 与 `Answer first…` 不拆开。
- 开放题 `06 (Open question) …` 整段横跨；下面一条 0.55 pt 线分隔。
- `Answers` 用 `h3`，id `guide-answers`；整块浅暖色 `.answer-key`（顶部 0.9 pt 深蓝线、`break-inside:avoid`）。有序列表 1–6，保留原文的 `A./B./C.` 加粗。答案区不应把某个答案单独甩到下一页；本次与 Quiz 同页，页面还剩约 17% 空白是好的。
- 问答排版是“练习题+答案”，不是学术脚注；不要把答案改成脚注或移出章节。

### 页码与书签

- `pages.json` 增 `guide`, `guide01..guide06`, `guide_answers`；原 `intro`, `sec01..24`, `sources`, `notes` 全部重新从 PDF 读取（本次 `guide=3`, `intro=8`, `sources=20`, `notes=22`）。
- PDF outline 顶层：Cover / Contents / **Reading guide** / The essay / Sources / Reading notes（6 个顶层）；guide 下挂 6 节 + `Answers`；essay 下挂 Introduction + 24 节。本次共 38 个书签。不要用 raw `len(reader.outline)` 判顶层书签（pypdf 会把子列表算作 entry）；按 `Destination` 项数统计。
- 导读内部链接会新增 28 个 unique internal destination 使用（值与正文重叠）；HTML 内部锚点集合与 PDF 注释 `/Dest` 集合必须一致。导读只加 1 个外部链接（original URL，已在集合中）。
- 所有导读内容都要做文本覆盖校验：每个 markdown 块（段落、列表项、表项、题干/选项/答案）都应在导读页的规范化文本中出现；注意 quiz 题号在版面上与题干分开，以及 markdown 的 `Theme 1.` 变成 `THEME 01` 这类显示变换，校验时分别归一。

### 页码顺延后要改的地方

封面 `READING TIME` / `EXTENT`、目录摘要与 feature、Reading & printing 索引、`pages.json`、bookmarks 页码、所有历史页脚 `totalPages`、任何“见第 X 页”文字，以及图片页码期望。本次因目录重新收成一页，加导读后总页数 22（偶数）；若目录溢出成 3 页，优先压 TOC 的间距与说明，不要接受一页只有两行说明的“半空页”。旧版（无导读）17 页保留在 `out/previous-without-guide/` 作对照。
