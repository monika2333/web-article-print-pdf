# web-article-print-pdf

把网页文章（Substack、个人博客、新闻长文）下载并重排为 **A4 打印阅读版 PDF** 的 DeepSeek Harness skill。

不是网页截图，也不是浏览器直接 Print：它会提取全文和原始配图，重排成一本可以打印、放在桌上阅读的小册子。

## 成品包含

- 编辑杂志感的封面（可放原文首图）、双栏可点击目录、真实页码、PDF 书签、页脚页码
- 原文完整重排：编号章节、图注、图号、列表、原文链接
- 来源索引：去重后的全部链接，带所属章节标记
- 可选一页阅读笔记区
- 可选补充阅读指南：核心观点、主题导读、术语表、难点解释、小测与答案
- 质量检查脚本：A4 页面/书签/图片/链接/目录页码/正文覆盖

本次为本版（v0.1.0）的设计样例是一篇 3,337 词、24 节、12 图的长文；加 5 页导读后成品 22 页 A4。

## 安装

把仓库克隆到 DeepSeek Harness 的用户技能目录：

```powershell
git clone https://github.com/monika2333/web-article-print-pdf.git "$env:USERPROFILE\.agents\skills\web-article-print-pdf"
```

macOS / Linux：

```bash
git clone https://github.com/monika2333/web-article-print-pdf.git ~/.agents/skills/web-article-print-pdf
```

重启或新开一个 DSH 会话后，它应出现在技能目录中；可以输入 `/web-article-print-pdf`，或直接说：

> 用 web-article-print-pdf 把这篇文章做成 A4 打印阅读版。

## 内容结构

| 路径 | 用途 |
|---|---|
| `SKILL.md` | 主说明：触发条件、七步工作流、交付标准 |
| `references/design-recipe.md` | 版式设计配方：封面、目录、正文、图注、来源、笔记、导读 |
| `references/workflow-and-pitfalls.md` | 取数、Chrome 渲染、分页、pypdf、字体、调版、导读并入与常见坑 |
| `references/qa-checklist.md` | 交付前逐项检查表 |
| `scripts/fetch_substack.py` | 抓取 Substack 公开文章、图片并规范化 |
| `scripts/render.mjs` | 无 npm 依赖的 Chrome DevTools Protocol 打印器 |
| `scripts/audit_pdf.py` | PDF 审计（页数/书签/图片/链接/正文覆盖/TOC 页码） |
| `templates/print.css` | 成品样式表（含导读样式） |
| `templates/edition-skeleton.html` | 带注释的 HTML 结构骨架 |
| `templates/guide_build.example.py` | 导读 Markdown → 印刷 HTML 的解析样例 |
| `templates/pages.example.json` | 页码映射示例 |

完整成品（含版权文章、图片、字体及成品 PDF）不随本仓库分发；本仓库只包含技能说明、脚本与版式模板。

## 依赖

- DeepSeek Harness（本 skill 为 DSH skill，遵循 `~/.agents/skills/<name>/SKILL.md` 目录格式）
- Chrome 或 Edge；非 Windows 环境请设置 `CHROME_PATH`，或在 render 配置里设 `"chrome": "..."`
- Node.js 22+（使用内置 `WebSocket` / `fetch`；原开发环境为 Node 24）
- Python 3.10+：`pypdf`、`Pillow`、`lxml`
- DSH `office` skill（用 `document_render` 逐页做视觉检查）
- 可选 `curl`（下载/网络回退用）

## 快速流程

1. **取全文**：Substack 用 `python scripts/fetch_substack.py "<url>" --out-dir build`；其他站点保存完整 HTML/正文。
2. **清点结构**：`h2` → 编号章节；图片按顺序编号；独立链接去重；把原文和站点外壳分开。
3. **搭 HTML/CSS**：用 `templates/print.css` 与结构骨架生成 `article-print.html`；先确认字体真实加载。
4. **Chrome 渲染**：`node scripts/render.mjs config-final.json` 生成带页脚的正文，再用 `pageRanges:"1"`、无页脚渲染封面。
5. **回填页码**：从渲染后的 PDF outline 读取真实页码 → 更新 `pages.json` → 重渲染。
6. **合并**：pypdf 替换封面、加书签、元数据、`/Lang`。
7. **审计与看图**：`python scripts/audit_pdf.py ...` + `document_render` 逐页检查，然后交付。

详细步骤、设计参数和全部踩坑见 `references/`。

## 版本管理

- 提交历史在 `main` 分支
- 版本记录见 [CHANGELOG.md](CHANGELOG.md)
- 当前起始版本：`v0.1.0`（2026-12-23）

## 使用提醒

- 只处理用户有权访问的文章，不绕过付费墙/登录。
- 原文忠实是底线：只删站点外壳（订阅提示、推荐列表等），不改写原文；编辑新增内容（图注、目录、导读等）要明确标注。
- 生成的 PDF 只用于个人学习/阅读时，仍应保留原作者署名与来源链接。
- 本仓库暂未附带开源许可证；若要公开分享或让他人二次分发，请先确定许可证。

维护者：[@monika2333](https://github.com/monika2333)
