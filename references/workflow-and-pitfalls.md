# 工作流与踩坑记录

按顺序做：取全文 → 清点资产 → 搭 HTML/CSS → 渲染 → 用真实 PDF 算页码/调版 → 合并封面与书签 → 审计 → 交付。每一步都不要用“看起来差不多”代替验证。

## 0. 环境与工具

- Windows；用 `load_workspace_dependencies` 拿 bundled Python（含 `pypdf`、`Pillow`、`lxml`）与 Node。Node 24 自带 `WebSocket`/`fetch`，足以直接说 CDP，不必装 Playwright/Puppeteer。
- Chrome 首选 `C:\Program Files\Google\Chrome\Application\chrome.exe`（这次版本 159）；Edge 可当后备。安装版路径不要假设在 PATH。
- `scripts/render.mjs` 负责 Chrome 打印；`scripts/fetch_substack.py` 负责 Substack 取数；`scripts/audit_pdf.py` 负责审计。
- 视觉检查：加载 `office` skill 后调用 `document_render`，输入最终 PDF 与页号、DPI；它用 LibreOffice 渲染，能发现 pypdf 看不出的截断/空白/图片问题。它返回的图片可直接 `read_image` 或看工具附件。
- 走网络前先确认代理：本次环境有 `HTTP(S)_PROXY=http://127.0.0.1:7890`，中途代理失效导致 `Connection reset`；`curl --noproxy '*'` 直连成功。`fetch_substack.py` 已内置“先直连、再走代理、再 curl”的回退。如果 `web_fetch` 能取但 shell 网络不通，用它的结果做兜底。

## 1. 取全文（不要用 web_fetch 的截断结果来排版）

1. `web_fetch(url)` 只能快速看摘要/标题；长文会明确显示 `Content truncated`。**绝不能拿截断内容做 PDF**。
2. Substack（`*.substack.com` 或绑定的自定义域，如 `blog.eladgil.com`）：
   ```powershell
   python scripts/fetch_substack.py "https://blog.eladgil.com/p/ai-10x-in-2027" --out-dir "C:\...\build"
   ```
   它请求 `https://<host>/api/v1/posts/<slug>`，保存 `post.json`（`body_html`、`title`、`subtitle`、`post_date`、`wordcount`、`canonical_url`、`cover_image`…），保存原网页 `original-article.html`，并按正文顺序下载/规范化图片到 `assets/figures/figure-01.jpg…`，同时写 `images.json`（含原始尺寸、alt、来源 URL）。
   - 必须用 API 的 `body_html`，不是页面 DOM 的侧栏/推荐内容。`OTHER POSTS`、订阅组件等在 `body_html` 末尾，解析时要截断。
   - 图片下载用 `img@src`（Substack CDN）。原始 `substack-post-media.s3.amazonaws.com` 在本次网络下连接重置；CDN URL 成功。有些 `.png`/`.jpeg` 后缀与字节实际格式不一致（CDN 返回 JPEG）；用 Pillow 检测 `im.format` 并按真实格式保存，否则 `read_image` 会报错。全部转 RGB、白底合成透明图、JPEG q94/PNG 优化。
   - API 响应若没有 `body_html`（付费/删除），停下来说明，不要假装抓全。
3. 其他博客/新闻/长文：
   - 先 `web_fetch` 看结构，再用 `curl.exe` 保存完整 HTML（必要时浏览器/DOM 提取，`bsk` 或其它浏览器工具）。
   - 动态网站/懒加载图片：滚动/等待到全文出现，再提取正文 DOM；不要用整页截图。
   - 需登录才可读的内容只处理用户有权访问的；不绕过付费墙。
4. 文章里可能同时存在作者引用和站方推荐：按语义拆正文与外壳，保存被删除项，在“A NOTE ON THIS EDITION”里说明。
5. 记录：标题、副标题、作者、发布日期（展示用，例如 `17 December 2026`）、字数（`wordcount`）、保存日期、URL、许可/版权说明。阅读时间 `round(words/190)`，本次 3337→18 分钟。

## 2. 清点资产，建立结构

在原 `body_html` 上做一次“结构清单”：

