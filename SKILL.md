---
name: web-article-print-pdf
description: >-
  把网页文章下载并重排为适合打印的 A4 阅读版 PDF：抓取全文与高清配图，设计封面、
  带真实页码且可点击的目录、页码页脚、PDF 书签、编号章节、图注、来源链接清单和阅读笔记页，
  并完成内容、链接与版面质检。也支持把用户补充的导读/阅读指南编成前置的补充章节。
  当用户要求“把文章下载/保存下来”“做成打印版或阅读版 PDF”
  “排版网页长文”“整理成适合打印的格式”“重做文章 PDF”时使用。
---

# 网页文章 → A4 打印阅读版 PDF

把博客 / Substack / 新闻长文，做成一本可以直接打印、值得收藏的薄刊式阅读版。不是浏览器截图，也不是网页直接 Print：**提取全文与原始配图，重新排成 A4 HTML，再用 Chrome 输出 PDF。**

默认风格：白纸、深海军蓝 + 珊瑚橙、Newsreader 大标题、Source Serif 4 正文、Inter 小标签；封面 + 两栏目录 + 编号章节 + 带编号图注的配图 + 来源索引 + 1 页阅读笔记。正文保留原文英文（用户要求翻译/双语再另做），只删站点外壳。

## 何时用

- 用户给出博客 / Substack / 新闻文章 URL，说“下载下来”“打印出来学习”“整理成适合打印的格式”“输出 PDF”；
- 用户已有网页长文或旧 PDF，想重排为封面 / 目录 / 页码 / 书签齐全的 A4 阅读版；
- 用户提供文章并补充了导读、术语表、小测等资料，要求编进同一份打印 PDF；
- 后续同类“把这篇也做成上次那样”的任务。

不适用：纯网页离线归档（要像素级原样）、表单/发票等办公文档、需要付费/登录才能读但用户无权访问的全文；不绕过 paywall。需要英文以外语言时在排版上换对应字体，不要硬套拉丁字体。

## 交付物

1. **桌面最终 PDF**：`<Title> - <Author> - 打印阅读版.pdf`
2. **源文件夹**：`<Title> - 打印源文件/`，内含 `article-print.html`、`print.css`、`assets/figures`、`assets/fonts`、`post.json`、`original-article.html`、`pages.json`、最终 PDF、构建/渲染/审计脚本。
3. 用 `present` 提交 PDF；最终答复用中文列清：页数、收录内容（封面/目录/正文/图/来源/笔记）、打印建议（A4、100%、长边翻页、彩色更佳）、源文件夹位置。可附一张封面预览。

## 必读资源（相对本 skill 目录）

| 资源 | 何时读 |
|---|---|
| `references/design-recipe.md` | 动手设计前；完整的版式、字号、颜色、封面/目录/正文/来源/笔记做法与编辑边界 |
| `references/workflow-and-pitfalls.md` | 开工前和卡住时；取数、渲染、分页、pypdf、字体、调版的实战步骤与全部坑 |
| `references/qa-checklist.md` | 交付前逐项打勾；自动审计 + 人工看图的完整清单 |
| `scripts/fetch_substack.py` | Substack 文章一键取 `post.json` + 原网页 + 高清图片（`assets/figures` + `images.json`） |
| `scripts/render.mjs` | Chrome DevTools Protocol 打印器：页脚/页码、封面单独渲染、`pageRanges`、字体加载检查 |
| `scripts/audit_pdf.py` | PDF 审计：页数/A4/书签/图片/链接/内链/来源正文覆盖/TOC 页码/字体 |
| `templates/print.css` | 本次最终样式表；类名 `.cover/.toc/.section/.figure/.backmatter/.notes` 可直接复用 |
| `templates/edition-skeleton.html` | 带注释的 HTML 结构骨架（把占位符换成你的内容） |

## 七步工作流

### 1. 取全文与图片

