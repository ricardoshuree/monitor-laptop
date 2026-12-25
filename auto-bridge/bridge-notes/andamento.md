# Andamento · Monitor do laptop

Lido pela ponte (ação andamento) e pela janela ao vivo. Linha do lote com ✅ = terminado; item sem `[x]` = onde parou.

## Bilhetes

| Etapa | Lote | Assunto | Situação |
|---|---|---|---|
| Fase 1 | 1 | Cards, concepção no git e esqueleto do projeto (TASK-1) | ✅ terminado às 11:56; TASK-1 em teste |
| Fase 1 | 2 | Junção do TASK-1 ao main; leitura de CPU e memória e banco SQLite (TASK-2) | ✅ terminado às 15:22; TASK-2 em teste |

## Itens do lote atual

Fase 1 · Lote 2 · branch task-2-leitura-banco (sai de main)

- [x] 1/3 · Pendentes no git e a junção do TASK-1 ao main · 15:19 · uv run pytest com a junção sem gravar: 3 passaram; junção 8d0536b no main (antes em 83af826), sem conflito
- [x] 2/3 · Leitura de CPU e memória (monitor\reader.py) · 15:20 · uv run pytest: 25 passaram (antes: erro de coleta, sem monitor.reader); leitura real CPU 26,3 %, memória 79,1 %
- [x] 3/3 · Banco SQLite com sessões e leituras (monitor\database.py) · 15:22 · uv run pytest: 56 passaram (antes: erro de coleta, sem monitor.database); pasta dados não criada; TASK-2 em teste