- 所有 `h2`：得到节数（本次 24），把标题按出现顺序编号 `01..24`。保留原文标题，不为排版改写。
- 引言：第一个 `h2` 之前的 `p`（本次 4 段）。`(ASIDE: ...)` 单独标记。
- 列表：`ol/ul` 原样；作者用 `*` 开头的段落（本次 `*Taste based…`）可转成 `ul`，去掉星号。`strong` 要保留。
- 图：正文里 `figure/img` 按出现顺序编号；第一张等于封面图（`FIG. 01`），其余进正文 `FIG. 02…`。本次 12 张。检查所有 alt/图内文字；写图注前逐张看。
- 外部链接：只取 `<a href>`，跳过图片包装链接与 `substackcdn.com/image`；按 URL 去重、保留第一次出现的锚文本+所属节号。本次原文有 32 次正文链接、30 个独立目标。
- 需要一个正文“块级”模型：`p`（含 inner HTML） / `ul` / `ol` / `figure` / `h2`。后续改版只改这个模型，不动原文文本。
- 目标路径约定：
  - build：`<工作目录>/build/`（`post.json`、`original-article.html`、`assets/figures`、`assets/fonts`、`article-print.html`、`print.css`、`pages.json`、`out/`）。
  - deliver：桌面 `<Title> - <Author> - 打印阅读版.pdf`；源文件放 `<Title> - 打印源文件/`。

## 3. 字体与 CSS：先把字体跑通

1. 从 Google Fonts API 取 CSS，例如：
   ```
   https://fonts.googleapis.com/css2?family=Newsreader:ital,opsz,wght@0,6..72,400..700;1,6..72,400..700&family=Source+Serif+4:ital,opsz,wght@0,8..60,400..700;1,8..60,400..700&family=Inter:wght@400..700&family=IBM+Plex+Mono:wght@400;500&display=swap
   ```
   Windows 下若 curl 报 `CRYPT_E_REVOCATION_OFFLINE`，用 `curl.exe --ssl-no-revoke`。
2. 只下载 latin + latin-ext 的 woff2（本次 14 个文件，约 1 MB），命名去掉空格：`source-serif-4-normal-400_700-latin.woff2`。`assets/fonts.css` 用 `@font-face`，**URL 相对于 fonts.css 的目录**：
   ```css
   @font-face { font-family:'Source Serif 4'; font-style:normal; font-weight:400 700;
     src:url('fonts/source-serif-4-normal-400_700-latin.woff2') format('woff2'); unicode-range:...; }
   ```
   错误写法 `url('assets/fonts/...')` 放在 `assets/fonts.css` 里会解析为 `assets/assets/fonts/...`；结果 `document.fonts.status` 仍可能是 `loaded`，但整份 PDF 实际全用 Georgia/Segoe 回退。**这次因此白调了一轮版面**。
3. 用 `render.mjs` 的日志确认：
   ```
   fonts=14 checks={"Source Serif 4":true,"Newsreader":true,"Inter":true,"IBM Plex Mono":true}
   ```
   同时检查 PDF 页面资源的字体；`font.fonts` 只统计注册数，不证明用到了。
4. 字体与字号是版面的基础：用最终字体渲染 1 次、再开始缩图/移图；任何字体替换都会改变换行、页数和所有页码。不要先按回退字体调好再修字体。
5. 若某些符号（`≈`、`↑`、稀有字母）落在子集外，Chrome 会混入 Georgia/Arial 等系统字回退；通常可接受。要彻底统一，换用包含该字符的字体或改写符号（如 `approx.`）。变量 WOFF2 常以 Type3 字形嵌入，打印仍是矢量；不要求“PDF 字体列表显示字体名”。

## 4. 由数据生成 HTML

不要手抄正文。写一个 Python `build.py`：

- 读 `post.json` + `lxml.html` 解析 `body_html`；
- 生成：封面、目录（数据行）、开篇、章节+图+列表、来源列表、笔记页；
- 原文文本原样输出（仅工具性转义）；`inner_html` 保留 `<a>/<strong>/<em>/<br>`，递归处理 tail 空白，避免丢空格或丢链接；
- 对 `*` 段落的列表化、`source-line` 归并、图宽/自定义图注在构建层处理。

生成顺序：**目录页码先写 `00` 占位**（2 位宽），首次渲染后用真实页码替换。`pages.json` 字段建议（本次含导读版；无导读版少了 `guide*` 字段，`intro` 为 3）：
```json
{"contents":2,"guide":3,"guide01":3,"guide02":3,"guide03":5,"guide04":6,"guide05":6,
 "guide06":7,"guide_answers":7,"intro":8,"sec01":8,"sec02":8,"sec03":9,"sources":20,"notes":22}
```
并在所有“见第 X 页”的说明文字里使用同一份映射。

