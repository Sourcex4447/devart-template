#!/bin/bash
set -euo pipefail

# Only run in Claude Code remote (web) environment
if [ "${CLAUDE_CODE_REMOTE:-}" != "true" ]; then
  exit 0
fi

echo "Setting up devart-template environment..."

# Install markdownlint-cli2 for linting markdown files
if ! command -v markdownlint-cli2 &>/dev/null; then
  echo "Installing markdownlint-cli2..."
  npm install -g markdownlint-cli2
else
  echo "markdownlint-cli2 already installed: $(markdownlint-cli2 --version)"
fi

echo "Environment setup complete."
