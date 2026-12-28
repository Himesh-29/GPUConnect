# GPU Connect Releases

## [v1.2.1](https://github.com/Himesh-29/GPUConnect/releases/tag/v1.2.1) — Reliability, Global Config & Agent Packaging Latest

**Release Date**: December 28, 2026

### Features & Architecture
- **Centralized `GlobalConfigService` (`backend/config/config.py`)**: Replaced hardcoded pricing/heartbeat constants with a DB-backed `GlobalConfig` singleton (`base_job_cost`, `stream_surcharge`, `provider_share`, `keep_alive_interval`, `node_stale_threshold_seconds`), a **5-minute thread-safe TTL cache**, 5x exponential retry on `DatabaseError`, and scoped `get_pricing()` / `get_node_heartbeat()` accessors.
- **Resilient DB Retries & Compensating Refunds (`backend/computing/utils.py`, `consumers.py`, `tasks.py`)**:
  - Added `@db_retry(max_attempts=5)` for normal DB operations and `@db_retry(max_attempts=None)` (infinite exponential backoff) for compensating consumer refunds in `_fail_job`.
  - Wrapped WebSocket job dispatch in `transaction.atomic()` + `transaction.on_commit(...)` in `computing/views.py` and `computing/tasks.py`.
  - Fixed PostgreSQL `FOR UPDATE cannot be applied to the nullable side of an outer join` in `_complete_job` / `_fail_job` using `select_for_update(of=("self",))`.
- **Centralized View Mixins (`backend/core/mixins.py`)**: Added `SafeAPIExceptionMixin` (clean JSON 500 on unexpected `DatabaseError`) and `SerializerValidationMixin` (consistent HTTP 400 validation) across `core`, `computing`, and `payments` views, plus `JobReadSerializer` for job reads.
- **Health Check & Auth Hardening**:
  - Updated `HealthCheckView` (`backend/core/views.py`) to probe PostgreSQL (`SELECT 1`) and Redis (`group_discard`) and return HTTP `500` when degraded.
  - Gated username/password registration & login to local dev (`settings.DEBUG` / `import.meta.env.DEV`), keeping production OAuth-only.
  - Disabled unused `/api/payments/` and stats REST routes in favor of WebSocket `DashboardContext`.

### Refactoring & Consistency
- Renamed `node_id` as primary key on `Node` (`0003_remove_node_id_alter_node_node_id.py`), `session_id` → `chat_session_id`, `SessionListView`/`SessionDetailView` → `ChatSessionListView`/`ChatSessionDetailView`, and `providers` → `num_providers` across backend and frontend.
- Split `get_provider_stats` into smaller single-purpose helpers with unit tests (`ProviderStatsHelperTests`), added Python type annotations across backend views/services/utils, and added `MD5PasswordHasher` + cache-clearing fixtures in `backend/conftest.py` for fast test runs.

### Agent & Documentation
- Added `aiohttp` to `agent/requirements.txt`, `GPU_CONNECT_ENV=local` support in `agent/agent_ollama.py`, and `agent.err.log` output in `agent/macos/install.sh`.
- Rebuilt Linux and macOS agent packages in `frontend/public/downloads/`.
- Updated `INSTALLATION.md`, `agent/macos/README.md`, and `gpu_connect_lld.html`.

---

## [v1.2.0](https://github.com/Himesh-29/GPUConnect/releases/tag/v1.2.0) — Security Patch & Platform Updates

**Release Date**: December 23, 2026

### Security
This release resolves all frontend dependency vulnerabilities identified by `npm audit` and Trivy, hardens CI secret scanning, and tightens production configuration defaults.

