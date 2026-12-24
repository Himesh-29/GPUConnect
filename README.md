# GPU Connect - Decentralized AI Compute Marketplace

![Visitors](https://api.visitorbadge.io/api/visitors?path=https%3A%2F%2Fgithub.com%2FHimesh-29%2FGPUConnect&label=Visitors&countColor=%23263759)
![Status](https://img.shields.io/badge/Status-Beta-gold?style=flat-square)
![License](https://img.shields.io/badge/License-MIT-blue?style=flat-square)
![Stack](https://img.shields.io/badge/Tech-Django%20%7C%20React%20%7C%20Ollama-black?style=flat-square)

![GPU Connect Demo — Model Marketplace, Streaming AI Playground, and Provider Analytics](docs/demo.gif)
[![Interactive LLD](https://img.shields.io/badge/Architecture-Interactive%20LLD-blue?style=for-the-badge)](https://himesh-29.github.io/GPUConnect/gpu_connect_lld.html)

**GPU Connect** is a decentralized compute marketplace that pairs AI inference workloads with idle GPU nodes over WebSockets, enabling live model discovery, streaming LLM responses, and automated credit settlement.

## Key Capabilities

* **Live Model Marketplace:** Aggregates available models (Llama, Mistral, Gemma, Qwen) across active provider nodes in real time.
* **WebSocket Job Dispatch & Streaming:** Routes inference requests to assigned GPU nodes and streams generated tokens back to the client with low latency.
* **Scoped Provider Authentication:** Agents authenticate via revocable `gpc_` tokens stored exclusively as SHA-256 hashes on the server.
* **Credit Ledger & Analytics:** Tracks consumer deductions and provider payouts with daily earnings charts, job history, and per-model breakdowns.
* **Cross-Platform Provider Agent:** Ships as a standalone `.exe` on Windows and automated service installers (`systemd` / `launchd`) on Linux and macOS.

## Architecture & Low-Level Design

For an interactive blueprint covering the system topology, database ER schema, WebSocket/OAuth/payment sequence diagrams, state machines, and architectural trade-offs, open [gpu_connect_lld.html](gpu_connect_lld.html) in a browser.

## Tech Stack

### Backend
* **Framework:** Python 3.12+, Django 6.1, Django REST Framework
* **Real-Time & Async:** Django Channels, Daphne (ASGI WebSockets), Redis (`channels-redis`), Celery
* **Database:** PostgreSQL (`psycopg`), SQLite (local development)
* **Auth & Security:** SimpleJWT, `django-allauth` (Google, GitHub, Microsoft OAuth), SHA-256 agent tokens, HMAC webhook verification

### Frontend
* **Core:** React 19, TypeScript, Vite 7, React Router
* **UI & Data Visualization:** Recharts, Lucide React (`lucide-react`)
* **Networking & State:** Axios, WebSockets, React Context & Hooks

### Agent
* **Runtime:** Python, `aiohttp`, `websockets`, Ollama
* **Authentication:** Local token storage (`~/.gpuconnect/token`)
* **Packaging:** PyInstaller (Windows `.exe`), shell service installers (Linux / macOS `.zip`)

### Infrastructure & Tooling
* **Hosting:** Vercel (Frontend), Render (Backend)
* **Package & Test Tooling:** `uv`, Pytest (`pytest-django`, `pytest-asyncio`), Vitest, React Testing Library
* **CI/CD & Quality:** GitHub Actions, Pylint, Radon, Bandit, ESLint, Trivy, Gitleaks

## Quick Start

### For Consumers
1. Create an account at [gpu-connect.vercel.app/register](https://gpu-connect.vercel.app/register).
2. Browse the **Marketplace** on the landing page to view active models and node counts.
3. Open **Dashboard -> Playground**, select a model, and submit a prompt.

### For Providers
Supports Windows, Linux (x86_64, ARM64), and macOS.

1. **Download the Agent** from [gpu-connect.vercel.app](https://gpu-connect.vercel.app) (**Integrate** section):
   * Windows: `gpu-connect.exe`
   * Linux: `gpu-connect-agent-linux.zip`
   * macOS: `gpu-connect-agent-macos.zip`
2. **Install Ollama** from [ollama.com](https://ollama.com/) and pull a model:
   ```bash
   ollama pull tinyllama
   ```
3. **Generate an Agent Token** in **Dashboard -> Provider** and copy it.
4. **Run the Agent:**
   * **Windows:** Run `gpu-connect.exe`
   * **Linux / macOS:** Extract the archive and run `./install.sh`
5. Paste your token when prompted (or pass it to the installed token helper) to connect your node and track earnings in the Provider tab.

For full platform-specific setup instructions, see [INSTALLATION.md](INSTALLATION.md).

---

## Local Development

For fast daily development, use `uv sync` and `npm install` (runs with SQLite and in-memory Channels). If you want to test full-stack functionality with PostgreSQL, Redis, and Celery without installing them locally, run `docker compose up --build` using `docker-compose.yml`.

### Prerequisites
* Python 3.12+
* Node.js 22.22+ (Node 24 LTS recommended)
* `uv`

### 1. Clone the Repository
```bash
git clone https://github.com/Himesh-29/GPUConnect.git
cd GPUConnect
```

### 2. Backend Setup
```bash
cd backend
uv sync
uv run python manage.py migrate
uv run daphne -b 0.0.0.0 -p 8000 config.asgi:application
```

### 3. Frontend Setup
```bash
cd frontend
npm ci
npm run dev
```
Open `http://localhost:5173`.

## Make Commands

Run from the project root (`.\make.bat` on Windows, `make` on Linux/macOS):

| Command | Description |
|---------|-------------|
| `make agent` | Build Windows `.exe` and Linux/macOS `.zip` packages into `frontend/public/downloads/` |
| `make clean` | Remove agent build artifacts (`build/`, `dist/`, `.spec`) |
| `make dev` | Start backend and frontend development servers |
| `make test` | Run backend and frontend test suites |
| `make lint` | Run Pylint (backend) and ESLint (frontend) |
| `make help` | List all available targets |

## Testing

```bash
# Backend
cd backend
uv run pytest

# Frontend
cd frontend
npm run test
```

## License

MIT License.

---

## CI & Security Checks

Automated via GitHub Actions (`.github/workflows/`):

- **Pytest / Vitest**: Backend and frontend unit/integration tests with coverage.
- **Pylint / ESLint**: Python/Django and TypeScript/React code style, unused code, and bug-prone patterns.
- **Radon**: Flags overly complex Python functions (cyclomatic complexity) and scores file maintainability.
- **Bandit**: Scans Python source code for insecure coding patterns (e.g., `eval()`, SQL injection, `shell=True`, weak hashes).
- **Gitleaks**: Scans files and Git history for accidentally committed API keys, tokens, or passwords.
- **pip-audit / npm audit / Trivy**: Checks Python and Node.js dependencies/lockfiles for known CVE vulnerabilities.
