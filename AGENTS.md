# AGENTS.md — dendenpages 博客自治维护工作流

任何 AI Agent（Claude Code、Codex、Gemini / Antigravity、Cursor 等）拿到本仓库后，按本协议即可端到端完成**新增原创、抓取翻译外文、导入 Notion 笔记、修改样式、更新 RSS、重切字体、自动化验收与上线发布**，无需额外追问架构细节。

- **线上地址**：`https://shangguan2613.github.io/dendenpages/`（GitHub Pages 直接从 `main` 分支根目录部署）
- **RSS 订阅源**：`https://shangguan2613.github.io/dendenpages/rss.xml`（人类预览页：`/rss/`）
- **作者社交账号**：X `@zhujiwoo`（`https://x.com/zhujiwoo`） · GitHub `@ShangGuan2613`

---

## 一、仓库地图（单一真相源原则）

```text
dendenpages/
├── AGENTS.md                     # 本工作流协议（Agent 第一入口）
├── site.json                     # 【单一真相源】全站元数据与文章清单
├── index.html                    # 主页（〇一 个人简介 · 〇二 我的博客 · 〇三 收藏译文）
├── rss/index.html                # 人类友好 RSS 订阅指引页（列表由 build.py 自动同步）
├── rss.xml                       # 纯净 RSS 2.0 XML（完全由 build.py 自动生成）
├── 404.html                      # 统一美学 404 页
├── context_meta.html             # 旧链接兼容跳转 -> posts/context-meta/
├── posts/<slug>/index.html       # 原创博客
├── translations/<slug>/          # 收藏译文（index.html + assets/ 本地素材）
├── css/                          # settings.css · krkis.css · post.css · home.css · theorems.css
├── js/site.js                    # 日夜切换、十瓣圆印、进度条、自动目录、§ 锚点、代码/RSS 复制
├── fonts/                        # 本地子集化 Huiwen-ZhengKai-subset.woff2 + IBM Plex Mono
├── vendor/katex/                 # 本地自托管 KaTeX 0.16.11（含全部 WOFF2 数学字体）
├── templates/                    # original.html / translation.html 标准脚手架模板
├── scripts/
│   ├── new_entry.py              # 一键脚手架：创建文章页面并登记到 site.json
│   ├── build.py                  # 一键构建：同步首页与 /rss/ 列表、生成 rss.xml、全站重切汇文正楷
│   └── verify.py                 # 一键验收：静态校验 + 漂移检测 + 字体覆盖 + 无头浏览器实测
└── .github/workflows/verify.yml  # Push / PR 自动运行的 CI 质量门禁
```

---

## 二、六条不可违背的铁律（Hard Invariants）

1. **零外部 CDN 依赖**：页面不得引用 `cdn.jsdelivr.net`、`unpkg.com`、`cdnjs.cloudflare.com`、`fonts.googleapis.com` 等外部静态资源。字体、KaTeX、文章图片/SVG/视频必须全部随仓库本地自托管（防止 Cloudflare 拦截与国内网络失效）。
2. **`site.json` 是列表与 RSS 的唯一真相源**：**绝不手改** `index.html`、`rss/index.html` 中 `<!-- AUTO:*:START/END -->` 区块，也**绝不手改** `rss.xml`。只编辑 `site.json`，然后执行 `python3 scripts/build.py`。
3. **文字变动必重切汇文正楷**：全站中文统一使用本地子集化 `fonts/Huiwen-ZhengKai-subset.woff2`。每次新增或修改中文正文后，必须运行 `python3 scripts/build.py`（脚本会自动将原版 `汇文正楷.ttf` 缓存至 `.cache/` 并按全站最新字符集重切 WOFF2；`.cache/` 已 gitignore，**绝不提交 14 MB 原版 TTF**）。
4. **译文必挂完整原作者标注且素材本地化**：
   - `site.json` 中每条 `translation` 必须填齐 `originalTitle`、`originalAuthor`、`originalUrl`、`originalDate`；
   - 页面顶部必须保留 `.Aside.translation-notice` 标注框，页脚保留原作者版权与英文原文直链；
   - 原文所有图片、SVG、视频必须下载至 `translations/<slug>/assets/`，严禁盗链；
   - 原文中指向原站的相对路径（如 `/posts/xxx`）必须改写为指向原站域名的绝对链接。
