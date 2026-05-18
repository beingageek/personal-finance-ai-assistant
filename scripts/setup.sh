#!/bin/bash

# Exit on error
set -e

# Resolve the project root directory (directory where this script is located's parent)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

cd "$PROJECT_ROOT"

echo "=========================================================="
echo "Initializing Personal Finance AI Assistant Workspace..."
echo "Project Root: $PROJECT_ROOT"
echo "=========================================================="

# 1. Create Required Directories
echo ""
echo "--> Creating required directories..."

directories=(
    "data/database"
    "data/firefly_data"
    "data/exports"
    "data/llm_model"
    "data/statements"
    "logs"
)

for dir in "${directories[@]}"; do
    if [ ! -d "$dir" ]; then
        mkdir -p "$dir"
        echo "  [✓] Created directory: $dir"
    else
        echo "  [-] Directory already exists: $dir"
    fi
done

# 2. Create Required Files
echo ""
echo "--> Creating required files..."

# Touch Firefly SQLite DB file (critical for Firefly container start)
if [ ! -f "data/firefly_data/firefly.db" ]; then
    touch "data/firefly_data/firefly.db"
    echo "  [✓] Created empty file: data/firefly_data/firefly.db"
else
    echo "  [-] File already exists: data/firefly_data/firefly.db"
fi

# Touch primary Finance SQLite DB file
if [ ! -f "data/database/finance.db" ]; then
    touch "data/database/finance.db"
    echo "  [✓] Created empty file: data/database/finance.db"
else
    echo "  [-] File already exists: data/database/finance.db"
fi

# 3. Setup Environment Variables File
echo ""
echo "--> Checking environment configuration..."
if [ ! -f ".env" ]; then
    if [ -f "env.example" ]; then
        cp env.example .env
        echo "  [✓] Created .env from env.example template"
    else
        echo "  [!] Warning: env.example not found! Creating default .env..."
        cat <<EOF > .env
GRAFANA_ADMIN_PASSWORD=grafana
FIREFLY_APP_KEY=firefly
FIREFLY_AUTH_TOKEN=firefly
EOF
        echo "  [✓] Created default .env"
    fi
else
    echo "  [-] .env configuration file already exists"
fi

echo ""
echo "=========================================================="
echo "Workspace setup successfully completed!"
echo "=========================================================="
echo "Next steps:"
echo "1. Configure your local settings in the '.env' file if needed."
echo "2. Run 'docker-compose up -d' to start the application."
echo "=========================================================="
