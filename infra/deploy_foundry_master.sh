#!/bin/bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
MASTER_DIR="$REPO_ROOT/foundry_master"

rsync -a --delete "$REPO_ROOT/coordinator/" "$MASTER_DIR/coordinator/"
rsync -a --delete "$REPO_ROOT/mcp_server/" "$MASTER_DIR/mcp_server/"

cd "$MASTER_DIR"
azd provision
azd deploy
python3 "$REPO_ROOT/infra/enable_foundry_master_a2a.py"
