# GPUConnect — Project Walkthrough

A plain-English walkthrough of the entire GPUConnect project: why every technology is used, what each file does, the best order to read them, and how the pieces work together in real scenarios.

---

## 1. The Big Picture

GPUConnect has three parts talking to each other:

- **Frontend (`frontend/`)**: The dark "Midnight Gold" website where users sign up, browse available AI models, chat with LLMs, and check provider earnings.
- **Backend (`backend/`)**: The central brain that handles accounts, wallets, job routing, and real-time updates.
- **Agent (`agent/`)**: A small script/executable that GPU owners run on their own machine alongside Ollama so their GPU can accept jobs and earn credits.

---

## 2. Tech Stack & Why Each Tool Is There

| Layer | Technology | Why it's here |
| --- | --- | --- |
| **Web API** | Django 6.1 + Django REST Framework | Handles users, databases, permissions, JWT auth, and clean JSON APIs. |
| **Real-Time** | Django Channels + Daphne + Redis (optional) | Normal HTTP waits for a request/response; WebSockets let the backend push live tokens, balances, and job requests instantly in both directions. Daphne runs both HTTP and WebSockets in one server. |
| **Auth** | SimpleJWT + django-allauth | SimpleJWT issues stateless access/refresh tokens for the SPA; `allauth` handles Google/GitHub/Microsoft OAuth. |
| **Database** | PostgreSQL (Neon in prod) / SQLite (local) | Stores users, balances, nodes, chat sessions, jobs, and credit logs (`dj-database-url` switches cleanly via `DATABASE_URL`). |
| **Background Tasks** | Celery (optional matchmaking helper) | Defined for async node-matching fallback (`tasks.py`), though live job dispatch currently goes straight over Channels WebSockets. |
| **Python Tooling** | `uv` (`pyproject.toml`, `uv.lock`, `requirements.txt`) | Fast Python package manager; `uv.lock` pins exact dev/CI builds and `requirements.txt` supports Render/Docker/`pip-audit`. |
| **Frontend** | React 19 + TypeScript + Vite | Fast SPA with type safety (`npm run build` compiles to static files hosted on Vercel). |
| **Charts & Icons** | Recharts + Lucide React + Axios | Recharts renders earnings/job graphs; Lucide provides UI icons; Axios calls the Django REST API. |
| **GPU Runner** | Python + `aiohttp` + Ollama + PyInstaller | `aiohttp` keeps a persistent WebSocket to the backend and streams tokens from local Ollama (`localhost:11434`); PyInstaller bundles it into a `.exe` so Windows users don't need Python installed. |
| **CI/CD & Security** | GitHub Actions + Vercel + Render | Runs tests/linting (`test-and-quality.yml`), secret/vuln scans (`security-scan.yml`), and triggers deploys (`deploy.yml`). |

---

## 3. What Each File Contains & Why

### Root & Project Operations