- `web_fetch` 用来快速看标题/摘要，但**长文会被截断，绝不能拿截断文本做版**。
- Substack：直接跑 `scripts/fetch_substack.py "<url>" --out-dir "<build>"`。它读 `/api/v1/posts/<slug>` 的 `body_html`（包含完整段落、列表、图、文章末尾 `OTHER POSTS`），保存 `post.json`、原网页 HTML 和全部原始图片。
- 取图用 `img@src`（Substack CDN）；原始 `substack-post-media.s3.amazonaws.com` 可能 reset。后缀与真实格式可能不一致，用 Pillow 的 `im.format` 判断并规范化。
- 其他站点：保存完整 HTML / 等懒加载内容后提取正文 DOM；保留原始网页；记下标题、副标题、作者、日期、字数、原文 URL。没有全文就不要假装完整。
- 同时留下：`post.json`、原始 HTML、图片 `assets/figures/figure-01…`、`images.json`。

### 2. 清点结构（先别写 CSS）

- 依次编号所有 `h2` → `01..24`；引言是第一个 `h2` 之前的内容；`(ASIDE: ...)` 为旁白段落。
- 图按出现顺序编号；**首图默认当封面 FIG. 01**，其余 02–12 进正文。逐张看原图并写中性图注（不是改写正文）。
- 原文链接按 URL 去重、保留首次出现的锚文本与所属节号；跳过图片包装和 CDN image 链接。本次 32 次正文链接 → 30 个独立来源。
- 建块模型：`p / ul / ol / figure / h2`；只调整结构（如 `*Taste...` 连排段转列表），不改原文词句、拼写、标点。原文的 `Graph from here.` 应并回对应图块。
- 若用户另给导读/补充稿（本次 `AI-10X-in-2027-reading-guide.md`）：用独立的 `guide_build.py` 解析 Markdown 并生成 HTML；指南放目录后、正文前。主目录加一条 guide feature；指南页必须标“Supplemental / not part of the original essay”。新增的导读链接可指向正文章节，详见 `references/design-recipe.md` 第 11 节。

### 3. 字体与 HTML/CSS

- 复制 `templates/print.css` 到 build 根目录；按 `templates/edition-skeleton.html` 生成 `article-print.html`。不要手抄正文，用 `build.py` 从 `post.json` 程序化生成。
- 字体：Google Fonts Latin + Latin-ext 子集（Newsreader / Source Serif 4 / Inter / IBM Plex Mono），本地 `assets/fonts/*.woff2` + `assets/fonts.css`。**`@import` 的 fonts.css 里 URL 要写 `fonts/...`，不是 `assets/fonts/...`。**
- 排完一次字体就必须是真实字体：`render.mjs` 会 `await document.fonts.load/check` 并在日志里打印 `checks`；若失败会报错。不要只信 `fonts.ready`。
- 页面几何、字体角色、封面构图、目录、章节、图表宽度、来源、笔记、编辑说明全部见 `references/design-recipe.md`。
- 目录和“见第 X 页”先用两位占位符 `00`；真实页码等 PDF 渲染后再填。目录标题用 `<a href="#sec-01">`，正文链接保留原 href。

### 4. 渲染与分页

- 先完整渲染一次带页脚的 `final-all.pdf`；封面用同一 HTML `pageRanges:"1"` + `displayHeaderFooter:false` 单独渲染成无页码 `final-cover.pdf`；再 pypdf 删原第一页、插入封面。
- 页脚模板放在 config 的 `footerTemplate`，包含 `<span class="pageNumber">` / `<span class="totalPages">`；CDP margin 用**英寸数字**，`preferCSSPageSize:true` + 0 margin，让 CSS `@page` 控制。
- 从首次渲染 PDF 的 outline（pypdf，递归 flatten）按顺序取 24 节页码；Chrome outline 标题可能吞空格，不要精确匹配标题。写 `pages.json`（导读版另需 `guide`、`guide01..06`、`guide_answers`），重新构建、重新渲染。填页码后再确认页数和各节位置没变。
- 本次 `pages.json` 示例见 `templates/pages.example.json`。

### 5. 调版（用真实 PDF，不要用 HTML 预览）

- 每次改一个变量重渲染。大图造成页底大洞：先把图缩 4–8%，再调图间距/节距；还不够就在**同一节或相邻节内**移动图（保持图号顺序）。这次把 FIG. 12 放在第 23 节后，正文 14→12 页（无导读版总 17；加 5 页导读后 22）。
- 检查并修复：图注/来源句被翻页拆开（source line 放进 `<figure>` 内）；列表最后一项落单（略缩图或项距，慎用整表 `break-inside:avoid`）；只剩 2–3 行的尾页；标题落页底。
- 允许节末自然留白、允许奇数页；不要为了凑偶数页塞空页或撑大内容。本次成品无导读 17 页，含导读 22 页（1 封面 + 1 目录 + 5 导读 + 12 正文 + 2 来源 + 1 笔记）。

