#!/bin/sh
# Abre o OSLO Video Editor. Na primeira vez, baixa o que falta: uv, Python, ffmpeg e bibliotecas.
set -e
cd "$(dirname "$0")/editor"
PATH="$HOME/.local/bin:$PATH"
if ! command -v uv >/dev/null 2>&1; then
  echo "Instalando o uv, que baixa o Python e as bibliotecas do editor..."
  curl -LsSf https://astral.sh/uv/install.sh | sh
fi
exec uv run --script server.py
