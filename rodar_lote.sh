#!/usr/bin/env bash
# Roda buscar.py em vários TIC IDs, um de cada vez (leve para a máquina).
# Uso: ./rodar_lote.sh 219196871 235048515 ...
cd "$(dirname "$0")"
for tic in "$@"; do
  .venv/bin/python -I -u buscar.py "$tic" 2>&1 | grep --line-buffered -v -i 'warn'
  echo "### fim TIC $tic"
done