**Frontend (`package.json`, `package-lock.json`)**
- Upgraded `es-toolkit` (`1.44.0` → `1.54.0`, pinned in `overrides` to `^1.54.0`) to resolve a high-severity template code injection vulnerability (`GHSA-mc5p-3gj7-h877`) in production dependencies.
- Upgraded `semver` (`6.3.1` → `6.3.2` and `7.7.4` → `7.8.6`) to resolve moderate-severity ReDoS vulnerabilities (`GHSA-rfgr-cjwv-66j6`).
- Upgraded `vitest`, `@vitest/coverage-v8`, and `@vitest/ui` (`^1.0.4`/`^1.6.1` → `^5.1.2`) along with `jsdom` (`^23.0.1` → `^31.3.0`) to remediate critical `tinypool` RCE (`GHSA-5gmw-xhrv-c9v3`, `GHSA-85c8-ppgw-ccpr`), high-severity `parse5` DoS (`GHSA-wp8c-jm64-5g84`), and moderate `esbuild` (`GHSA-67mh-4wv8-2f99`) vulnerabilities in test dependencies, achieving **0 vulnerabilities** in both `npm audit --omit=dev` and full `npm audit`.
- Updated WebSocket constructor mocks across frontend test suites (`AuthContext.test.tsx`, `Dashboard.test.tsx`, `App.test.tsx`, `JobSubmitter.test.tsx`, `DashboardContext.test.tsx`) for Vitest 5 compatibility.

**CI & Security Scanning (`.gitleaks.toml`, `.github/workflows/security-scan.yml`, `SECURITY.md`, `backend/pyproject.toml`)**
- Removed `.github/workflows/` from `.gitleaks.toml` path allowlist so workflow YAML files are scanned for accidental secrets.
- Configured explicit exclusions (`.venv`, `__pycache__`, `.pytest_cache`, `staticfiles`, `htmlcov`) for Bandit and Pylint in `backend/pyproject.toml`.
- Updated `SECURITY.md` vulnerability reporting instructions for solo maintainer triage via pull requests or direct contact.

### Platform & Feature Updates

**Backend & Configuration**
- Increased active `AgentToken` cap per user from `5` to `10` in `backend/core/views.py` and updated `test_max_10_active_tokens` in `backend/core/tests/test_views.py`.
- Enforced fail-fast `DJANGO_SECRET_KEY` validation when `DJANGO_DEBUG` is not `"True"`, cleaned allowed hosts defaults, added Celery configuration (`backend/config/celery.py`) with `CELERY_TASK_ALWAYS_EAGER` fallback, and removed unused `gunicorn`, `aiohttp`, and `websockets` from backend dependencies (`pyproject.toml`, `uv.lock`, `requirements.txt`).
- Removed custom `sites` migration overrides in favor of built-in migrations, updated `backend/build.sh` for idempotent superuser creation, updated `backend/Dockerfile` (`python:3.12-slim`), added `.dockerignore` files, and standardized `DJANGO_DEBUG=True` and Vite `0.0.0.0:5173` bindings in `docker-compose.yml`.

**CI/CD & Documentation**
- Upgraded Node.js runtime in `.github/actions/setup-frontend/action.yml` from `20` to `24` to support `react-router@8.5.4`, `vitest@5.1.2`, and `jsdom@31.3.0`.
- Extracted shared `.github/actions/setup-backend` and `.github/actions/setup-frontend` composite actions, gated deployment cleanly on `Test & Code Quality` (`backend-tests`, `frontend-tests`, `code-quality`), simplified secret validation checks in `deploy.yml`, and removed emojis from documentation and workflows.
- Added interactive Low-Level Design diagram ([gpu_connect_lld.html](gpu_connect_lld.html)), OS installation walkthrough GIFs (`docs/`), cross-platform `Makefile` support, and updated `README.md` (`Architecture & Low-Level Design`, Docker dev workflow, and CI/security documentation).

---

## [v1.0.10](https://github.com/Himesh-29/GPUConnect/releases/tag/v1.0.10) — Security Patch & Agent Rebuild

**Release Date**: December 12, 2026

### Security
This release is a dedicated security patch that resolves 82 Python dependency vulnerabilities identified by `pip-audit` (including 30/31 Trivy findings in `requirements.txt` and `uv.lock`) as well as production npm vulnerabilities identified by Trivy and `npm audit`.

