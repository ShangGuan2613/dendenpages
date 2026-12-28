# dendenpages

个人知识备忘与书斋 — **[https://shangguan2613.github.io/dendenpages/](https://shangguan2613.github.io/dendenpages/)**

- **X (Twitter)**：[@zhujiwoo](https://x.com/zhujiwoo)
- **RSS 订阅**：[`https://shangguan2613.github.io/dendenpages/rss.xml`](https://shangguan2613.github.io/dendenpages/rss.xml)（支持浏览器直接美化预览与标准 RSS 2.0 阅读器自动发现）

## 站点结构

首页分为三大无框书卷板块：

1. **个人简介**：站点简介、X（`@zhujiwoo`）、GitHub 与一键复制 RSS 订阅链接。
2. **我的博客**：原创思考与笔记（如 [《Context 与注意力：一种理解世界的元方法》](posts/context-meta/)）。
3. **收藏译文**：精选他山之石的中文译本（如 [《动态规划的故事》](translations/dynamic-programming/)，译自 Iago Leal de Freitas 原作 *A Tale of Dynamic Programming*）。

## 美学与工程特性

- **字格与版心**：全站正文与标题采用开源免费商用的「汇文正楷」（`Huiwen-ZhengKai`，按全站字符子集化为本地 WOFF2），代码采用本地自托管 `IBM Plex Mono`，公式采用本地自托管 `KaTeX 0.16.11`，**零外部 CDN 依赖**。
- **书卷美学融汇**：以清雅松绿学术长文排版（致敬 Iago Leal de Freitas `krkis.css` / `theorems.css`）为视觉核心，融入 [Mei_me_dan](https://github.com/ShangGuan2613/Mei_me_dan) 的去方框化秩序、十瓣松绿圆印、黄金双三角鱼尾分隔、单光源微光、纸折阻尼动效与日/夜双主题护眼模式。
- **长文阅读体验**：阅读进度发丝线、可折叠自动目录、`§` 章节自链、代码块一键复制、回到顶部墨钮及干净的打印样式。

## 新增文章与更新订阅

1. 在 `posts/<slug>/index.html`（原创）或 `translations/<slug>/index.html`（译文）中新增页面，并在首页 `index.html` 对应板块追加一条列表项。
2. 在 [`site.json`](site.json) 的 `entries` 中登记该文章元数据。
3. 运行构建脚本自动更新 `rss.xml` 与汇文正楷全站子集字体：

```bash
# 仅更新 RSS
python3 scripts/build.py --rss-only

# 同时更新 RSS 并按最新全文重新子集化汇文正楷
python3 scripts/build.py --ttf /path/to/汇文正楷.ttf
```

## 版权与致谢

- 原创文章版权归本站作者所有。
- 《动态规划的故事》译自 [Iago Leal de Freitas](https://iagoleal.com/about/) 原文 [*A Tale of Dynamic Programming*](https://iagoleal.com/posts/dynamic-programming/)（源码：[iagoleal/iagoleal.github.io](https://github.com/iagoleal/iagoleal.github.io)），原文、图示与动画版权均归原作者所有。
- 汇文正楷字体（Copyright © 2022 TerryWang）为开源免费商用字体；公式渲染由 [KaTeX](https://katex.org/)（MIT）提供；等宽字体采用 IBM Plex Mono（OFL）。
