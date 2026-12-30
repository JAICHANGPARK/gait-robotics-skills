#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(git rev-parse --show-toplevel)"
HOOK_PATH="${REPO_ROOT}/.git/hooks/pre-commit"

cat > "${HOOK_PATH}" <<'EOF'
#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(git rev-parse --show-toplevel)"
echo "[shift-left] Running 13-gate cross-domain contract check..."
if command -v uv >/dev/null 2>&1; then
  uv run python "${REPO_ROOT}/skills/gait-robot-master-orchestrator/scripts/shift_left_contract_gate.py"
else
  python3 "${REPO_ROOT}/skills/gait-robot-master-orchestrator/scripts/shift_left_contract_gate.py"
fi
EOF

chmod +x "${HOOK_PATH}"
echo "[shift-left] Installed pre-commit hook at ${HOOK_PATH}"