5. **美学与版面纪律（松绿书卷核心 × `Mei_me_dan`）**：
   - 保持清雅松绿（`--color-accent`）、温白宣纸（日间 `#fdfdfd`）/ 深灯曜石（夜间 `#161513`）、`40rem` 书版宽；
   - 坚持**去方框化**（不堆砌边框卡片墙），章间用 `.fishtail-divider` 黄金双三角鱼尾分隔；
   - 英文书名/论文名/原题用 `<em lang="en">...</em>`（避免中文楷体高亮底纹或双斜体）；中文重点词用 `<em>...</em>`；
   - 严禁使用 `/css/...` 这类根绝对路径（GitHub Pages 部署在 `/dendenpages/` 子路径下），文章页统一用相对路径 `../../css/...`。
6. **发布前必须通过验收门禁**：每次 `git push` 前必须依次执行 `python3 scripts/build.py` 与 `python3 scripts/verify.py`（本机有 Chrome 与 Node 时优先运行 `python3 scripts/verify.py --browser`），确保全部零报错通过。

---

## 三、标准作业剧本（Playbooks）

### 剧本 A：发布一篇原创博客

```bash
# 1. 用脚手架生成页面并自动登记到 site.json
python3 scripts/new_entry.py original <slug> \
  --title "文章主标题" \
  --subtitle "可选副标题" \
  --summary "一句话简介，用于首页列表与 RSS 摘要。" \
  --tags "主题一 · 主题二" \
  --read-time "约 10 分钟阅读" \
  --date YYYY-MM-DD \
  [--math]   # 如含数学公式，加上 --math 自动挂载本地 KaTeX
```

2. 编辑 `posts/<slug>/index.html` 中 `<article class="post">` 内的正文：
   - 所有章节标题 `<h2>` / `<h3>` / `<h4>` 必须带英文语义 `id`（`js/site.js` 会自动生成折叠目录和 `§` 锚点自链）；
   - 定义、公理、定理、引理、推论、设计法则、证明请使用第四节中的 `theorems.css` 语义类。
3. 构建与验收：

```bash
python3 scripts/build.py
python3 scripts/verify.py --browser
```

4. 提交并推送至 `main`，等待约 30 秒后检查 `https://shangguan2613.github.io/dendenpages/posts/<slug>/` 返回 HTTP 200。

---

### 剧本 B：抓取并翻译一篇外部文章

1. 先用 `curl` 抓取目标网页 HTML，盘点全部资源（`<img>`、`<object data="*.svg">`、`<video>`、公式渲染器类型、内联样式、相对站内链接、脚注）。
2. 生成译文脚手架（会自动创建 `translations/<slug>/assets/` 与标注框，并登记到 `site.json`）：

```bash
python3 scripts/new_entry.py translation <slug> \
  --title "中文译题" \
  --orig-title "Original English Title" \
  --orig-author "Original Author Name" \
  --orig-author-url "https://author.example.com/about" \
  --orig-url "https://author.example.com/posts/original-slug/" \
  --orig-date YYYY-MM-DD \
  --summary "一句话中文摘要（用于首页与 RSS）。" \
  --tags "领域 · 关键词" \
  --read-time "约 15 分钟阅读" \
  [--math]
```

3. 下载原文所有图片、SVG、WebM/MP4 至 `translations/<slug>/assets/`；若原文是可交互 SVG（如 dvisvgm / TikZ 生成带 `<animate>` 的 SVG），沿用 `<object data="assets/xxx.svg" type="image/svg+xml">` 以保留交互，且不要破坏原矢量字体。
4. 完整、忠实、信达雅地翻译全部正文、小标题、图注、表格、代码注释与脚注：
   - 保持数学符号与代码标识符原貌；
   - 公式内的自然语言标注（如 `\text{where}`, `\text{and}`, `\text{already solved}`）可译为中文 `\text{其中}`、`\text{且}`、`\text{已求解}`（CSS 已配置 `KaTeX_Main` → `Huiwen-ZhengKai` 自动衔接）；
   - 原文非标准 LaTeX 宏（如 `\argmin`）统一注册在 `<script>` 的 `macros` 对象中；
   - 原站相对链接（如 `/posts/other`）全部补全为原站绝对 URL。
5. 运行构建与全链路验收：

```bash
python3 scripts/build.py
python3 scripts/verify.py --browser
```

6. 提交并推送至 `main`，验证线上页面与全部 `assets/*` 返回 HTTP 200。

---

### 剧本 C：导入 Notion 导出的 HTML 原创文章

