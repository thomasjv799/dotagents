#!/usr/bin/env bash
# Run validate.py (lint + secret scan) before every commit.
set -euo pipefail
root=$(git rev-parse --show-toplevel)
cat > "$root/.git/hooks/pre-commit" <<'HOOK'
#!/usr/bin/env bash
python3 "$(git rev-parse --show-toplevel)/scripts/validate.py" || {
  echo "pre-commit: validate.py failed. Fix the issues above (or mark a line 'validate:allow')."; exit 1; }
HOOK
chmod +x "$root/.git/hooks/pre-commit"
echo "pre-commit hook installed"
