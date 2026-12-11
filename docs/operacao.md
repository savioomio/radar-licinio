# Operação

Como instalar, rodar, acompanhar e corrigir o Radar Licínio no Mac.

## Instalar

```bash
brew install uv                      # se ainda não tiver
git clone https://github.com/savioomio/radar-licinio.git
cd radar-licinio
uv sync
uv run radar-licinio rodar --seco    # testa sem gravar nada
scripts/instalar.sh                  # liga o agente do launchd
```

O agente fica em `~/Library/LaunchAgents/io.github.radar-licinio.plist` e
roda a cada login e todo dia às 08:00 ([ADR 0008](adr/0008-agendamento-com-launchd.md)).

## Onde ficam as coisas

| O quê | Onde (padrão) | Variável |
|---|---|---|
| Posts para revisão | `~/Documents/radar-licinio/posts/` | `RADAR_SAIDA` |
| Estado (SQLite) | `~/Library/Application Support/radar-licinio/estado.sqlite` | `RADAR_DADOS` |
| Log do programa | `~/Library/Application Support/radar-licinio/radar.log` | `RADAR_DADOS` |
| Saída do launchd | `~/Library/Application Support/radar-licinio/launchd.*.log` | `RADAR_DADOS` |

Cada post é uma pasta `AAAA-MM-DD_<fase>_<fornecedor>_<id>` com `post.png`,
`legenda.txt` e `gasto.json`.

## Comandos

```bash
uv run radar-licinio rodar                     # janela automática
uv run radar-licinio rodar --desde 2026-01-01  # janela escolhida
uv run radar-licinio rodar --fonte Solar       # só uma fonte (PNCP ou Solar)
uv run radar-licinio rodar --seco -v           # só mostra, com detalhes
uv run radar-licinio estado                    # gerados, publicados, pessoa física e última execução por fonte
launchctl kickstart -k gui/$(id -u)/io.github.radar-licinio   # roda o agente agora
scripts/desinstalar.sh                         # desliga o agente (mantém dados)
```

## Ler o log

Cada execução termina com uma linha de resumo por fonte:

```
Solar, janela 2026-12-04 a 2026-12-11: 66 encontrados, 0 já conhecidos, 41 posts novos, 25 de pessoa física (sem post), 0 divergentes, 0 inválidos
```

- **pessoa física (sem post)**: registrados só com valor, data, órgão e
  natureza, para totais (ADR 0010).
- Uma fonte com erro não impede a outra; o código de saída fica 1.

- **divergentes**: o gasto mudou entre a busca e a conferência. Não foi
  gerado; sai na próxima execução se a fonte estabilizar.
- **inválidos**: falhou na validação básica (valor, data, link). Investigar.
- `HTTP Error 429`: o PNCP pediu para ir mais devagar. O programa espera e
  tenta de novo sozinho.

## Segredos

Nenhum segredo é necessário para o MVP. Quando a publicação no Instagram
entrar ([#7](https://github.com/savioomio/radar-licinio/issues/7)), o token
fica no Keychain do macOS, nunca em arquivo:

```bash
security add-generic-password -s radar-licinio -a instagram -w   # pede o valor sem ecoar
```

## Corrigir um post errado

1. Abrir issue com o modelo **Correção de dado publicado**.
2. Conferir na fonte oficial (link no post) e, se o erro for confirmado,
   apagar ou corrigir o post e publicar a correção com o mesmo destaque.
3. Encontrar a causa (fonte mudou? regra de conversão?) e cobrir com teste.