1. 先按剧本 A 运行 `scripts/new_entry.py original <slug> ...`。
2. 清洗 Notion 导出 HTML 时必须做以下 5 步：
   - 剥离 Notion 整个 `<style>` 块与 `<div style="display:contents">` 包装层；
   - 合并 Notion 拆碎的相邻 `<ul class="bulleted-list">` / `<ol class="numbered-list">` 为规范单个 `<ul>` / `<ol>`；
   - 把混在中文里的直引号 `"..."` 转为中文弯引号 `“...”`；
   - 把表格包在 `<div class="table-wrap"><table>...</table></div>` 中以保证移动端横向可滚动不溢出；
   - 把 Notion 的 emoji callout 块（`💡`、`🔟` 等）改写为 `.Definition` / `.Axiom` / `.Corollary` / `.Law` 语义区块。
3. 运行 `python3 scripts/build.py` 与 `python3 scripts/verify.py --browser`。

---

### 剧本 D：修改个人简介、配色或组件样式

- 修改个人简介：编辑 `index.html` 中 `#about` 区块（注意同步更新 `site.json` 的 `description` 以保持 RSS 简介一致）。
- 修改全局配色 / 字号 / 动效令牌：编辑 `css/settings.css`（务必同时维护 `:root` 日间与 `[data-theme="dark"]` 夜间两套令牌）。
- 修改完务必运行 `python3 scripts/build.py`（若新增了汉字）与 `python3 scripts/verify.py --browser`。

---

### 剧本 E：迁移、隐藏或下线文章

- **隐藏但不删文件**：在 `site.json` 对应条目加 `"hidden": true`，运行 `python3 scripts/build.py`，该条目即自动从首页、`rss/index.html` 与 `rss.xml` 移除。
- **修改文章 URL**：不要直接删旧路径；参考根目录 `context_meta.html`，在旧路径留一个 `<meta http-equiv="refresh">` + `<link rel="canonical">` 跳转页，保证外部已分享链接永不 404。

---

## 四、语义组件速查（`css/theorems.css` 与 `css/krkis.css`）

| 场景 | HTML 写法 | 渲染效果 |
| :--- | :--- | :--- |
| 定义 | `<div class="Definition" data-title="标题"><p>...</p></div>` | 翠绿左竖线 +「定义 · 标题」 |
| 公理 | `<div class="Axiom" data-title="标题"><p>...</p></div>` | 松绿左竖线 +「公理 · 标题」 |
| 定理 | `<div class="Theorem" data-title="标题"><p>...</p></div>` | 青绿左竖线 +「定理（标题）」 |
| 引理 | `<div class="Lemma" data-title="标题"><p>...</p></div>` | 琥珀左竖线 +「引理（标题）」 |
| 推论 | `<div class="Corollary" data-title="第一条推论"><p>...</p></div>` | 浅松绿底 + 绿竖线提示块 |
| 设计法则 | `<div class="Law" data-code="L1" data-title="法则标题"><p>...</p></div>` | 3px 松绿竖线 + 编号标题 |
| 证明 | `<div class="Proof"><p>...</p></div>` | 开头自动加「证明：」，末尾右对齐 QED 方框 `◻` |
| 译注 / 旁白 | `<div class="Aside translation-notice"><p>...</p></div>` | 松绿左竖线 + 柔绿底译注框 |
| 黄金鱼尾分隔 | `<div class="fishtail-divider" aria-hidden="true">...</div>` | 古籍双三角鱼尾居中分隔线 |
| 行内 / 行间公式 | `<span class="math inline">...</span>` / `<span class="math display">...</span>` | 本地 KaTeX 渲染，中文 `\text{}` 自动用汇文正楷 |

---

## 五、发布与排障备忘

- **本地预览**：`python3 -m http.server 8000` 后访问 `http://127.0.0.1:8000/`。
- **字体工具依赖**：`scripts/build.py` 的字体子集化依赖 `pyftsubset`（`pip install fonttools brotli`；脚本会自动探测 `PATH`、`/opt/anaconda3/bin`、`/opt/homebrew/bin`）。若某环境暂未安装 `fonttools` 且未引入新汉字，可先运行 `python3 scripts/build.py --no-font` 并用 `scripts/verify.py` 校验是否缺字。
- **推送与 CI**：推送 `main` 后，GitHub Actions（`.github/workflows/verify.yml`）会自动跑一次 `python3 scripts/verify.py` 静态验收，同时 GitHub Pages 会在约 20–40 秒内发布新版本。
- **代理排障**：若本机全局 `~/.gitconfig` 配有失效代理导致 `git push` 报 `Failed to connect to 127.0.0.1`，可在单次推送时临时覆写：`git -c http.https://github.com.proxy= push origin main`（不要修改用户全局 `~/.gitconfig`）。