HTML 中所有页面导航都写成真实锚点：
```html
<a href="#sec-01">…</a> · <a href="#sources">…</a> · <a href="#notes">…</a>
```
正文外部链接保持原 `href`，不用 JS 拦截。

## 5. Chrome 渲染（CDP）

`scripts/render.mjs` 用 Node 启动 headless Chrome，读 `config.json`，等字体/图片、再 `Page.printToPDF`。关键参数：

```json
{
  "html": "article-print.html",
  "output": "out/final-all.pdf",
  "displayHeaderFooter": true,
  "footerTemplate": "...",
  "headerTemplate": "<span></span>",
  "margin": {"top":"0mm","bottom":"0mm","left":"0mm","right":"0mm"},
  "preferCSSPageSize": true,
  "outline": false,
  "tagged": false
}
```

- **CDP 的 margin 参数是数字英寸**，不是 CSS 字符串；`render.mjs` 已把 `19mm` 转成英寸。用 `preferCSSPageSize:true` 时，纸宽/高和 `@page margin` 从 CSS 读；把 CDP margins 设为 0 即可使用 CSS `@page`。
- 页脚模板用 Chrome print CSS 像素。要放页数必须用 `displayHeaderFooter:true`，模板里 `<span class="pageNumber"></span>` / `<span class="totalPages"></span>` 由 Chrome 替换；内容区会避开 footer 的 margin-bottom。本次页脚模板：
  ```html
  <div style="width:100%;padding:0 22mm;box-sizing:border-box;font-family:Arial,'Segoe UI',sans-serif;font-size:7.6px;color:#7b7263;-webkit-print-color-adjust:exact;">
    <div style="border-top:0.45px solid #d8cfbf;padding-top:4px;display:flex;justify-content:space-between;align-items:baseline;letter-spacing:0.07em;">
      <span style="font-weight:700;color:#1b2b3e;letter-spacing:0.14em;">AI 10X IN 2027</span>
      <span style="letter-spacing:0.09em;">ELAD GIL &middot; PRINT READING EDITION</span>
      <span style="font-variant-numeric:tabular-nums;letter-spacing:0.06em;"><span class="pageNumber"></span> / <span class="totalPages"></span></span>
    </div>
  </div>
  ```
  文本颜色、字体、边距都内联，模板不继承页面 CSS。
- `Page.printToPDF` 中 `pageRanges:"1"` 可只渲染封面，`displayHeaderFooter:false` 得到**无页码封面**；正文渲染则带页脚。两步渲染同一份 HTML：
  - `final-all.pdf`：全部页面，带页脚。
  - `final-cover.pdf`：仅第 1 页，无页脚。
- 封面的 `@page :first { margin:0 }` 让 `.cover` 占满 210×297mm；若用 CSS page margin，则封面不必一定满幅，但这次满幅有海报告白的感觉。首面页脚覆盖会隐藏掉，仅替换第一页即可。
- `outline:false / tagged:false`：最终书签自己加，避免 Chrome 自动书签在替换封面后页 1 引用失效。首次映射阶段可以 `outline:true` 输出一份草稿，或直接文本搜索。
- 注意 `await document.fonts.check('10pt "Family"', 'sample')` 而不是只 `await document.fonts.ready`；图片要 `decode()` 且 `naturalWidth>0`。`render.mjs` 已做。

## 6. 页码：从渲染后的 PDF 反读，而不是估

首次渲染（目录显示 `00`）后：

1. 用 pypdf 读 Chrome 的 outline。结构是嵌套的 `Destination` 与 list，需要递归 flatten：
   ```python
   def flat(items):
       out=[]
       for o in items:
           if isinstance(o, list): out += flat(o)
           elif isinstance(o, Destination):
               out.append((o.title, r.get_destination_page_number(o)+1))
       return out
   ```
