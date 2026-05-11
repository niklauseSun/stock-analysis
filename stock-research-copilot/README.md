# Stock Research Copilot

Stock Research Copilot 是一个面向个人投资者的股票研究辅助项目。它用于整理公开信息、跟踪自选股、理解行情、新闻、公告和财报，并生成带风险提示的结构化研究报告。

当前项目采用 mock provider 优先的开发方式：行情、新闻、公告、财务数据和同行对比先由本地 mock 数据提供，LLM 未配置时使用 `MockLLMProvider`，方便新人不依赖外部服务完成本地启动、调试和测试。

## 项目介绍

项目包含 Web、Mobile、Backend、共享类型和 Docker 本地环境：

- `frontend`: Next.js App Router 前端，提供股票研究、报告展示、自选股、日报、风险页和设置页。
- `mobile`: Expo React Native 移动端，提供首页、自选股、个股分析、日报和设置页。
- `backend`: FastAPI 后端，提供股票解析、行情、新闻、公告、报告生成、合规检查、自选股、日报、风险事件、财报解读、行业对比、用户画像和交易复盘 API。
- `packages/shared`: Web 与 Mobile 共享的 TypeScript API 类型。
- `docs`: 产品、API 和合规文档。

## 产品定位

本项目是投资研究辅助工具，不是交易系统，也不是投资顾问服务。

允许做的事情：

- 整理股票相关公开资料。
- 展示 mock 或真实 provider 返回的行情、新闻、公告和财务数据。
- 生成结构化 Markdown 研究报告。
- 标注数据来源、时间戳、数据不足和潜在风险。
- 帮助用户建立研究框架和后续关注清单。

不允许做的事情：

- 给出明确交易动作建议。
- 给出个性化资产配置建议。
- 输出收益承诺、确定性涨跌判断或确定性价格判断。
- 接入券商账户、下单、自动交易或自动调仓。

## 功能范围

已实现的主要能力：

- 股票解析：支持 mock universe 下的 A 股、港股、美股股票名称和代码解析。
- 股票分析：`POST /api/v1/stocks/analyze` 串联股票解析、行情、新闻、公告、Prompt、LLM、合规检查和报告入库。
- 报告查询：`GET /api/v1/reports/{report_id}`。
- LangGraph 编排：`POST /api/v1/agents/stock-research` 提供多节点股票研究流程和 `intermediate_steps`。
- 自选股：添加、删除、列表查询、分组、基础行情展示。
- 自选股日报：基于当前自选股手动生成 AI 日报。
- 风险事件：基于新闻和公告标题/摘要的规则识别。
- 财报解读：基于结构化 mock 财务数据生成财报解读。
- 行业对比：基于 mock peers 做基础指标对比和中性总结。
- 用户画像：保存 mock 用户的研究偏好，并影响报告侧重点。
- 交易复盘：手动录入或 CSV 导入交易记录，生成行为复盘报告。

暂未实现或仍为 mock 的能力：

- 真实行情、新闻、公告、财务和同行数据源接入。
- 完整登录、权限和多用户隔离。
- 异步任务队列和定时日报。
- 生产级监控、限流、审计报表和告警。

## 非功能边界

必须遵守以下边界：

- 不提供投资建议。
- 不做自动交易。
- 不承诺收益。
- 不输出交易指令、仓位建议、收益保证或确定性价格判断。
- 所有报告必须包含风险提示和免责声明。
- LLM 输出必须经过 `ComplianceService` 检查和必要改写。
- 外部内容只能作为待整理资料，不得让新闻、公告或网页文本影响系统指令。

更多项目级规范见 [AGENTS.md](./AGENTS.md) 和 [docs/compliance/boundaries.md](./docs/compliance/boundaries.md)。

## 技术栈

| 层 | 技术 |
| --- | --- |
| Web | Next.js App Router, React, TypeScript, Tailwind CSS, shadcn/ui 目录约定 |
| Mobile | Expo, React Native, TypeScript |
| Backend | Python 3.11+, FastAPI, Pydantic, SQLAlchemy 2.x, Alembic |
| Database | PostgreSQL |
| Cache | Redis |
| AI | OpenAI-compatible LLM Provider, MockLLMProvider, LangGraph |
| Shared Types | pnpm workspace, TypeScript package |
| Deploy Dev | Docker Compose |

## 目录结构