### 6. 合并、书签、元数据

- pypdf：`clone_from` → `remove_page(0)` → `insert_page(cover,0)`；加 metadata、`/Lang`、`/PageMode /UseOutlines`；本次含导读版加封面/目录 + guide 父项（6 子节 + Answers）+ essay 父项（Introduction + 24 子节）+ 来源 + 笔记，共 38 个书签（6 个顶层）。
- 最终版渲染用 `outline:false`，避免 Chrome 自动 outline 的 page-1 引用在换封面后失效。内部链接和命名目标在本次流程中保留。
- 具体代码见 `references/workflow-and-pitfalls.md` 第 8 节。

### 7. 验证与交付

- 跑 `python scripts/audit_pdf.py <final.pdf> --expect-pages N --html article-print.html --substack-json post.json --body-pages 8-19 --image-spec "1:1,9:1,10:1,11:2,..." --toc-json pages.json`（无导读版正文从 3 起；本版从 8 起）。
- 重点：所有原文文本块（本次 99/99）覆盖、目录页码 = 实际节页、所有内部锚点/dest 可解析、外部 URI 唯一集合与 HTML 一致、图片数和页码分布正确、书签/元数据正常。
- 先加载 `office` skill，再用 `document_render` 逐页看：封面无页脚不裁切、目录不溢出、图/图注不分离、无压线、来源/笔记各自收尾。逐张检查图内文字可读。
- 复制最终 PDF 到桌面中文名；源文件夹也拷贝/整理；`present` 后给中文答复。详细检查表在 `references/qa-checklist.md`。

## 必须记住的几条

- **正文忠实是底线。** 改排版不改原文；删站点外壳（订阅、导航、推荐）；新增的编号/图注/目录/来源/笔记在“A NOTE ON THIS EDITION”中声明；保留 `© Author`。
- **先字体后版面。** 字体 URL 错会静默回退到 Georgia，导致白调一轮；`document.fonts.check` + PDF 字体资源都看。
- **页码从 PDF 来，不手填。** 目录 00 占位 → 读 outline/顺序映射 → 填 → 重渲染 → 复检；页数变化所有页码和“见第 X 页”一起重算。
- **链接数 ≠ 注释数。** 多行链接拆成多个 link annotation；比较唯一 URI/目标集合。
- **图片原始顺序 + 图号连续。** 可以移位置改善分页，但 FIG. 02…12 必须按阅读顺序出现；图注/来源句和图同块。
- **大图制造空白，不要盲缩。** 计算剩余高度；用 4–8 mm 步长或移动图，优先保清晰度与图文相邻。
- **别为偶数页牺牲版面。** 奇数页也正常（无导读版 17 页即 9 张纸，最后背面留白）；本次加导读后自然落在 22 页。
- **补导读不是改原文。** 导读是另一份材料：不得混入原文 text-check；封面/TOC/书签/页码全部要改成新结构，正文与来源整体后移；在封面、目录、页内三处标明是 supplemental，不能让它看起来像作者原文。
- **PDF 开了不算完。** 自动化内容/链接/页码审计 + `document_render` 肉眼逐页检查，两样都做。

## 本次验证基线（可作为健康样张）

- 含导读版 22 页 A4：封面 1、目录 1（`2/22` 起页脚）、**导读 5（3–7）**、正文 12（8–19）、来源 2（20–21）、笔记 1（22）。无导读旧版 17 页。
- 24 节、3,337 词、12 图（FIG.01 封面，FIG.02–12 正文）；30 条独立来源；31 个唯一外部 URL（含封面/导读/笔记/文章自身）；29 个内部目标。
- 99/99 原文文本块 + 全部导读块覆盖；38 个书签（6 顶层）；29 个内部链接目标 0 未解析；63 个内部链接注释、73 个外部注释。
- 成品参考：这次另存的 `AI 10X in 2027 - 打印源文件` 文件夹（不在本 skill 仓库内，含 `build.py` / `guide_build.py` / `finalize.py` / `validate.py` 与完整 assets）。下一轮同类任务最快的方式是复制它，替换 `post.json`/图/文案后重跑；也可以按 `references` 从零搭建。