- `README.md`, `INSTALLATION.md`, `RELEASES.md`: Project overview, detailed setup instructions, and release changelog.
- `Makefile` & `make.bat`: Shortcuts for building the agent binaries (`make agent`), running tests (`make test`), and linting (`make lint`) — `Makefile` for macOS/Linux, `make.bat` for Windows.
- `render.yaml` & `docker-compose.yml`: Cloud blueprint for Render (`daphne` web service) and local multi-container setup (Postgres, Redis, backend, Celery, frontend).
- `.github/workflows/` & `.github/actions/`: Three GitHub Actions pipelines — `test-and-quality.yml` (pytest + Vitest + Pylint + Radon), `security-scan.yml` (Gitleaks, pip-audit, npm audit, Bandit, Trivy), and `deploy.yml` (deploys to Vercel & Render after quality gates pass), sharing `setup-backend` and `setup-frontend` composite actions.
- `.gitleaks.toml`, `SECURITY.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `.agents/`: Security/repo policies and AI assistant rules.

### Backend (`backend/`)

#### Server Setup (`backend/config/` & root scripts)

- `manage.py`: Entrypoint for Django CLI commands (`migrate`, `runserver`, etc.), auto-loading `.env`.
- `config/settings.py`: Central config — DB (`ssl_require=not DEBUG`), `DJANGO_SECRET_KEY` prod guard, CORS/CSRF, DRF (`JWTAuthentication` + default `IsAuthenticated`), Channels layer (Redis with `socket_timeout=10` or in-memory), Celery, and `allauth` OAuth keys.
- `config/celery.py` & `config/__init__.py`: Configures and exports `celery_app` for background task workers.
- `config/urls.py`: Top-level HTTP router mapping `/api/core/`, `/api/computing/`, `/api/payments/`, `/accounts/`, and `/api/auth/oauth/callback/`.
- `config/asgi.py` & `config/wsgi.py`: `asgi.py` powers Daphne (splits HTTP to Django and WebSocket to Channels); `wsgi.py` is the standard WSGI fallback.
- `build.sh`, `Procfile`, `Dockerfile`, `.dockerignore`: Render build script (installs deps, collects static files, runs migrations, idempotent superuser setup, configures Django Site), start command, Python 3.12 container image, and build exclusions.
- `pyproject.toml`, `requirements.txt`, `uv.lock`, `pytest.ini`: Dependency manifests, Pylint/Bandit rules, and pytest configuration.

#### Users, Tokens & OAuth (`backend/core/`)

- `core/models.py`: Defines `User` (adds `role` and `wallet_balance` starting at `$100.00`) and `AgentToken` (generates `gpc_...` tokens and stores only their SHA-256 hash).
- `core/serializers.py`: Validates registration/passwords and serializes user profiles (keeping `wallet_balance` read-only).
- `core/views.py`: Registration, profile fetch/update, agent token create/list/revoke (max 5 active tokens), and `/health/` endpoint.
- `core/adapters.py` & `core/oauth_views.py`: Bridges Django session OAuth login into JWT tokens sent safely in the redirect URL `#fragment` back to React.
- `core/urls.py` & `core/oauth_urls.py`: URL routes for core views and JWT login/refresh.

#### Marketplace, Jobs & WebSockets (`backend/computing/`)

- `computing/models.py`: `Node` (connected provider machine, `gpu_info`, `is_active`, `last_heartbeat`), `ChatSession` (groups chat prompts), and `Job` (task status `PENDING`/`RUNNING`/`COMPLETED`/`FAILED`, `input_data`, `result`, `cost`, assigned node).
- `computing/views.py`: REST endpoints for submitting a job (deducts `$1.00` or `$1.05` streaming, assigns an active third-party `Node`, dispatches via WebSocket), listing/viewing jobs, managing chat sessions, and reading public network stats/models.
- `computing/consumers.py`: Two WebSocket servers — `GPUConsumer` (`/ws/computing/`, handles agent registration, keep-alive heartbeats, token validation, streaming chunks, and atomic job completion + provider payout) and `DashboardConsumer` (`/ws/dashboard/`, pushes live network stats, models, balances, and job updates to the React UI).
- `computing/routing.py` & `computing/urls.py`: WebSocket URL patterns and HTTP URL patterns.
- `computing/utils.py`: `get_provider_stats` aggregates earnings by day, jobs served, model breakdown, and transaction logs.
- `computing/serializers.py` & `computing/tasks.py`: Serializers and the Celery `find_node_for_job` helper.

#### Wallets & Credits (`backend/payments/`)

- `payments/models.py`: `Transaction` (deposit/withdrawal records) and `CreditLog` (immutable ledger entries for every credit change).
- `payments/services.py`: `CreditService` executes atomic wallet updates with database row locking (`select_for_update`).
- `payments/views.py`, `payments/serializers.py`, `payments/urls.py`: Wallet balance endpoint, deposit creation (strictly positive amounts), and HMAC-protected webhook stub.

### Frontend (`frontend/`)