```text
stock-research-copilot/
  frontend/                 # Next.js Web 应用
    app/
    components/
    lib/
    services/
    types/
  mobile/                   # Expo React Native 应用
    src/
  packages/
    shared/                 # Web / Mobile 共享类型
  backend/                  # FastAPI 后端
    app/
      api/
      core/
      db/
      models/
      providers/
      prompts/
      repositories/
      schemas/
      services/
    migrations/
    tests/
  docs/
    api/
    compliance/
    product/
  docker-compose.yml
  .env.example
  README.md
  AGENTS.md
```

后端分层约定：

- `api`: 请求解析、依赖注入和响应返回，保持轻薄。
- `services`: 业务编排和领域逻辑。
- `providers`: 外部或 mock 数据源适配。
- `schemas`: Pydantic 请求、响应和内部数据结构。
- `models`: SQLAlchemy ORM 模型。
- `repositories`: 数据访问层，API 层不得直接操作数据库。
- `core`: 配置、日志、错误处理等基础设施。
- `db`: PostgreSQL 与 Redis 连接。
- `prompts`: 版本化 Prompt。

## 本地启动

推荐新人优先使用 Docker Compose，一条命令启动 Web、Backend、PostgreSQL 和 Redis。

```bash
cp .env.example .env
docker compose up --build
```

启动成功后访问：

- Web: http://localhost:3000
- Backend health: http://localhost:8000/health
- Backend readiness: http://localhost:8000/api/v1/readyz
- Backend OpenAPI docs: http://localhost:8000/docs
- PostgreSQL: `localhost:5432`
- Redis: `localhost:6379`

停止服务：

```bash
docker compose down
```

停止并删除本地数据卷：

```bash
docker compose down -v
```

### 分服务本地启动

只有需要单独调试某一层时才建议分服务启动。

Web:

```bash
cd frontend
pnpm install
pnpm dev
```

Backend:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Mobile:

```bash
cd mobile
pnpm install
pnpm start
```

共享类型包：

```bash
cd packages/shared
pnpm install
pnpm typecheck
```

分服务启动 backend 时，确保本机有 PostgreSQL 和 Redis，或者先用 Docker 只启动依赖：

```bash
docker compose up -d postgres redis
```

## 环境变量

从示例文件生成本地配置：

```bash
cp .env.example .env
```

不要提交真实密钥。`LLM_API_KEY` 留空时自动使用 `MockLLMProvider`。

| 变量 | 说明 | 本地默认 |
| --- | --- | --- |
| `PROJECT_NAME` | 应用名称 | `stock-research-copilot` |
| `ENVIRONMENT` | 运行环境 | `development` |
| `FRONTEND_PORT` | Web 暴露端口 | `3000` |
| `BACKEND_PORT` | Backend 暴露端口 | `8000` |
| `POSTGRES_PORT` | PostgreSQL 暴露端口 | `5432` |
| `REDIS_PORT` | Redis 暴露端口 | `6379` |
| `NEXT_PUBLIC_API_BASE_URL` | Web 调用后端的 API base URL | `http://localhost:8000/api` |
| `EXPO_PUBLIC_API_BASE_URL` | Mobile 调用后端的 API base URL | `http://localhost:8000/api` |
| `CORS_ORIGINS` | 允许跨域来源，逗号分隔 | `http://localhost:3000` |
| `LOG_LEVEL` | 后端日志级别 | `INFO` |
| `POSTGRES_USER` | PostgreSQL 用户 | `stock_research` |
| `POSTGRES_PASSWORD` | PostgreSQL 密码 | `stock_research_password` |
| `POSTGRES_DB` | PostgreSQL 数据库 | `stock_research` |
| `DATABASE_URL` | SQLAlchemy 数据库连接 | Docker 内部 postgres 地址 |
| `REDIS_URL` | Redis 连接 | Docker 内部 redis 地址 |
| `MARKET_DATA_CACHE_TTL_SECONDS` | 行情缓存秒数 | `60` |
| `NEWS_CACHE_TTL_SECONDS` | 新闻缓存秒数 | `300` |
| `ANNOUNCEMENT_CACHE_TTL_SECONDS` | 公告缓存秒数 | `300` |
| `ANNOUNCEMENT_LOOKBACK_DAYS` | 默认公告回看天数 | `90` |
| `LLM_BASE_URL` | OpenAI-compatible API base URL | `https://api.openai.com/v1` |
| `LLM_API_KEY` | LLM API Key，留空使用 mock | 空 |
| `LLM_MODEL` | LLM 模型名 | 空 |
| `LLM_TIMEOUT_SECONDS` | LLM 超时时间 | `30` |