**Backend (`pyproject.toml`, `uv.lock`, `requirements.txt`)**
- Upgraded `pyjwt` (`2.13.0` → `2.15.1`, `>=2.15.1`) to resolve 15 critical, high, and moderate vulnerabilities (`CVE-2026-102268`, `CVE-2026-102266`, `CVE-2026-102267`, `CVE-2026-102271`, `CVE-2026-102272`, `CVE-2026-102273`, `CVE-2026-101917`, `CVE-2026-101918`, `CVE-2026-102265`, `CVE-2026-102269`, `CVE-2026-102270`, `CVE-2026-102274`, `CVE-2026-102275`, `CVE-2026-103001`, `GHSA-pxh4-856f-4h89`).
- Upgraded `django` (`6.0.7` → `6.1.4`, `>=6.1.4`) and `sqlparse` (`0.5.5` → `0.6.1`) to resolve 13 Django and 9 sqlparse advisories including GeoDjango RCE (`CVE-2026-15307`), geometry DoS (`CVE-2026-15830`), and SQL parsing DoS/code execution (`CVE-2026-54284`, `CVE-2026-59893`, `CVE-2026-71491`, `CVE-2026-59894`, `CVE-2026-84305`).
- Upgraded `djangorestframework` (`3.17.1` → `3.18.3`, `>=3.18.3`) to resolve 5 vulnerabilities (`CVE-2026-73228`, `CVE-2026-73229`, `CVE-2026-114138`, `CVE-2026-114136`, `CVE-2026-114137`).
- Upgraded `aiohttp` (`3.14.3` → `3.14.5`, `>=3.14.5`) and `multidict` (`6.7.1` → `7.2.1`) to resolve 17 `aiohttp` advisories and `multidict` memory-leak DoS (`CVE-2026-104874`).
- Upgraded `twisted` (`26.4.0` → `26.10.0`, `>=26.10.0`) and `autobahn` (`25.12.2` / `26.6.2` → `26.11.2`) to resolve 8 Twisted vulnerabilities (`CVE-2026-106454`, `CVE-2026-115774`–`CVE-2026-115778`, `CVE-2026-115877`, `CVE-2026-83813`, `GHSA-vpp8-g58w-m8mp`) and `autobahn` `CVE-2026-77528`; scoped `[tool.uv]` `environments` to `CPython` so `uv.lock` no longer retains stale PyPy-only `autobahn 25.12.2` entries.
- Upgraded `urllib3` (`2.7.0` → `2.8.0`, `>=2.8.0`), `oauthlib` (`3.3.1` → `4.0.1`), `pyasn1` (`0.6.4` → `0.6.5`, `>=0.6.5`), `certifi` (`2026.6.17` → `2026.11.20`), and `msgpack` (`1.2.1` → `1.2.4`) to resolve the remaining TLS/proxy, PKCE/JSONP, ASN.1, CA bundle, and serialization advisories, and updated `cryptography` (`50.0.0` → `51.0.1`, `>=51.0.1`), achieving 0 vulnerabilities in `pip-audit`.

**Frontend (`package.json`, `package-lock.json`)**
- Upgraded `axios` to `^1.22.0` (in `dependencies` and `overrides`) to resolve 12 high and moderate vulnerabilities (`CVE-2026-101898`–`CVE-2026-101909`).
- Upgraded `follow-redirects` to `^1.16.3` in `overrides` to resolve 3 high-severity credential/header bypass advisories (`GHSA-q3jh-wrc6-jgq8`, `GHSA-8r9p-f939-6h3c`, `GHSA-mrwp-f3q8-3g9p`).
- Upgraded `react-router-dom` to `^7.18.1` (in `dependencies`) and `react-router` to `^8.5.4` (in `overrides`) to resolve 6 high-severity advisories, achieving 0 production vulnerabilities in `npm audit --omit=dev`.