- `index.html` & `src/main.tsx`: HTML shell and React mount point.
- `src/App.tsx`: App router (`/`, `/login`, `/register`, `/oauth/callback`, `/dashboard`), navigation bar, landing page hero, live model marketplace, and agent download section.
- `src/context/AuthContext.tsx`: Stores JWT in `localStorage`, attaches `Authorization: Bearer ...` to Axios, fetches `/api/core/profile/`, and auto-logs out on `401`.
- `src/context/DashboardContext.tsx`: Keeps a live WebSocket to `/ws/dashboard/`, distributes real-time stats, models, balances, provider analytics, and streaming `job_stream` chunks into React state.
- `src/pages/Dashboard.tsx`: Main app workspace with 5 tabs — **Overview**, **Playground** (chat UI + model picker + stream toggle), **Provider** (Agent token generator + Recharts analytics), **Wallet**, and **Network**.
- `src/pages/Login.tsx`, `src/pages/Register.tsx`, `src/pages/OAuthCallback.tsx`: Auth forms and OAuth hash-token receiver.
- `src/components/JobSubmitter.tsx`: Standalone job submission card component used in tests/alternate views.
- `src/index.css`, `src/App.css`, `src/pages/Dashboard.css`, `src/pages/Auth.css`: Midnight Gold dark theme styles and responsive layouts.
- `public/downloads/` & `vercel.json`: Hosts the downloadable Windows/Linux/macOS agent bundles and configures SPA routing on Vercel.
- `Dockerfile`, `.dockerignore`, `vite.config.ts`, `vitest.config.ts`, `eslint.config.js`, `package.json`, `src/test/`: Node 22 container image, build/test/lint tooling, and Vitest unit tests (including `OAuthCallback.test.tsx`, plus Gherkin feature specs in `tests/features/`).

### Agent (`agent/`)

- `agent/agent_ollama.py`: The entire GPU worker client — saves `gpc_...` token to `~/.gpuconnect/token`, checks local Ollama models (`/api/tags`), connects via WebSocket to `/ws/computing/`, streams/runs prompts via Ollama (`/api/generate`), and sends `job_stream` + `job_result` back.
- `agent/windows/build_agent.bat`, `agent/linux/install.sh`, `agent/macos/install.sh` (plus sibling build/uninstall scripts): Packaging and background-service installers (`systemd` on Linux, `LaunchAgent` on macOS, PyInstaller `.exe` on Windows).

---

## 4. Chronological Order to Read the Codebase

Read in this exact order to understand the system top-to-bottom without getting lost:

1. **Start at the map:** `backend/config/settings.py` → `backend/config/urls.py` → `backend/config/asgi.py` (see how HTTP + WebSockets enter the backend).
2. **Data models (the database nouns):** `core/models.py` → `computing/models.py` → `payments/models.py`.
3. **Auth & Tokens:** `core/views.py` → `core/oauth_views.py`.
4. **Core marketplace & real-time engine:** `computing/views.py` → `computing/consumers.py` → `computing/utils.py`.
5. **Wallet logic:** `payments/services.py` → `payments/views.py`.
6. **GPU Agent:** `agent/agent_ollama.py`.
7. **Frontend shell & state:** `frontend/src/App.tsx` → `AuthContext.tsx` → `DashboardContext.tsx`.
8. **Frontend pages:** `Login.tsx` & `OAuthCallback.tsx` → `Dashboard.tsx`.
9. **Deployment & CI:** `backend/build.sh`, `render.yaml`, `.github/workflows/`.

---

## 5. Example End-to-End Scenarios (Workflows)

### Scenario 1: A GPU Provider Joins the Network

1. **Generate Token:** User opens **Dashboard → Provider** (`Dashboard.tsx`), enters a label, and clicks **+ Generate Token**.
2. **Hash & Store:** `AgentTokenGenerateView` creates a `gpc_...` token, saves only its SHA-256 hash in PostgreSQL, and shows the raw token once.
3. **Agent Starts:** User runs the agent (`agent_ollama.py`) and pastes the token. The agent queries local Ollama (`http://localhost:11434/api/tags`) to discover installed models (e.g., `llama3.2:latest`).
4. **WebSocket Handshake:** The agent connects to `wss://gpu-connect-api.onrender.com/ws/computing/` and sends a `"register"` message with `node_id`, `auth_token`, and `gpu_info`.
5. **Live Broadcast:** `GPUConsumer._handle_register` validates the token, marks the `Node` active, joins channel group `node_<node_id>`, and broadcasts `stats_update` / `models_update` to `"dashboard_updates"` — the landing page Model Marketplace updates live.