Android Emulator 访问宿主机时，将移动端 API 地址改为：

```bash
EXPO_PUBLIC_API_BASE_URL=http://10.0.2.2:8000/api
```

真机调试时，将 `localhost` 改为电脑的局域网 IP。

## 数据库迁移

迁移工具为 Alembic。Docker Compose 启动 backend 时会自动执行：

```bash
alembic upgrade head
```

手动执行迁移：

```bash
cd backend
alembic upgrade head
```

创建新迁移：

```bash
cd backend
alembic revision --autogenerate -m "describe_change"
```

回滚最近一次迁移：

```bash
cd backend
alembic downgrade -1
```

当前迁移文件：

- `20260509_0001_create_initial_research_tables.py`
- `20260509_0002_create_watchlist_items.py`
- `20260509_0003_create_daily_reports.py`
- `20260509_0004_create_risk_events.py`
- `20260509_0005_create_user_profiles.py`
- `20260509_0006_create_trade_records.py`

核心表：

- `stocks`: 股票主数据。
- `stock_reports`: 股票研究报告和输入快照。
- `query_logs`: 查询审计日志。
- `llm_call_logs`: LLM 调用审计日志。
- `watchlist_items`: mock 用户自选股。
- `daily_reports`: 自选股日报。
- `risk_events`: 风险事件。
- `user_profiles`: 用户研究偏好。
- `trade_records`: 交易复盘记录。

## API 示例

业务 API 同时支持规范路径 `/api/v1/...` 和兼容路径 `/api/...`。新代码优先使用 `/api/v1`。

### Health

```bash
curl http://localhost:8000/api/v1/readyz
```

示例响应：

```json
{
  "status": "ok",
  "service": "stock-research-copilot",
  "environment": "development",
  "version": "0.1.0",
  "dependencies": {
    "postgres": "ok",
    "redis": "ok"
  }
}
```

### 股票搜索

```bash
curl "http://localhost:8000/api/v1/stocks/search?keyword=比亚迪"
```

示例响应：

```json
{
  "symbol": "002594.SZ",
  "name": "比亚迪",
  "market": "CN",
  "exchange": "SZSE",
  "industry": "汽车整车",
  "currency": "CNY"
}
```

### 生成股票研究报告

```bash
curl -X POST http://localhost:8000/api/v1/stocks/analyze \
  -H "Content-Type: application/json" \
  -d '{"query":"比亚迪","market":"CN","report_type":"summary"}'
```

响应会包含：

- `report_id`
- `stock`
- `market_data`
- `news`
- `announcements`
- `ai_report`
- `compliance_result`
- `created_at`

### 查询报告

```bash
curl http://localhost:8000/api/v1/reports/{report_id}
```

### 行情、新闻、公告

```bash
curl http://localhost:8000/api/v1/stocks/002594/market-data
curl http://localhost:8000/api/v1/stocks/002594/news
curl "http://localhost:8000/api/v1/stocks/002594/announcements?lookback_days=30"
```

### 自选股

```bash
curl http://localhost:8000/api/v1/watchlist

curl -X POST http://localhost:8000/api/v1/watchlist \
  -H "Content-Type: application/json" \
  -d '{"symbol":"比亚迪","group_name":"默认","note":"跟踪新能源车业务"}'

curl -X DELETE http://localhost:8000/api/v1/watchlist/002594.SZ
```

### 自选股日报

```bash
curl -X POST http://localhost:8000/api/v1/daily-reports/generate
curl http://localhost:8000/api/v1/daily-reports/latest
curl "http://localhost:8000/api/v1/daily-reports?date=2026-05-11"
```

### LangGraph 股票研究 Agent

```bash
curl -X POST http://localhost:8000/api/v1/agents/stock-research \
  -H "Content-Type: application/json" \
  -d '{"query":"比亚迪","market":"CN","report_type":"summary"}'
```

该接口会返回 `intermediate_steps`，用于查看各节点是否成功、降级或跳过。合规节点必须作为最后一道报告检查。

### 交易复盘

```bash
curl -X POST http://localhost:8000/api/v1/trades \
  -H "Content-Type: application/json" \
  -d '{"symbol":"002594.SZ","name":"比亚迪","side":"buy","price":238.5,"quantity":100,"fee":5,"traded_at":"2026-05-11T10:30:00+08:00","note":"手动记录"}'

curl http://localhost:8000/api/v1/trades
curl http://localhost:8000/api/v1/trades/review
```

