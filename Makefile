# GPU Connect — Project Makefile
# Usage:
#   make agent    — Build the standalone agent executable
#   make clean    — Remove build artifacts
#   make dev      — Start backend + frontend dev servers
#   make test     — Run backend test suite

.PHONY: agent clean dev test

# ─── Agent Build ──────────────────────────────────────────
agent:
ifeq ($(OS),Windows_NT)
	@echo "Building GPU Connect Agent for Windows..."
	cd agent && pyinstaller --clean --onefile --name gpu-connect-agent agent_ollama.py --distpath . --noconfirm
	@copy agent\gpu-connect-agent.exe frontend\public\downloads\gpu-connect.exe >nul 2>&1 || true
	@echo "Building GPU Connect Agent for Linux..."
	cd agent\linux && call build_linux.bat >nul 2>&1
	@copy agent\linux\dist\gpu-connect-agent-linux.zip frontend\public\downloads\gpu-connect-agent-linux.zip >nul 2>&1 || true
	@echo "Building GPU Connect Agent for macOS..."
	cd agent\macos && call build_macos.bat >nul 2>&1
	@copy agent\macos\dist\gpu-connect-agent-macos.zip frontend\public\downloads\gpu-connect-agent-macos.zip >nul 2>&1 || true
	@cd agent && if exist build rmdir /s /q build
	@cd agent && if exist gpu-connect-agent.spec del gpu-connect-agent.spec
	@echo "✅ Agents for Windows, Linux, and macOS built and copied to frontend/public/downloads/"
else
	@mkdir -p frontend/public/downloads
	@echo "Packaging GPU Connect Agent for Linux..."
	@rm -f frontend/public/downloads/gpu-connect-agent-linux.zip
	@zip -j -q frontend/public/downloads/gpu-connect-agent-linux.zip agent/agent_ollama.py agent/linux/requirements.txt agent/linux/install.sh agent/linux/uninstall.sh agent/linux/README.md
	@echo "Packaging GPU Connect Agent for macOS..."
	@rm -f frontend/public/downloads/gpu-connect-agent-macos.zip
	@zip -j -q frontend/public/downloads/gpu-connect-agent-macos.zip agent/agent_ollama.py agent/macos/requirements.txt agent/macos/install.sh agent/macos/uninstall.sh agent/macos/README.md
	@echo "Linux and macOS packages built in frontend/public/downloads/ (Windows .exe must be built on Windows)"
endif

# ─── Cleanup ─────────────────────────────────────────────
clean:
ifeq ($(OS),Windows_NT)
	@cd agent && if exist build rmdir /s /q build
	@cd agent && if exist dist rmdir /s /q dist
	@cd agent && if exist gpu-connect-agent.spec del gpu-connect-agent.spec
	@cd agent && if exist __pycache__ rmdir /s /q __pycache__
else
	@rm -rf agent/build agent/dist agent/gpu-connect-agent.spec agent/__pycache__
endif
	@echo "Cleaned build artifacts"

# ─── Dev Servers ─────────────────────────────────────────
dev:
ifeq ($(OS),Windows_NT)
	@echo "Starting backend..."
	start cmd /k "cd backend && uv run python manage.py runserver 0.0.0.0:8000"
	@echo "Starting frontend..."
	start cmd /k "cd frontend && npm run dev"
	@echo "Dev servers started"
else
	@echo "Starting backend and frontend dev servers (Ctrl+C to stop both)..."
	@trap 'kill 0' EXIT INT TERM; \
	(cd backend && uv run python manage.py runserver 0.0.0.0:8000) & \
	(cd frontend && npm run dev) & \
	wait
endif

# ─── Tests & Coverage ────────────────────────────────────
test: test-backend test-frontend

test-backend:
	@echo "Running backend tests..."
	cd backend && uv run pytest -v

test-frontend:
	@echo "Running frontend tests..."
	cd frontend && npm run test

test-cov: test-backend-cov test-frontend-cov

test-backend-cov:
	@echo "Running backend tests with coverage..."
	cd backend && uv run pytest --cov=. --cov-report=term-missing --cov-report=html

test-frontend-cov:
	@echo "Running frontend tests with coverage..."
	cd frontend && npm run test:coverage

# ─── Linting ─────────────────────────────────────────────
lint: lint-backend lint-frontend

lint-backend:
	@echo "Linting backend..."
	cd backend && uv run pylint computing core payments config

lint-frontend:
	@echo "Linting frontend..."
	cd frontend && npm run lint

# ─── Database & Migrations ───────────────────────────────
migrate:
	@echo "Applying database migrations..."
	cd backend && uv run python manage.py migrate

makemigrations:
	@echo "Creating database migrations..."
	cd backend && uv run python manage.py makemigrations