### Scenario 2: A Consumer Runs a Streaming Prompt

1. **Submit Job:** Consumer picks `llama3.2:latest`, flips **Stream Response (+5%)** on, types a prompt in **Playground**, and hits **Send**.
2. **Assign & Charge:** `JobSubmissionView` checks balance, atomically deducts `$1.05` from the consumer's `wallet_balance`, selects an active third-party `Node` supporting that model, saves the `Job` (`PENDING`, bound to that node), and sends `"job_dispatch"` to `node_<node_id>`.
3. **Local Inference & Token Streaming:** The provider's agent receives `"job_dispatch"`, posts to local Ollama (`/api/generate` with `stream=True`), and forwards every token chunk as `"job_stream"` over the WebSocket.
4. **Live UI Rendering:** `GPUConsumer` verifies the node owns that active job and forwards each chunk to group `user_<owner_id>`; `DashboardContext` appends the text live into the chat bubble.
5. **Completion & Payout:** Once Ollama finishes, the agent sends `"job_result"` (`status: "success"`). `GPUConsumer._complete_job` atomically locks the job row, transitions it once to `COMPLETED`, credits `PROVIDER_SHARE` (`$1.00`) to the provider's wallet, writes `CreditLog` records, and pushes `job_update`, `balance_update`, and `refresh_provider_stats` to both users' dashboards.

### Scenario 3: Social Login (Google / GitHub OAuth)

1. **Start OAuth:** Clicking **Continue with Google** in `Login.tsx` redirects the browser to Render (`/accounts/google/login/`).
2. **Backend Session → JWT Fragment:** `django-allauth` completes login on the Render domain (where session cookies work reliably) and redirects to `/api/auth/oauth/callback/complete/`. `OAuthCompleteView` mints JWT tokens and redirects to Vercel `/oauth/callback#access=...&refresh=...`.
3. **Token Handoff:** `OAuthCallback.tsx` reads the `#access` token from the URL hash (which is never sent in server requests), saves it via `AuthContext.login()`, strips the hash from browser history, and navigates to `/dashboard`.


---

## Recent Architecture & Reliability Updates

- **Centralized Global Config (`backend/config/config.py`)**: `GlobalConfig` (DB singleton) + `GlobalConfigService` with a **5-minute thread-safe TTL cache**, 5x exponential retry on `DatabaseError`, `DEFAULT_GLOBAL_CONFIG` fallback, and scoped accessors (`get_pricing()`, `get_node_heartbeat()`).
- **Resilient DB Retries & Compensating Refunds (`backend/computing/utils.py`, `consumers.py`, `tasks.py`)**:
  - `@db_retry(max_attempts=5)` for normal DB operations; `@db_retry(max_attempts=None)` (infinite exponential backoff) for compensating consumer refunds in `_fail_job`.
  - `transaction.on_commit(...)` ensures WebSocket job dispatch only fires after the DB transaction commits.
  - `select_for_update(of=("self",))` in `_complete_job` / `_fail_job` for PostgreSQL compatibility.
- **Centralized View Mixins (`backend/core/mixins.py`)**: `SafeAPIExceptionMixin` (clean JSON 500 on unexpected `DatabaseError`) and `SerializerValidationMixin` (consistent HTTP 400 validation) applied across `core`, `computing`, and `payments` views.
- **Auth & Endpoints**: Username/password login & registration are gated to local dev (`settings.DEBUG` / `import.meta.env.DEV`), with OAuth-only in production; unused `/api/payments/` and stats REST routes are disabled in favor of WebSocket `DashboardContext`.
- **Agent & API Consistency**: `num_providers` replaces `providers` across backend & frontend; `agent/agent_ollama.py` supports `GPU_CONNECT_ENV=local` for local Docker testing.
- **Fast Isolated Tests (`backend/conftest.py`)**: Uses `MD5PasswordHasher` and clears `GlobalConfigService` cache between tests.
