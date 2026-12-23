# 交付前检查表

先跑自动审计，再肉眼看图；两项都过才算完。下面以 **含 5 页导读的 22 页版** 为基线（无导读旧版 17 页；括号里给旧版数值）。

## A. 自动审计

```powershell
python scripts/audit_pdf.py "out/<final>.pdf" `
  --expect-pages 22 `                          # 无导读 17
  --html article-print.html `
  --substack-json post.json `
  --body-pages 8-19 `                         # 无导读 3-14
  --image-spec "1:1,9:1,10:1,11:2,12:1,13:1,14:1,16:1,17:1,18:1,19:1" `
  --toc-json pages.json `
  --footer-marker "PRINT READING EDITION"
```

- [ ] 页数与预期一致（22；无导读 17）；全部 A4（594.96 × 841.92 pt）
- [ ] 元数据 Title / Author 正确；含导读版 Title 应有 `with Reading Guide`，`/Lang` 为 `en-US`
- [ ] 书签：本次 38 个（无导读 30）；6 个真实顶层：Cover / Contents / Reading guide / The essay / Sources / Reading notes；guide 下 6 节 + Answers，essay 下 Introduction + 24 节
  - 用 `sum(isinstance(o, Destination) for o in reader.outline)` 数顶层；`len(reader.outline)` 会把子列表算进去，本次是 8 而不是 6
- [ ] 图片：总数 12；页码 `1,9,10,11×2,12,13,14,16,17,18,19`；导读页 3–7 无图；**每一张都人工看过**
- [ ] 内部链接：29 个唯一目标（含 `#guide`）、63 个注释；HTML `#` 锚点集合与 PDF `/Dest` 集合一致；全部能在 `named_destinations` 解析
  - 导读：short-path 5 条 → sec-02/04/11/09/24；Theme 引用 22 条；目录 guide feature → `#guide`
- [ ] 外部链接：31 个唯一 URI、73 个注释；HTML 的 http(s) href 唯一集合与 PDF 一致；来源 30 条都在；导读 original URL 可点
- [ ] 原文：99/99 prose/heading/list 块都能在 essay 页（8–19）的规范化文本中找到；最后一句存在，没有尾段截断
- [ ] 导读：所有 Markdown 段落/列表项/表格 cell/题干/选项/答案都在导读页（3–7）的规范化文本中找到；元数据、note、免责声明、标题都在
- [ ] 目录：guide feature 标题 + 页码（03）可见；24 节 + Introduction + 来源 + 笔记页码与 `pages.json` 一致
- [ ] 没有未解析 destination、缺失图片、0 文本页、意外空白页；目录没有溢出到第二页

## B. 视觉检查（`document_render` 转图看）

**封面**
- [ ] 右上 `PRINT READING EDITION · WITH GUIDE`；标题/副标题/引语/图注都在页内
- [ ] `READING TIME ≈ 27 min total`；`EXTENT 24 sections · 12 figures · reading guide`；封面无页脚
- [ ] 封面图 `FIG. 01` 清晰，URL 正确

**目录**
- [ ] 目录完整在一页；没有 leftover 段落/空色块跑到第 3 页（本次曾出现，必须避免）
- [ ] 浅暖色 guide feature 有 `READER’S COMPANION · SUPPLEMENTAL READING GUIDE`、标题、细目、页码 03；与 24 节列表层次清楚
- [ ] 两栏对齐；右侧页码列齐；说明框不溢出；A NOTE 中“A supplemental reading guide precedes the essay.”在；“© Elad Gil; guide reproduced as supplied”在
- [ ] Reading & printing 的 `guide 03 · essay 08 · sources 20 · notes 22` 与实际一致

