# GPU Connect — Project Makefile (macOS / Linux; Windows uses make.bat)
# Usage:
#   make agent    — Build the standalone agent executable
#   make clean    — Remove build artifacts
#   make dev      — Start backend + frontend dev servers
#   make test     — Run backend test suite

.PHONY: agent clean dev test

# ─── Agent Build ──────────────────────────────────────────
agent:
	@mkdir -p frontend/public/downloads
	@echo "Packaging GPU Connect Agent for Linux..."
	@rm -f frontend/public/downloads/gpu-connect-agent-linux.zip
	@zip -j -q frontend/public/downloads/gpu-connect-agent-linux.zip agent/agent_ollama.py agent/linux/requirements.txt agent/linux/install.sh agent/linux/uninstall.sh agent/linux/README.md
	@echo "Packaging GPU Connect Agent for macOS..."
	@rm -f frontend/public/downloads/gpu-connect-agent-macos.zip
	@zip -j -q frontend/public/downloads/gpu-connect-agent-macos.zip agent/agent_ollama.py agent/macos/requirements.txt agent/macos/install.sh agent/macos/uninstall.sh agent/macos/README.md
	@echo "Linux and macOS packages built in frontend/public/downloads/ (Windows .exe must be built on Windows)"

# ─── Cleanup ─────────────────────────────────────────────
clean:
	@rm -rf agent/build agent/dist agent/gpu-connect-agent.spec agent/__pycache__
	@echo "Cleaned build artifacts"

# ─── Dev Servers ─────────────────────────────────────────
dev:
	@echo "Starting backend and frontend dev servers (Ctrl+C to stop both)..."
	@trap 'kill 0' EXIT INT TERM; \
	(cd backend && uv run python manage.py runserver 0.0.0.0:8000) & \
	(cd frontend && npm run dev) & \
	wait

# ─── Tests & Coverage ────────────────────────────────────
test: test-backend test-frontend

test-backend:
	@echo "Running backend tests..."
	cd backend && DJANGO_DEBUG=True uv run pytest -v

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