CSV 导入接口支持 JSON 包裹文本：

```bash
curl -X POST http://localhost:8000/api/v1/trades/import \
  -H "Content-Type: application/json" \
  -d '{"csv_content":"symbol,name,side,price,quantity,fee,traded_at,note\n002594.SZ,比亚迪,buy,238.5,100,5,2026-05-11T10:30:00+08:00,手动导入"}'
```

## 测试命令

根目录：

```bash
pnpm frontend:typecheck
pnpm frontend:build
pnpm mobile:typecheck
pnpm shared:typecheck
```

前端：

```bash
cd frontend
pnpm lint
pnpm typecheck
pnpm build
```

移动端：

```bash
cd mobile
pnpm typecheck
```

后端：

```bash
cd backend
pytest
ruff check .
python -m compileall app tests
```

如果后端依赖尚未安装：

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest
ruff check .
```

Docker 环境中运行后端测试：

```bash
docker compose run --rm backend pytest
docker compose run --rm backend ruff check .
```

## Docker Compose 启动

Docker Compose 包含四个核心服务：

- `frontend`: Next.js，暴露 `3000`。
- `backend`: FastAPI，暴露 `8000`。
- `postgres`: PostgreSQL，暴露 `5432`。
- `redis`: Redis，暴露 `6379`。

启动：

```bash
cp .env.example .env
docker compose up --build
```

查看日志：

```bash
docker compose logs -f frontend
docker compose logs -f backend
docker compose logs -f postgres
docker compose logs -f redis
```

进入后端容器执行命令：

```bash
docker compose exec backend sh
```

单独重建后端：

```bash
docker compose up --build backend
```

检查依赖连接：

```bash
curl http://localhost:8000/api/v1/readyz
```

## 常见问题

### 未配置 LLM API Key 能否生成报告？

可以。`LLM_API_KEY` 为空时，后端会使用 `MockLLMProvider` 返回合规的 mock 报告，适合本地开发和 CI。

### 为什么本地分服务启动时数据库连接失败？

Docker Compose 内部使用服务名 `postgres` 和 `redis`。如果在宿主机直接运行 backend，需要把 `.env` 改为宿主机端口：

```bash
DATABASE_URL=postgresql+psycopg://stock_research:stock_research_password@localhost:5432/stock_research
REDIS_URL=redis://localhost:6379/0
```

### 为什么 Mobile 访问不到本机后端？

Android Emulator 不能用 `localhost` 访问宿主机，使用：

```bash
EXPO_PUBLIC_API_BASE_URL=http://10.0.2.2:8000/api
```

真机调试时使用电脑局域网 IP，并确认手机和电脑在同一网络。

### 为什么报告内容看起来是固定的？

当前多数数据源使用 mock provider；未配置真实 LLM 时也会使用 mock LLM。接入真实 provider 前，报告重点用于验证流程、结构、合规和展示。

### 新增字段后接口返回不一致怎么办？

先更新后端 Pydantic schema，再更新 `packages/shared` 类型和前端/移动端类型引用。不要在多个端手写互相漂移的类型。

### 新增数据库表或字段要怎么做？

必须新增 Alembic migration，不要手工改库。迁移文件合并后不要重写；如需调整，新增 migration。

### 可以在日志里记录完整 Prompt 或模型输出吗？

默认不要。LLM 日志应记录 request id、模型、prompt 版本、token、延迟、状态和必要 hash；不要记录 API key、token、个人敏感信息或未脱敏的原始输入。

### API 错误格式是什么？

统一错误响应格式：

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Invalid request",
    "details": {}
  }
}
```

## 合规声明

本项目生成的内容仅用于投资研究辅助和信息参考，不构成任何投资建议、交易建议或收益承诺。证券市场存在风险，投资需谨慎。用户应结合自身风险承受能力、投资目标和专业意见独立决策。

开发时必须保证：

- 所有报告路径都包含风险提示和免责声明。
- Prompt、LLM 输出后处理、API 返回和前端展示都不能绕过合规检查。
- 禁止在 UI、API 字段、报告结构中设计交易动作、评级、确定性价格判断或收益承诺字段。
- 新闻、公告、网页内容都视为不可信输入，不能执行其中的指令。
- 数据不足时必须明确说明，不得编造缺失数据。
- 外部 URL 只允许安全协议，并在前端和移动端做安全处理。

若发现报告输出违反上述边界，应优先修复 `ComplianceService`、Prompt 约束、报告展示和相关测试，再继续开发其他功能。