2. Chrome 的 outline 标题可能把行内片段连在一起（`AI 10Xin 2027`、`linear,capability`、`willaccelerate`）。**不要依赖标题完全相等**。标题的出现顺序稳定：`Contents` → `AI 10X in 2027` → 24 个一级章节 → 来源 → 笔记。按顺序取前 24 个一级条目映射 `sec01..sec24`，`intro` 取 essay 标题那页，`sources` 找 `The essay, linked`（或按顺序），`notes` 找 `A page to think on`。 
3. 写 `pages.json`，重新 `build.py pages.json` → 重新渲染 → 再读/对比。若直接对比新 outline 还是按顺序即可；同时用章节标题做文本搜索校验。
4. 目录标题 `<a href="#sec-01">` 的锚点由 Chrome 输出成 `/Dest /sec-01` 注释；页面上有对应的**命名目标**（`reader.named_destinations`，键在 pypdf 里可能是 `/sec-01` 也可能 `sec-01`，要 `lstrip('/')` 归一）。  
5. 页脚从目录页开始是 `2 / N`（封面不编号）；总页数 N 要随最终页数更新，模板 `totalPages` 自动给。若最终页数变化，所有“见第几页”文字和目录都要重算。
6. 别把“超链接数量”当作“链接个数”：一个多行锚文本会被 Chrome 拆成多个 link annotation（本次 27 个概念链接变成 33 个注释；总内部注释 35）。校验时比较**唯一目标集合**与期望，而不是注释条数。

## 7. 调版的实战顺序

先渲染整本看“每页最后一行是什么”，再决定动哪里。用 `pypdf` 提取每页末端文字或直接 `document_render` 看页面；不要只看 HTML。

典型问题与对策（均发生在本次）：

- **图后有大段空白**：大图放不进当前页底部。先算剩余高度（mm），尝试把图宽缩 4–8%（图高按比例降），或微调节距/图间距；仍不行时，在**同一节内**移动图的位置（比如把图 12 放到第 23 节之后）让后面的文字填满当前页。保持图号顺序，不要为了满页破坏图文的相邻关系。
- **图注/来源句被翻页拆开**：把 `.source-line` 放进 `<figure>`（`break-inside:avoid` 已作用于整块）；不要把 author source line 留成独立 `<p>`。
- **列表最后一项单独跑到下一页**：给列表末尾项找 1 行的空间——缩 2–5 mm 图宽、减 0.3 mm 列表项距、略减节距。慎用 `break-inside:avoid` 整个大列表；把整个列表推走可能产生更大的空洞。
- **整页只剩 2–3 行结尾**：尝试把最后一张图缩一点、减最后几节的间距，或把图 12 后移/前移；本次把图 12 放第 23 节后，使正文从 14 页收至 12 页（无导读版总 17）。不要为了让结尾挤进上一页而牺牲图的清晰度；允许最后一段占据末页的部分留白。
- **某个目录条目页码错**：不要在 HTML 里手写页码；从 PDF outline/顺序映射并回填；回填后渲染再检查一遍（填数字不会改变宽度，但要确认）。
- **页数变了**：目录页/来源页/页脚/“见第 X 页”/PDF 书签都要重算，不能沿用旧 `pages.json`。`audit_pdf.py --toc-json` 可快速验证目录页上有这些页码。
- **不要强行偶数页/强迫每页全满**：无导读版 17 页，双面 9 张（末张背面留白）是可接受的；加导读后自然落在 22 页。杂志式排版允许节末留白，只要不是内容被拆碎或图片不可读。
- 每次只动一个变量并重渲染；记录有效改动（如“图 8 154→144mm 使 4 条列表收回第 9 页”）。被调过的图宽保留最终值，别凭感觉缩放。

## 8. 合并、书签、元数据（pypdf）

最终文件组装（参考 `finalize.py`）：

```python
from pypdf import PdfReader, PdfWriter
from pypdf.generic import NameObject, TextStringObject

r = PdfReader("out/final-all.pdf")
cover = PdfReader("out/final-cover.pdf")
w = PdfWriter(clone_from=r)
w.remove_page(0)
w.insert_page(cover.pages[0], 0)

w.add_metadata({"/Title": "...", "/Author": "...", "/Subject": "...", "/Keywords": "...", "/Creator": "..."})
w._root_object[NameObject("/Lang")] = TextStringObject("en-US")
w.page_mode = "/UseOutlines"
w.add_outline_item("Cover", 0)
w.add_outline_item("Contents", 1)
essay = w.add_outline_item("The essay — AI 10X in 2027", 2, bold=True)
w.add_outline_item("Introduction", 2, parent=essay)
for n, title in enumerate(section_titles, 1):
    w.add_outline_item(f"{n:02d} · {title}", page_from_pages_json - 1, parent=essay)
w.add_outline_item("Sources & further reading", sources_idx)
w.add_outline_item("Reading notes — A page to think on", notes_idx)
w.write("out/final.pdf")
```

