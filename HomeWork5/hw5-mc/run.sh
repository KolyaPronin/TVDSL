#!/usr/bin/env bash
# Запускает NuSMV для всех моделей и сохраняет результаты в logs/.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p logs

NUSMV=$(command -v NuSMV || command -v nusmv || command -v nuXmv || true)
if [[ -z "$NUSMV" && -x "$HOME/.local/bin/NuSMV" ]]; then
  NUSMV="$HOME/.local/bin/NuSMV"
fi
if [[ -z "$NUSMV" ]]; then
  echo "NuSMV не найден. Установите NuSMV и повторите запуск." >&2
  exit 1
fi

for model in models/*.smv; do
  name=$(basename "$model" .smv)
  echo "Проверяю $model"
  "$NUSMV" "$model" > "logs/nusmv_$name.log" 2>&1
  "$NUSMV" -bmc -bmc_length 10 "$model" > "logs/nusmv_bmc_$name.log" 2>&1 || true
done

echo "Готово. Логи NuSMV сохранены в logs/."