### Agent Downloads (Updated)
The agent packages have been recompiled to bundle the updated dependencies and are available at [gpu-connect.vercel.app](https://gpu-connect.vercel.app):

| Platform | File |
|----------|------|
| Windows | `gpu-connect.exe` |
| Linux | `gpu-connect-agent-linux.zip` |
| macOS | `gpu-connect-agent-macos.zip` |

---

## [v1.0.9](https://github.com/Himesh-29/GPUConnect/releases/tag/v1.0.9) — Backend Security Patch

**Release Date**: August 11, 2026

### Security
This release is a dedicated backend security patch that resolves 4 vulnerabilities identified by Trivy and pip-audit.

**Backend (`pyproject.toml`, `requirements.txt`, `uv.lock`)**
- Upgraded `aiohttp` to `>=3.14.3` to resolve high and moderate vulnerabilities (CVE-2026-69244, CVE-2026-59881, CVE-2026-69243).
- Upgraded `cryptography` to `>=50.0.0` to resolve high severity vulnerability (CVE-2026-69247).

---

## [v1.0.8](https://github.com/Himesh-29/GPUConnect/releases/tag/v1.0.8) — Frontend Security Patch & Agent Rebuild

**Release Date**: July 28, 2026

### Security
This release is a dedicated frontend security patch that resolves 11 high and moderate vulnerabilities identified by npm audit and Trivy.

**Frontend (`package.json`, `package-lock.json`)**
- Upgraded `axios` to `^1.18.1` (in dependencies and overrides) to resolve 10 security vulnerabilities including prototype pollution, excessive recursion DoS, and proxy bypass findings.
- Added an override for `react-router` (`^8.3.0`) to resolve a React Server Components CSRF bypass vulnerability (`GHSA-qwww-vcr4-c8h2`), achieving zero high/critical vulnerabilities in production dependencies.

### Agent Downloads (Updated)
The agent packages have been recompiled and verified to ensure full synchronization with the latest application updates and are available at [gpu-connect.vercel.app](https://gpu-connect.vercel.app):

| Platform | File |
|----------|------|
| Windows | `gpu-connect.exe` |
| Linux | `gpu-connect-agent-linux.zip` |
| macOS | `gpu-connect-agent-macos.zip` |

---

## [v1.0.7](https://github.com/Himesh-29/GPUConnect/releases/tag/v1.0.7) — Security Patch & Agent Rebuild

**Release Date**: July 12, 2026

### Security
This release is a dedicated security patch that resolves remaining vulnerabilities in the backend dependencies identified by pip-audit and Trivy.

**Backend (`pyproject.toml`, `uv.lock`, `requirements.txt`)**
- Upgraded all vulnerable dependencies to their latest secure versions to fix 3 remaining vulnerabilities identified by pip-audit.

### CI Fixes

**Test & Code Quality Workflow (`.github/workflows/test-and-quality.yml`)**
- Excluded `.venv`, `venv`, and `site-packages` directories from `radon` cyclomatic complexity and maintainability index analysis to prevent scanning third-party packages and reduce CI runtime.

### Agent Downloads (Updated)
The agent packages have been recompiled to bundle the updated dependencies and are available at [gpu-connect.vercel.app](https://gpu-connect.vercel.app):

| Platform | File |
|----------|------|
| Windows | `gpu-connect.exe` |
| Linux | `gpu-connect-agent-linux.zip` |
| macOS | `gpu-connect-agent-macos.zip` |

---

## [v1.0.6](https://github.com/Himesh-29/GPUConnect/releases/tag/v1.0.6) — Security Patch & Agent Rebuild

**Release Date**: June 24, 2026

### Security
This release is a dedicated security patch that resolves multiple high and critical vulnerabilities in both backend and frontend dependencies.

**Backend (`pyproject.toml`, `uv.lock`, `requirements.txt`)**
- Upgraded multiple vulnerable dependencies to their latest secure versions to fix vulnerabilities identified by pip-audit and Trivy.

**Frontend (`package.json`, `package-lock.json`)**
- Resolved 13 vulnerabilities (including high and critical severity in `react-router`, `react-router-dom`, and `form-data`) via `npm audit fix` for production dependencies.

### Agent Downloads (Updated)
The agent packages have been recompiled to bundle the updated dependencies and are available at [gpu-connect.vercel.app](https://gpu-connect.vercel.app):

| Platform | File |
|----------|------|
| Windows | `gpu-connect.exe` |
| Linux | `gpu-connect-agent-linux.zip` |
| macOS | `gpu-connect-agent-macos.zip` |

---

## [v1.0.5](https://github.com/Himesh-29/GPUConnect/releases/tag/v1.0.5) — Security Patch & Agent Rebuild

**Release Date**: May 31, 2026

### Security
This release is a dedicated security patch that resolves a medium-severity vulnerability in the `idna` dependency.

**Backend (`pyproject.toml`, `uv.lock`, `requirements.txt`)**
- Upgraded `idna` dependency to `>=3.15` (resolved to `3.17`) to fix CVE-2026-45409.

### Agent Downloads (Updated)
The agent packages have been recompiled to bundle the updated dependencies and are available at [gpu-connect.vercel.app](https://gpu-connect.vercel.app):

| Platform | File |
|----------|------|
| Windows | `gpu-connect.exe` |
| Linux | `gpu-connect-agent-linux.zip` |
| macOS | `gpu-connect-agent-macos.zip` |

---

## [v1.0.4](https://github.com/Himesh-29/GPUConnect/releases/tag/v1.0.4) — Security Patch & Dependency Updates

**Release Date**: May 16, 2026

### Security
This release is a dedicated security patch that resolves multiple critical and high-severity vulnerabilities identified by Trivy in both the backend and frontend dependencies.

**Backend (`pyproject.toml`, `uv.lock`, `requirements.txt`)**
- Upgraded `django` to `>=6.0.5` to resolve DoS and spoofing vulnerabilities.
- Upgraded `aiohttp` to `>=3.13.4` to patch request smuggling and DoS risks.
- Upgraded `requests` to `>=2.33.0` to fix local privilege escalation vulnerabilities.
- Upgraded various underlying subdependencies including `cryptography`, `pyjwt`, `ujson`, `twisted`, and `pygments`.

**Frontend (`package.json`)**
- Upgraded `axios` to `^1.15.2` resolving SSRF and prototype pollution vulnerabilities.
- Overridden `follow-redirects` to `^1.16.0` to resolve header leak issues.

### Agent Downloads (Updated)
The agent packages have been recompiled and are available at [gpu-connect.vercel.app](https://gpu-connect.vercel.app):

| Platform | File |
|----------|------|
| Windows | `gpu-connect.exe` |
| Linux | `gpu-connect-agent-linux.zip` |
| macOS | `gpu-connect-agent-macos.zip` |

---

## [v1.0.3](https://github.com/Himesh-29/GPUConnect/releases/tag/v1.0.3) — Real-Time Chat Streaming & UI Polish

**Release Date**: March 13, 2026

### Highlights

Live response streaming with token-by-token rendering, optimistic UI updates for instant feedback, and a fully redesigned chat experience with maximized screen real estate.

### New Features

#### Real-Time Response Streaming
- Agent streams Ollama responses **token by token** back to the frontend via WebSocket
- New `job_stream` message type routes chunks through Django Channels to the user's dashboard
- Optional **+5% cost surcharge** ($1.05 vs $1.00) for streaming — toggled via a premium slider switch in the chat footer

#### Optimistic UI Updates
- User prompts appear **instantly** in the chat window — no waiting for the API round-trip
- Animated 3-dot "thinking" indicator while the job is pending
- Temporary job entries are replaced with real server IDs once confirmed

#### Chat Session History (Database-Backed)
- New `ChatSession` model persists all chat sessions in the database
- REST endpoints for creating, listing, renaming, and deleting sessions
- Jobs are linked to sessions via foreign key — full history retrieval on reload

#### Playground Layout Overhaul
- Chat window now fills **~85% of viewport height** — removed global stat cards
- User balance displayed inline within the chat input footer
- Chat input field always visible at the bottom — no more scrolling

### Improvements

- **Chat name editing**: Inline rename with green checkmark (works on mobile + PC via Enter key)
- **Recent Chats cards**: Yellow/black theme with model info and cost details on the Overview page
- **Dropdown animations**: All dropdowns now have smooth open/close hover transitions
- **Chat name persistence**: Fixed bug where renamed sessions didn't persist after page refresh
- **Stream toggle**: Premium custom slider switch replaces raw checkbox

### Architecture Changes

| Component | Change |
|-----------|--------|
| `backend/computing/views.py` | `stream` parameter + dynamic cost ($1.00 / $1.05) |
| `backend/computing/consumers.py` | `job_stream` event routing to user channel groups |
| `backend/computing/models.py` | `ChatSession` model with job foreign key |
| `agent/agent_ollama.py` | Async line-by-line streaming from Ollama API |
| `frontend/DashboardContext.tsx` | `job_stream` handler + optimistic job insertion |
| `frontend/Dashboard.tsx` | Streaming render, thinking animation, stream toggle |

### CI Updates

- Added `FORCE_JAVASCRIPT_ACTIONS_TO_NODE24=true` to all GitHub Actions workflows to resolve Node.js 20 deprecation warnings

### Agent Downloads (Updated)

Rebuilt with streaming support — available at [gpu-connect.vercel.app](https://gpu-connect.vercel.app):

| Platform | File |
|----------|------|
| Windows | `gpu-connect.exe` |
| Linux | `gpu-connect-agent-linux.zip` |
| macOS | `gpu-connect-agent-macos.zip` |

---


## [v1.0.2](https://github.com/Himesh-29/GPUConnect/releases/tag/v1.0.2) — CI, coverage, and deployment fixes

**Release Date**: February 15, 2026

### Improvements & Fixes

- Increased test coverage from ~75% to 95% by adding and improving tests across `computing`, `core`, and `payments` (195 tests total).
- Fixed Pylint false positives by adding `pylint-django` and cleaning up lint issues.
- Stabilized serializers and tests (read-only field handling, async test fixes) and added `pytest-asyncio` support.
- Hardened the deployment workflow:
  - Validates deploy configuration before attempting deployments and fails fast with clear errors.
  - Added `workflow_dispatch` for safe manual deploys and clearer logs.
  - Added internal deployment setup instructions and troubleshooting for maintainers.
  - Improved Vercel and Render integration and clearer error messages.

### CI Workflows

- `Test & Code Quality` (CI):
	- Runs unit and async tests, enforces a coverage gate (historically 70%; current coverage: ~95%).
	- Runs static analysis (`pylint` with `pylint-django`), `radon` complexity checks, and other quality gates.
	- On success, it triggers the deploy workflow via `workflow_run`.

- `Security Scan`:
	- Runs repository security checks including CodeQL analysis and dependency scanning.
	- Reports potential vulnerabilities and fails on critical findings to prevent risky deployments.

Maintenance / Next Steps

- Review deployment configuration and environment protections in the repository settings as needed.

---

## [v1.0.1](https://github.com/Himesh-29/GPUConnect/releases/tag/v1.0.1) — OAuth Fix for Chrome & Incognito

**Release Date**: February 15, 2026

### Bug Fix

Fixed OAuth login (Google, GitHub, Microsoft) failing with "Authentication failed, try again" in Chrome, Firefox, Safari, and all incognito/private browsing modes.

### Root Cause

The OAuth flow relied on **cross-site cookies** to exchange a Django session for JWT tokens. After OAuth with Google/GitHub completed, the backend set a session cookie on `onrender.com`, then redirected to the frontend on `vercel.app`. When the frontend called the backend API to exchange the session for JWT, browsers blocked the session cookie as a **third-party cookie** — resulting in a 401 "Not authenticated" error.

This worked in Edge (normal mode) because Edge has a more lenient third-party cookie policy, but failed everywhere else.

### The Fix

Redesigned the OAuth callback flow to eliminate cross-site cookie dependency entirely:

**Before (broken in Chrome):**
```
Frontend (vercel.app) → Backend OAuth → Set session cookie (onrender.com)
→ Redirect to frontend → Frontend calls backend API with cookie
→ Cookie blocked as third-party → 401 error
```

**After (works everywhere):**
```
Frontend (vercel.app) → Backend OAuth → Set session cookie (onrender.com)
→ Redirect to backend /api/auth/oauth/callback/complete/ (same domain — cookie works )
→ Backend reads session, generates JWT tokens
→ Redirect to frontend with tokens in URL hash fragment
→ Frontend reads tokens from hash — no API call, no cookies needed 
```

### Files Changed

- `backend/core/oauth_views.py` — New `OAuthCompleteView` that generates JWT and redirects with tokens in URL fragment
- `backend/core/oauth_urls.py` — Added `/complete/` route
- `backend/config/settings.py` — `LOGIN_REDIRECT_URL` now points to backend instead of frontend
- `frontend/src/pages/OAuthCallback.tsx` — Reads tokens from URL hash instead of making API call; cleans hash from browser history

### Security Notes

- JWT tokens are passed via URL **fragment** (`#`), which is never sent to servers or logged
- Tokens are cleaned from browser history immediately after reading
- Legacy session-exchange endpoint kept for backward compatibility

---

## [v1.0.0](https://github.com/Himesh-29/GPUConnect/releases/tag/v1.0.0) — Cross-Platform & Production Ready

**Release Date**: February 14, 2026

### Highlights

Full cross-platform support for Windows, Linux (including Raspberry Pi 5), and macOS. Agent packages now available for download directly from the web interface.

### New Features

#### Cross-Platform Agent Support

- **Windows**: Standalone `.exe` executable via PyInstaller
- **Linux**: Systemd-based installation for Raspberry Pi and Ubuntu/Debian systems
- **macOS**: LaunchAgent-based auto-start with Metal GPU acceleration support on Apple Silicon

#### Easy Installation

- One-click downloads from [gpu-connect.vercel.app/integrate](https://gpu-connect.vercel.app/#integrate)
- Platform-specific installers (`install.sh` for Linux/macOS)
- Comprehensive installation guides included in each package
- Helper commands for token management and service control

#### Linux Agent (`agent/linux/`)

- Installs to `/opt/gpu-connect-agent/` with systemd service
- Auto-start on boot with `systemctl enable gpu-connect-agent`
- Service restart on failure with 10-second throttle interval
- Verified on Raspberry Pi 5 (aarch64, armv7l) and Ubuntu 22.04+

#### macOS Agent (`agent/macos/`)

- Installs to `~/.gpu-connect-agent/` with LaunchAgent for login session auto-start
- Metal GPU acceleration support for Apple Silicon (M1/M2/M3/M4)
- Helper commands: `gpu-connect-start`, `gpu-connect-stop`, `gpu-connect-status`, `gpu-connect-token`
- Tested on macOS 12+ (Intel and Apple Silicon)

#### Health Check Endpoint

- New `/api/core/health/` endpoint for monitoring and cron jobs
- **No authentication required** — prevents 401 errors that disable Render deployment
- Returns service status, timestamp, and version info
- Ideal for keeping production deployments active

#### Frontend Enhancements

- Updated Integrate section with platform-specific download buttons
- Windows (⊞), Linux (), and macOS () download links
- Fixed Vercel routing to allow direct file downloads from `/downloads/`

#### Build System Updates

- `make agent` now builds all three platforms in one command
- Automatic package generation and copying to frontend downloads folder
- Organized build artifacts: `agent/windows/`, `agent/linux/`, `agent/macos/`

### Bug Fixes

- Fixed Vercel routing intercepting `/downloads/` files (now served as static files)
- Download buttons now properly serve agent packages instead of returning index.html
- Build script paths corrected for new directory structure
- Agent packages now included in Vercel deployments

### Documentation

- New [INSTALLATION.md](INSTALLATION.md) with complete platform-specific guides
- SSH/Remote installation guides for Raspberry Pi and Linux servers
- Troubleshooting sections for each platform
- Quick copy-paste installation commands

### Architecture Changes

**Agent Directory Restructure:**
```
agent/
├── windows/
│   ├── build_agent.bat
│   └── gpu-connect-agent.exe
├── linux/
│   ├── install.sh / uninstall.sh
│   ├── build_linux.bat / build_linux.sh
│   ├── requirements.txt
│   └── README.md
├── macos/
│   ├── install.sh / uninstall.sh
│   ├── build_macos.bat / build_macos.sh
│   ├── requirements.txt
│   └── README.md
└── agent_ollama.py (shared)
```

### Deployment Notes

**For Vercel:**
- Updated `vercel.json` to exclude `/downloads/` from SPA routing
- Download files now included in deployments via `.gitignore` exceptions
- Deploy triggers automatic Vercel build with agent packages

**For Render (Backend):**
- Health check endpoint ready: `https://gpu-connect-api.onrender.com/api/core/health/`
- Use this URL in cron jobs instead of `/profile/` to keep deployment active
- No authentication required — prevents 401 errors

### Downloads

Available at [gpu-connect.vercel.app](https://gpu-connect.vercel.app):

| Platform | File | Size |
|----------|------|------|
| Windows | `gpu-connect.exe` | 11 MB |
| Linux | `gpu-connect-agent-linux.zip` | 8 KB |
| macOS | `gpu-connect-agent-macos.zip` | 8 KB |

---

## v0.1.0 — Initial Release