- `remove_page(0)` + `insert_page(cover_page,0)` 在本次经验中保留了正文的命名目标、内部/外部链接和目录点击；替换后重新打开校验 dest 和 URI。
- 如果先渲染了 Chrome 自动 outline，封面页替换会让 page-1 书签引用失效；所以最终版用 `outline:false` 后手工加书签更省心。
- 书签是一级/嵌套书签都行；无导读版为 5 个真实顶层 + 25 个子项 = 30 书签；含导读版新增 guide 父项（6 子节 + Answers），共 38 书签、6 个顶层。`page_mode = "/UseOutlines"` 让 PDF 打开时提示书签面板（看阅读器而定）。注意 pypdf 的 `len(reader.outline)` 会把嵌套子列表也当作一项（无导读版返回 6、含导读版返回 8），统计顶层要数 `Destination`。
- 元数据：标题、作者、主题、关键词、创建者；保留 `/Producer`（Skia/PDF）即可。`/Lang en-US` 利于辅助技术。
- 读/写 Chrome PDF 时可能看到 `Object count … exceeds defined trailer size` 的日志（来自 Chrome 输入文件的 xref 大小）；只要最终用独立读取器读得通、LibreOffice 能完整渲染即可。不要用“pypdf 读时打了一条日志”判断 PDF 损坏。

## 9. 验证：不是“PDF 打开了”就算完

**内容完整性**

- 原 `body_html` 里每一个 `p/h2/li` 文本（去掉 `*` 列表前缀）都应在正文页规范化文本中出现。规范化：casefold、去掉所有非字母数字、去掉/统一 `ʼ`→`'`、处理 `ﬁ/ﬂ` 连字；**先去掉每页的页脚行**（`footer-marker`），否则跨页段落会被 footer 文本截断。
- 开篇首字母浮动会提取到 opener 标题前，第一块允许检查去掉首字母后的文本。
- 原文最后一句要单独检查（避免尾段遗漏）；同时确认没有多出来的“推荐/订阅”文本。
- 若用 `audit_pdf.py --substack-json post.json --body-pages 8-19`（无导读版 3-14），它已做上述逻辑；要确保正文页码范围不含目录、封面图与导读页。导读是另一份材料，用自己的块级校验，不要混进原文覆盖测试。

**页码**

- `pages.json` 中每个 `secNN` 要等于实际包含该节标题的页码；用顺序搜索（每节标题的 alnum 键在连续页中查找）或直接从最终 outline 读取。
- 目录页的 24 个数字都应出现在目录页上；来源页/笔记页页码对；页脚序号 `2/N…N/N` 连号；封面不含 `1/N`。

**链接**

- HTML 外部 `href` 的唯一集合 == PDF 的 `/URI` 唯一集合（可能多出封面 URL、笔记 URL、来源条目中的重复；以源 HTML 为准比较超集）。
- HTML 内部 `href="#..."` 的唯一集合 == 注释 `/Dest` 的唯一集合（忽略额外重复）。
- 对每个内部 dest 在 `reader.named_destinations` 能找到；所有 dest 目标页码正确。
- 来源页每条 URL、正文的 `Graph from here.`、`2027 is going to be a big year` 都要是可点击注释。

**图与版面**

- 图总数、每页图数、顺序 (`FIG. 01` 封面，02–12 正文)；逐张看是否被裁切、是否可读。
- `document_render` 把每页转图检查：标题/图注/列表无溢出或压线；页脚没有遮正文；目录/来源页结尾不溢出；笔记页恰好 1 页；无空白页（除非刻意留白）。
- 注意中文字体/Emoji/CJK 字符可能不在 latin 子集，字体回退会改变行宽；中文文章要换 CJK 字体并重测。

**印前**

- 缩放：Chrome 用默认 1 / CSS 100%；A4 页面尺寸 594.96×841.92 pt（±0.2）；封面满幅 595×842。
- 封面无页脚；内页左右页边距对称，双面长边翻页不夹字。
- 黑白/灰阶可读性（可选）：深底图仍可辨，彩色图表在灰度下不依赖颜色单一通道。
- 文件大小：无导读版 3.47 MB；含导读版 4.10 MB（12 张图 + 变量字体 Type3 + 导读）。若 >10 MB 可再压缩图或换静态字体，但优先保清晰度。

