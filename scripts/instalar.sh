#!/usr/bin/env bash
# Instala o agente do launchd para o usuário atual.
# Uso: scripts/instalar.sh   (rode de dentro do clone do repositório)
set -euo pipefail

ROTULO="io.github.radar-licinio"
PROJETO="$(cd "$(dirname "$0")/.." && pwd)"
UV="$(command -v uv || true)"
DADOS="${RADAR_DADOS:-$HOME/Library/Application Support/radar-licinio}"
DESTINO="$HOME/Library/LaunchAgents/$ROTULO.plist"

if [[ -z "$UV" ]]; then
  echo "uv não encontrado. Instale com: brew install uv" >&2
  exit 1
fi

mkdir -p "$DADOS" "$HOME/Library/LaunchAgents"
(cd "$PROJETO" && "$UV" sync --frozen --no-dev)

# Escapa & e | para o sed; caminhos com espaço funcionam porque vão dentro de <string>.
esc() { printf '%s' "$1" | sed -e 's/[&|]/\\&/g'; }
sed -e "s|{{ROTULO}}|$(esc "$ROTULO")|g" \
    -e "s|{{PROJETO}}|$(esc "$PROJETO")|g" \
    -e "s|{{UV}}|$(esc "$UV")|g" \
    -e "s|{{DADOS}}|$(esc "$DADOS")|g" \
    "$PROJETO/launchd/radar-licinio.plist.modelo" > "$DESTINO"
plutil -lint "$DESTINO" >/dev/null

launchctl bootout "gui/$(id -u)/$ROTULO" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$DESTINO"
echo "Instalado: $DESTINO"
echo "Logs: $DADOS/radar.log"
