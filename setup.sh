#!/usr/bin/env bash
# ============================================================================
# AegisRAG – Setup Script
# Usage:
#   ./setup.sh dev       → Local development (Mac/Linux, venv + Redis)
#   ./setup.sh server    → Production server (Ubuntu, Docker)
#   ./setup.sh help      → Show this help
# ============================================================================

set -euo pipefail

# --- Colors ----------------------------------------------------------------
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

info()    { echo -e "${CYAN}ℹ${NC}  $*"; }
success() { echo -e "${GREEN}✓${NC}  $*"; }
warn()    { echo -e "${YELLOW}⚠${NC}  $*"; }
error()   { echo -e "${RED}✗${NC}  $*" >&2; }

# --- Helpers ---------------------------------------------------------------
require_env() {
    if [[ ! -f .env ]]; then
        error ".env not found. Copy .env.example → .env and fill in your secrets."
        exit 1
    fi
}

# ============================================================================
# DEV – Local development (Mac / Linux)
# ============================================================================
setup_dev() {
    info "Setting up local development environment..."

    # 1. Check Python
    if ! command -v python3 &>/dev/null; then
        error "python3 not found. Install Python 3.12+."
        exit 1
    fi
    local pyver
    pyver=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
    if [[ "$pyver" < "3.12" ]]; then
        error "Python 3.12+ required (found $pyver)."
        exit 1
    fi
    success "Python $pyver"

    # 2. Check Docker (for Redis)
    if ! command -v docker &>/dev/null; then
        warn "Docker not found – you'll need it for local Redis."
        warn "Install: https://docs.docker.com/desktop/install/"
    else
        success "Docker available"
    fi

    # 3. Create venv & install
    if [[ ! -d .venv ]]; then
        info "Creating virtual environment..."
        python3 -m venv .venv
    fi
    source .venv/bin/activate
    success "Virtual environment active"

    info "Installing dependencies..."
    pip install --upgrade pip -q
    pip install -e ".[dev,test]" -q
    success "Dependencies installed"

    # 4. .env
    require_env

    # 5. Start Redis
    if command -v docker &>/dev/null; then
        info "Starting Redis..."
        docker compose up -d redis
        success "Redis running on localhost:6379"
    else
        warn "Skipping Redis (Docker not available). Start it manually."
    fi

    # 6. Migrations
    info "Applying database migrations (Neon)..."
    alembic upgrade head
    success "Migrations applied"

    echo ""
    success "Dev setup complete!"
    echo ""
    echo -e "  ${CYAN}Next steps:${NC}"
    echo "    make run          → start API on :8000"
    echo "    make test         → run test suite"
    echo "    make check        → lint + typecheck"
    echo "    make token        → mint a dev JWT"
    echo ""
}

# ============================================================================
# SERVER – Production (Ubuntu, Docker)
# ============================================================================
setup_server() {
    info "Setting up production server (Ubuntu)..."

    # Must run as root or with sudo
    if [[ $EUID -ne 0 ]]; then
        error "Run this script with sudo: sudo ./setup.sh server"
        exit 1
    fi

    # 1. System packages
    info "Installing system packages..."
    apt-get update -qq
    apt-get install -y -qq curl git ca-certificates
    success "System packages installed"

    # 2. Docker Engine
    if ! command -v docker &>/dev/null; then
        info "Installing Docker Engine..."
        install -m 0755 -d /etc/apt/keyrings
        curl -fsSL https://download.docker.com/linux/ubuntu/gpg \
            | gpg --dearmor -o /etc/apt/keyrings/docker.gpg
        chmod a+r /etc/apt/keyrings/docker.gpg

        echo \
          "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] \
          https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo $VERSION_CODENAME) stable" \
          > /etc/apt/sources.list.d/docker.list

        apt-get update -qq
        apt-get install -y -qq docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
        systemctl enable --now docker
        success "Docker installed and running"
    else
        success "Docker already installed"
    fi

    # 3. Add current user to docker group (so non-root can use docker)
    if id -u "$SUDO_USER" &>/dev/null; then
        usermod -aG docker "$SUDO_USER"
        success "User '$SUDO_USER' added to docker group"
    fi

    # 4. .env
    require_env

    # 5. Build & start
    info "Building Docker images..."
    docker compose build
    success "Images built"

    info "Starting stack (api + worker + redis)..."
    docker compose up -d
    success "Stack is up"

    # 6. Migrations
    info "Applying database migrations..."
    docker compose exec api alembic upgrade head
    success "Migrations applied"

    # 7. Verify
    sleep 5
    if curl -fsS http://localhost:8000/api/v1/health &>/dev/null; then
        success "API is healthy ✓"
    else
        warn "API not responding yet – check: docker compose logs api"
    fi

    echo ""
    success "Production setup complete!"
    echo ""
    echo -e "  ${CYAN}Useful commands:${NC}"
    echo "    docker compose logs -f api       → tail API logs"
    echo "    docker compose logs -f worker    → tail worker logs"
    echo "    docker compose down              → stop everything"
    echo "    docker compose up -d --build     → rebuild & restart"
    echo ""
}

# ============================================================================
# HELP
# ============================================================================
show_help() {
    cat <<EOF

${CYAN}AegisRAG Setup Script${NC}

Usage:
  ./setup.sh dev       Local development (venv + Redis + migrations)
  ./setup.sh server    Production server (Ubuntu + Docker, run with sudo)
  ./setup.sh help      Show this help

Environment:
  Requires a .env file (see .env.example) with:
    • DATABASE_URL       – Neon Postgres connection string
    • REDIS_URL          – Redis connection (default: redis://redis:6379/0)
    • PINECONE_API_KEY   – Pinecone cloud API key
    • PINECONE_INDEX     – Pinecone index name
    • OPENAI_API_KEY     – OpenAI API key
    • AWS_ACCESS_KEY_ID  – AWS credentials for S3
    • AWS_SECRET_ACCESS_KEY
    • AWS_REGION
    • S3_BUCKET
    • JWT_SECRET         – Random string for token signing

EOF
}

# ============================================================================
# MAIN
# ============================================================================
case "${1:-help}" in
    dev)     setup_dev ;;
    server)  setup_server ;;
    help|--help|-h) show_help ;;
    *)
        error "Unknown command: $1"
        echo ""
        show_help
        exit 1
        ;;
esac   