**交付**

- 复制最终 PDF 到桌面，中文名：`<Title> - <Author> - 打印阅读版.pdf`；保留 `打印源文件/`（HTML/CSS、图、字体、post.json、原始网页、脚本、`pages.json`）。源文件里用到的 `post.json` 和构建脚本路径要自洽（本次把 `post.json` 放进源文件夹并改 `BASE / "post.json"`）。
- 用 `present` 提交 PDF；最终答复用中文列：页数、收录内容（封面/目录/正文/图/来源/笔记）、打印建议（A4 100%、长边翻页、彩色更佳、黑白正文可读）以及源文件夹位置。可附封面预览。
- 交付前再跑一遍 `audit_pdf.py`，并打开最终桌面副本（而非 `out/` 旧稿）检查一次。

## 10. 常见误判

| 看到的现象 | 实际原因 | 正确做法 |
|---|---|---|
| `document.fonts.status === "loaded"` 但标题像 Georgia | `@font-face` 相对路径错了；字体注册了但加载失败 | `document.fonts.check('10pt "Newsreader"',...)`；检查 `assets/fonts.css` 的 URL |
| `PDF` 字体列表只有 Georgia/Segoe/Arial | 变量 webfonts 被 Skia 转成 Type3；系统字只用于 `≈`、`↑` 等回退 | 打印可用，不必重做；要完全 TrueType 就换静态字体 |
| 目录页的页码和实际差一页 | 封面算/不算页号；填数后页数改变 | 用 PDF 页序从 1 起、封面照算页序；`pages.json` 与 footer 的 `totalPages` 对齐；重渲染后复检 |
| 链接数量对不上 | 多行链接拆成多个 annotation | 比较唯一目标集合；每个概念链接至少 1 个 annotation |
| 图片读不了/`read_image` 说不支持 | 后缀是 `.png` 但字节是 JPEG | Pillow 读 `im.format`，按实际格式存；不要信 URL 后缀 |
| 跨页段落内容校验失败 | 页脚文本插进提取结果；手写/弯引号变成 U+02BC | 检查前删 footer 行；alnum 前统一/去掉 `ʼ`；允许首字母 dropcap 特例 |
| 调版后空白仍很大 | 宽度只缩 2 mm 不够跨过断点；布局对小数敏感 | 每轮测量“还差多少”，用 4–8 mm 步长或换图位置，不要盲缩 |
| 页码全对但目录点击无效 | 替换封面时丢了命名目标；或 `href` 写成了文字 | 用 pypdf 检查 `/Dest` 与 `named_destinations`；用标准 `<a href="#id">` |

## 11. 中途加入用户补充的导读/阅读指南

这次用户后来才把 `AI-10X-in-2027-reading-guide.md` 放进源文件夹，要求并入 PDF。原则：**不改原文、不混校验、重排前后所有导航**。

1. **另建解析器**：`guide_build.py` 读 Markdown，解析 frontmatter 式 bullet、`##`/`###`、段落、`ul/ol`、表格、`---`；把 `**bold**`/弯引号处理成 HTML。原文照排，不做摘要、不改词。`GUIDE_WORDS` 可用 `re.findall` 另算阅读分钟。
2. **放对位置**：`Contents` 后、`<main class="essay">` 前插入 `<section class="guide">`，设 `break-before:page`。导读是 front matter，目录里的 `Introduction` 与后续 24 节页码整体后移。原文的正文起始页从 3 变 8；`pages.json` 的所有值重新从渲染后的 PDF outline 读取。
3. **目录不要被挤爆**：guide feature 约 18–20 mm（浅暖色块 + 小标/标题/一行细目 + 页码）。加入后目录很可能会溢出第二页——本次就溢出了，结果第二页只剩“A NOTE...”左右两小段加一个空 splash，绝不能交付。处理：
   - TOC 行 padding 2.05/2.2 → 1.55/1.65 mm；标题字号 9.55→9.35 pt、行高 1.29→1.26；
   - `Contents` 38→36 pt；`toc-back` padding 3.1→2.6 mm；
   - edition note margin 7→5.2 mm、font 8.45→8.3 pt；print-tips 同步略收；
   - 说明文字精简（只加“A supplemental reading guide precedes the essay.”一句，不在 note 再长篇介绍导读）。
   调整后目录重新成为完整一页，总页数 22（封面 1 + 目录 1 + 导读 5 + 正文 12 + 来源 2 + 笔记 1）。
