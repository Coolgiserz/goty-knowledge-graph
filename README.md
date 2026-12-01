# 年度最佳游戏知识图谱（GOTY Knowledge Graph）

探索 **2006–2025** 年的年度最佳游戏、提名作品与开发商代表作。你可以在网页上按年份、工作室或类型浏览图谱，也可以把数据导入 Neo4j，用 Cypher 查询作品之间的关系。

[知识图谱](https://weirdgiser.site/goty-knowledge-graph/) · [年度对决](https://weirdgiser.site/goty-knowledge-graph/versus.html) · [洞察图表](https://weirdgiser.site/goty-knowledge-graph/insights.html)

![2006–2025 年度最佳游戏知识图谱截图](docs/images/goty-2006-2026.png)

## 可以探索什么

- **知识图谱**支持关键词搜索、年份／工作室／类型筛选，以及图谱与表格切换。点击节点即可查看玩法、评分、奖项和开发商其他作品。
- **年度对决**收录历届完整提名名单，共 107 个提名席位、87 部未夺冠作品。页面比较工作室的提名次数、夺冠转化率和同厂牌竞争情况。
- **洞察图表**展示离线分析结果，包括 GOTY 区分度因子、类型偏好、时代热点、开发商风格和 PCA 聚类。
- **数据探索**提供可调参的分析和交互式图查询。打开 `/explore/` 可查看默认分析，或通过「自定义探索」运行自己的参数组合。

奖项数据来自 Spike VGA／VGX（2006–2013）和 The Game Awards（2014–2025）。游戏元数据根据公开资料整理。

## 📊 数据规模

| 维度 | 数量 |
|------|------|
| 年度最佳游戏（GOTY） | 20 |
| 游戏节点（含开发商其他作品） | 107 |
| 开发商 | 15 |
| 游戏类型（15 顶层原子类别 + 子类型，含层级） | 47 |
| 年度大奖节点 | 20 |
| 关系（边） | 308 |

---

## 快速开始

本地启动后访问 `http://localhost:8080`。用 `PORT=8081` 可更换端口。

| 想做什么 | 命令 |
| --- | --- |
| 浏览静态图谱、年度对决和洞察图表 | `make serve-static`（需要 Python 3） |
| 启动只读洞察模式 | `make insight` |
| 启动 FastAPI，并在 `/explore/` 调参探索 | `make serve` |
| 用 Docker 运行网站并启用探索 | `make run EXPLORATION=true` |
| 用 Docker Compose 启动网站 | `make up` |

静态图谱的数据已内联，也可以直接打开 `site/index.html`。GitHub Pages 提供三个静态页面，参数化探索由 FastAPI 提供。使用 Python 后端时，先安装 uv 并运行 `uv sync --frozen`。

### 导入 Neo4j

默认图后端是 NetworkX。运行 `make neo4j` 可启动本地 Neo4j 并导入数据，浏览器入口为 `http://localhost:7474`。如需让网站使用 Neo4j，在 `.env` 中设置 `GOTY_GRAPH_BACKEND=neo4j`，再执行 `docker-compose --profile neo4j up -d --build`。导入服务会等待 Neo4j 健康检查通过。

已有自托管 Neo4j 时，把 `data/csv/` 中的文件放入实例的 `import` 目录，再执行 `cypher-shell -u <user> -f scripts/init.cypher`。导入步骤与示例查询见 [Neo4j 导入教程](docs/neo4j_tutorial.md)。

## 🌐 数据探索与图谱浏览

探索相关前端功能（参数化探索板块、交互式图谱浏览器、只读图查询接口）的使用说明集中在 **[docs/EXPLORATION.md](docs/EXPLORATION.md)**，包括：

- **参数化探索板块**：社区发现、开发商风格相似、GOTY 品味网络、聚类、时代热点等，可在线调参、实时计算可视化。
- **交互式图谱浏览器**：种子渲染、多跳展开、社区分析（5 种算法 + 同类投影）、网络影响力、最短路径。
- **只读图查询接口** `/api/graph/*`：搜索、节点详情、多跳遍历、最短路径、社区发现、中心性排行榜。

默认 networkx（内存）即完整可用；切换到 Neo4j 后底层查询换 Cypher，接口与响应结构不变。

---

## 🧠 数据挖掘报告

`analysis/` 下是一套可插拔的图数据挖掘流水线（社区发现 / 工作室风格 / GOTY 特征 / 品味网络 / 时代热点等），人读结论见 **[docs/INSIGHTS.md](docs/INSIGHTS.md)**，流水线用法与产物说明见 **[docs/ML_PIPELINE.md](docs/ML_PIPELINE.md)**。

---

## 🔐 安全、认证与运维

对外提供 demo 时的防护（限流 / 黑名单 / UA 拦截 / 异常判定 / 请求审计 / 访问统计）与用户认证体系（注册登录、会话、免登录调试开关、凭据安全）的设计与配置，集中在：

- **[docs/SECURITY.md](docs/SECURITY.md)** — 防护设计、审计、访问控制、认证体系。
- **[docs/CONFIGURATION.md](docs/CONFIGURATION.md)** — 全部 `GOTY_*` 环境变量参考。
- **[docs/DEPLOYMENT.md](docs/DEPLOYMENT.md)** — 部署方式（GitHub Pages 静态站 / 完整站点）、免登录模式、样式构建链。
- **[SECURITY_REPORT.md](SECURITY_REPORT.md)** — 独立漏洞报告（审查结论与残余风险）。

> 部署硬性要求：账号体系依赖 **HTTPS（TLS）** 承载，凭据仅在 TLS 加密通道内传输；生产请把 `GOTY_SESSION_COOKIE_SECURE=true`。

---

## 📁 目录结构（概览）

```
.
├── README.md / LICENSE / Makefile / pyproject.toml / Dockerfile / docker-compose.yml
├── src/                    # 合并原始数据 → 数据集（CSV + graph.json）+ 生成网站
├── data/                   # raw/（原始研究数据）、csv/、neo4j/、graph.json
├── site/                   # index.html（原静态图谱站点，数据内联）+ explorer-graph/（探索 SPA）
├── site/src/               # 样式源（Tailwind 入口，改后需构建）；产物在 site/assets/ 并已提交
├── vendor/                 # 第三方库（vis-network.min.js）
├── scripts/                # init.cypher、serve*.sh、neo4j_import.sh、audit_report.py
├── api/                    # 探索后端（FastAPI，应用工厂 + 路由拆分 + 依赖注入）
├── analysis/               # 可插拔数据挖掘流水线（ml/）
└── docs/                   # 文档（见下方索引）
```

完整后端结构与分层说明见 **[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)**。

---

## 🛠 技术栈

- **前端**：原静态站点用 [vis-network](https://github.com/visjs/vis-network)（力导向图，已本地化）；探索 SPA 为原生 ES Module，图表用纯 SVG 手绘渲染。样式用 Tailwind v4 构建（`site/src/` → `site/assets/`）——**产物已随仓库提交，因此部署与运行时仍零 Node 依赖**；仅改动样式时才需要 `npm run build:css`（详见 [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)）。
- **后端**：FastAPI + uvicorn 探索 API；复用 `analysis/ml/` 计算模块（Strategy + Registry 可插拔架构）。
- **数据**：Python 3 合并脚本，输出 CSV（Neo4j 友好）+ JSON。
- **部署**：FastAPI 同源托管 / Docker / docker-compose。
- **图数据库**：Neo4j 5.26（Community，可选后端）。

---

## 📚 文档索引

| 文档 | 内容 |
|------|------|
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | 后端架构、探索 API 设计、双有效性、异步任务、认证分层、模块解耦 |
| [docs/EXPLORATION.md](docs/EXPLORATION.md) | 参数化探索板块、交互式图谱浏览器、只读图查询接口使用指南 |
| [docs/SECURITY.md](docs/SECURITY.md) | 防护设计、请求审计、访问控制、用户认证体系 |
| [docs/CONFIGURATION.md](docs/CONFIGURATION.md) | 全部 `GOTY_*` 环境变量参考 |
| [docs/EMAIL_VERIFICATION.md](docs/EMAIL_VERIFICATION.md) | 邮件验证功能（注册必填邮箱 + 验证前禁登录，已实现；含设计/原理/可行性） |
| [docs/neo4j_tutorial.md](docs/neo4j_tutorial.md) | Neo4j 导入教程（节点/关系模型、两种导入方式、示例查询） |
| [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) | 如何重新生成 / 扩展数据、修改构建流程 |
| [docs/INSIGHTS.md](docs/INSIGHTS.md) | 数据挖掘报告（奖项品味 / 工作室格局 / 评分门槛 / 研究课题） |
| [docs/ML_PIPELINE.md](docs/ML_PIPELINE.md) | 统计机器学习流水线结构与产物 |
| [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) | 部署指南：GitHub Pages 静态站 / 完整站点、免登录模式、前端样式构建链 |
| [SECURITY_REPORT.md](SECURITY_REPORT.md) | 独立漏洞报告 |

---

## 版本与发布

发布前更新 `pyproject.toml` 中的项目版本，并运行 `uv lock` 同步锁文件。每次推送到 `main` 都会触发 [CI](.github/workflows/ci.yml)。检查通过后，CI 为当前提交创建并推送 `v<版本号>` 标签。若标签已存在，CI 会保留原标签指向。标签生成后，可在 [GitHub Releases](https://github.com/Coolgiserz/goty-knowledge-graph/releases) 选用该标签发布。

## 📜 许可与数据归属

- 代码以 **MIT** 许可证开源（见 [LICENSE](LICENSE)）。
- 游戏元数据为基于公开资料的二次整理，**仅供学习研究**；游戏名称、商标、美术资产归各自权利人所有。如发现数据有误或需补充，欢迎提交 Issue / Pull Request。
