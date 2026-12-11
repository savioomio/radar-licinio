# 0008. Agendamento com launchd

- Situação: Aceita
- Data: 2026-12-10

## Contexto

O agente roda num Mac pessoal, não num servidor. Tem de rodar sozinho quando
o Mac liga, sem janela aberta, e não pode atrapalhar o uso da máquina.

## Decisão

- Agente do usuário no **launchd** (`~/Library/LaunchAgents/`), gerado de
  `launchd/radar-licinio.plist.modelo` por `scripts/instalar.sh`.
- `RunAtLoad`: roda a cada login (o "ligar o Mac").
- `StartCalendarInterval` às 08:00: cobre o Mac que fica dias sem desligar.
  Se o Mac estiver dormindo às 08:00, o launchd roda ao acordar.
- `--esperar-rede 300`: ao ligar, espera até 5 minutos o DNS do PNCP
  resolver; sem rede, sai com código 75 (falha temporária) e a janela não
  avança.
- Baixa prioridade: `ProcessType Background`, `Nice 10`, `LowPriorityIO`.
- `uv run --frozen --no-dev`: usa exatamente o `uv.lock`, sem atualizar nada
  sozinho.

Alternativas descartadas: `cron` (não roda o que perdeu enquanto o Mac
dormia, e a Apple o considera legado) e app de menu (complexidade sem
ganho para o MVP).

## Consequências

- Duas execuções no mesmo dia são normais; a sobreposição de janelas e o
  estado (ADR 0009) garantem que nada se repete.
- Só macOS. Em Linux, um timer do systemd faria o mesmo papel.