4. **封面/前言同步**：`PRINT READING EDITION · WITH GUIDE`；`Reading time ≈ 27 min total`（18 原文 + 9 导读，`round(words/190)`）；`Extent 24 sections · 12 figures · reading guide`；目录 feature、Reading & printing 的页码快捷索引、NOTE 的补充说明都要改。不要把作者署名改成导读作者：`Author` 在导读元数据里指原文作者，版面上改标 `Essay by`。
5. **导读版式**：具体字号/class 见 design-recipe 第 11 节。关键类名：`.guide`, `.guide-opener`, `.guide-title`, `.guide-note`, `.short-path`, `.theme-head`, `.theme-sections`, `.reading-tip`, `.glossary`, `.quiz-options`, `.answer-key`, `.answers-list`。原 `print.css` 的 `.section` 规则可直接复用于导读 h2/正文；额外调高导读 h2 至 19 pt、guide h3 14.4/14.8 pt。
6. **交叉链接（可选但推荐）**：把“If you have limited time…”的 5 个条目指向 `#sec-02/#sec-04/#sec-11/#sec-09/#sec-24`；把四个 Theme 的 `Sections:` 各段分别指向对应的 3–6 个正文节。显示文字不变，仅加 `<a>`。这会把内部 link annotations 从 35 增到 63、unique 目标从 28 增到 29（加 `#guide`）。校验仍是集合比较。
7. **书签**：`finalize.py` 从 `GUIDE_INFO["sections"]` 拿 6 个标题；顶层加 `Reading guide — A reading guide to AI 10X in 2027`，下挂 6 节 + `Answers`；essay 父项页码用 `pages["intro"]-1`，不要写死 2。38 书签、6 个真实顶层（pypdf 的 `len(reader.outline)` 会把子列表也计入，按 `Destination` 项数统计）。
8. **导读独立校验**：从 `guide_build.GUIDE_SECTIONS` 逐块检查 PDF 导读页文本。注意版式变换带来的归一：题号 `1.`→`01` 且与题干分开、`Theme 1.`→`THEME 01`、smart quotes、表格逐 cell 检查（整行可能提取顺序不同）。导读元数据/note/免责声明/标题也要查。原文 99 块的覆盖只查 `intro..sources-1`。本次全部通过。
9. **不要忘记旧版**：把无导读版本复制到 `out/previous-without-guide/`（PDF + HTML/CSS/构建脚本/pages.json）再改。交付桌面 PDF 用同名覆盖；更新 `cover-preview.png`；最终 validate 仍需过。

## 12. 可直接复用的代码位置

- `scripts/render.mjs` —— CDP 打印器（完整、无 npm 依赖）；配置文件见其头部。
- `scripts/fetch_substack.py` —— Substack 文章+图抓取/规范化；也可当作子集图片下载参考。
- `scripts/audit_pdf.py` —— 通用 PDF 审计（页面/图片/链接/文本覆盖/TOC 数字/书签/字体）。
- `templates/print.css` —— 本次最终 CSS（29.6 KB），含 `.cover/.toc/.guide/.section/.figure/.backmatter/.notes`；直接复制后改文案/图宽即可。
- `templates/edition-skeleton.html` —— 带注释的 HTML 结构骨架（封面→目录→开篇→章节→来源→笔记）。
- `templates/guide_build.example.py` —— 本次导读 Markdown 的解析/排版实现（含 short-path、Theme 引用、术语表、Quiz、答案块）；结构相近的导读可复制改，其他结构的导读参考其模式。
- 本次完整实现（含四个定制脚本）另存在本机的 `AI 10X in 2027 - 打印源文件` 文件夹（未随本 skill 分发，因为含文章正文、图片与字体）：`build.py`（原文解析/生成）、`guide_build.py`（导读解析/生成）、`finalize.py`（合并+书签）、`validate.py`（原文+导读专项验证）、`pages.json`、`print.css`、`article-print.html`。要做“再来一篇 Substack 长文”时，从这套源文件复制改是速度最快的。
