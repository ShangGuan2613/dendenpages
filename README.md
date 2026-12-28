# dendenpages

个人知识备忘与书斋 — **[https://shangguan2613.github.io/dendenpages/](https://shangguan2613.github.io/dendenpages/)**

- **X (Twitter)**：[@zhujiwoo](https://x.com/zhujiwoo)
- **RSS 订阅指引**：[https://shangguan2613.github.io/dendenpages/rss/](https://shangguan2613.github.io/dendenpages/rss/)
- **RSS 2.0 订阅源**：[`https://shangguan2613.github.io/dendenpages/rss.xml`](https://shangguan2613.github.io/dendenpages/rss.xml)
- **AI Agent 自治维护协议**：[**`AGENTS.md`**](./AGENTS.md)（任何编码 Agent 拿到本仓库按此协议即可端到端发文、翻译、更新订阅、重切字体与验收发布）

## 站点结构

首页分为三大无框书卷板块：

1. **〇一 · 个人简介**：站点简介、X（`@zhujiwoo`）、GitHub 与一键复制 RSS 订阅链接。
2. **〇二 · 我的博客**：原创思考与笔记（如 [《Context 与注意力：一种理解世界的元方法》](posts/context-meta/)）。
3. **〇三 · 收藏译文**：精选他山之石的中文译本（如 [《动态规划的故事》](translations/dynamic-programming/)，译自 Iago Leal de Freitas 原作 *A Tale of Dynamic Programming*）。

## 美学与工程特性

- **字格与版心**：全站正文与标题采用开源免费商用的「汇文正楷」（`Huiwen-ZhengKai`，按全站字符子集化为本地 WOFF2），代码采用本地自托管 `IBM Plex Mono`，公式采用本地自托管 `KaTeX 0.16.11`，**零外部 CDN 依赖**。
- **书卷美学融汇**：以清雅松绿学术长文排版（致敬 Iago Leal de Freitas `krkis.css` / `theorems.css`）为视觉核心，融入 [Mei_me_dan](https://github.com/ShangGuan2613/Mei_me_dan) 的去方框化秩序、十瓣松绿圆印、黄金双三角鱼尾分隔、单光源微光、纸折阻尼动效与日/夜双主题护眼模式。
- **长文阅读体验**：阅读进度发丝线、可折叠自动目录、`§` 章节自链、代码块一键复制、回到顶部墨钮及干净的打印样式。

## 快速维护命令（人机通用）

```bash
# 1. 创建新原创博客（或 new_entry.py translation <slug> ... 创建译文）
python3 scripts/new_entry.py original <slug> \
  --title "文章标题" \
  --summary "一句话简介" \
  --tags "思考 · 笔记"

# 2. 同步首页列表、/rss/ 页面、rss.xml，并自动重切全站汇文正楷 WOFF2
python3 scripts/build.py

# 3. 自动化验收（静态 + 漂移 + 断链 + 版权标注 + 字体覆盖 + 无头浏览器实测）
python3 scripts/verify.py --browser
```

完整作业流程与规范见 [`AGENTS.md`](./AGENTS.md)。

## 版权与致谢

- 原创文章版权归本站作者所有。
- 《动态规划的故事》译自 [Iago Leal de Freitas](https://iagoleal.com/about/) 原文 [*A Tale of Dynamic Programming*](https://iagoleal.com/posts/dynamic-programming/)（源码：[iagoleal/iagoleal.github.io](https://github.com/iagoleal/iagoleal.github.io)），原文、图示与动画版权均归原作者所有。
- 汇文正楷字体（Copyright © 2022 TerryWang）为开源免费商用字体；公式渲染由 [KaTeX](https://katex.org/)（MIT）提供；等宽字体采用 IBM Plex Mono（OFL）。
