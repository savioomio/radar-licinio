#!/usr/bin/env bash
# Remove o agente do launchd. Não apaga os dados nem os posts gerados.
set -euo pipefail

ROTULO="io.github.radar-licinio"
DESTINO="$HOME/Library/LaunchAgents/$ROTULO.plist"

launchctl bootout "gui/$(id -u)/$ROTULO" 2>/dev/null || true
rm -f "$DESTINO"
echo "Removido: $DESTINO"