**导读（3–7）**
- [ ] 页 3：`READER’S COMPANION`、`A reading guide / to AI 10X in 2027`、副标题、Essay by/Published/Original、note 和 provenance 都在
- [ ] `01 Start with the main idea` 的短路径框完整；5 条有 01–05 编号并指向正文章节（链接不跑到下一行错位）
- [ ] Theme 1–4 的 `THEME 0N` 标签、`Sections:` 链接行、bullets、`READING TIP` 浅色 callout 都完整；没有标题落在页面最底
- [ ] Glossary 表头在两页都重复（TERM / MEANING IN THE ESSAY），24 行齐全；列宽舒适、无孤行
- [ ] `03`/`04`/`05`/`06` 各 h2 细线+橙色编号对齐；`Two smaller topics`、三个 difficult idea 的小标题层级可辨
- [ ] Quiz：5 道三选一每行 3 列、A/B/C 字母与文字对齐；开放题 06 完整；`Answers` 浅色答案框在 1 页内，未拆散
- [ ] 导读页脚 `3 / 22` … `7 / 22` 连续

**正文/来源/笔记**
- [ ] 页 8 仍是 essay opener（与导读明显分页）；正文 12 页（8–19）与原版一致，标题/图/图注没有因前移而变化
- [ ] 图注/来源句不分离；列表项不落单；页码/页脚正常
- [ ] 来源页 20–21 完整、条目 30 条、URL 不溢出；Return to contents 正常
- [ ] 笔记页 22 恰好 1 页；三个区域的横线数一致；colophon 正常

## C. 数字/内容核对

- [ ] 总页数 = 封面 1 + 目录 1 + 导读 5 + 正文 12 + 来源 2 + 笔记 1 = **22**（无导读：1+1+12+2+1=17）
- [ ] 导读 1,627 词 ≈ 9 分钟；原文 3,337 词 ≈ 18 分钟；总 ≈ 27 分钟
- [ ] 导读不混入原文 text-check：原文仍 24 节、99 块、12 图、30 条来源；导读有自己的内容覆盖与校验
- [ ] 封面、目录、书签、说明文字中，导读起点 03、原文起点 08、来源 20、笔记 22 一致
- [ ] 导读是独立的“读者手册”：标注 supplemental、not part of original essay；`Author: Elad Gil` 已改为 `Essay by`，不让人误以为 Elad Gil 写了导读
- [ ] 导读的词语/内容未被改写；只做 typographic smart quotes、标题编号显示和链接包装；回答与题目全在
- [ ] 原文拼写/标点未改；原文与导读均保留，旧无导读版在 `out/previous-without-guide/`
- [ ] 导读 `.md` 源文件仍在源文件夹；`guide_build.py` 可重建；`pages.json` 含 `guide*` 全部键

## D. 印前/交付

- [ ] 从最终桌面副本（不是 `out/` 草稿）检查；`Get-FileHash` 与源 out 文件一致
- [ ] 封面无页码；正文/导读左右页边距对称；A4 100% 不缩放
- [ ] 双面打印：长边翻页；本次 22 页 = 11 张（偶数，无空白尾）；无导读版 17 页 = 9 张、末张背面留白
- [ ] PDF 文件命名：`<Title> - <Author> - 打印阅读版.pdf`（桌面根目录，覆盖旧同名文件）
- [ ] 源文件夹：`<Title> - 打印源文件/`，含 `article-print.html`、`print.css`、`assets/`、`post.json`、`original-article.html`、`AI-10X-in-2027-reading-guide.md`、`guide_build.py`、`pages.json`、`build.py`、`render.mjs`、`finalize.py`、`validate.py`、`out/` 最终 PDF 和 `out/previous-without-guide/`
- [ ] `build.py` / `validate.py` 的 `post.json` 路径为 `BASE / "post.json"`，且能重跑
- [ ] 更新 `cover-preview.png`；用 `present` 提交 PDF；最终中文答复写清新页数、导读页 03–07、正位移到 08 后、旧版 17 页备份
- [ ] 最后用 `document_render` 看一次最终桌面副本的封面+目录，确认与预览一致
