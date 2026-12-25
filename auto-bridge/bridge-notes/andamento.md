# Andamento · Monitor do laptop

Lido pela ponte (ação andamento) e pela janela ao vivo. Linha do lote com ✅ = terminado; item sem `[x]` = onde parou.

## Bilhetes

| Etapa | Lote | Assunto | Situação |
|---|---|---|---|
| Fase 1 | 1 | Cards, concepção no git e esqueleto do projeto (TASK-1) | ✅ terminado às 11:56; TASK-1 em teste |
| Fase 1 | 2 | Junção do TASK-1 ao main; leitura de CPU e memória e banco SQLite (TASK-2) | ✅ terminado às 15:22; TASK-2 em teste |
| Fase 1 | 3 | Junção do TASK-2 ao main; servidor, página e atalho (TASK-3) | ✅ terminado às 16:15; TASK-3 em teste |

## Itens do lote atual

Fase 1 · Lote 3 · branch task-3-pagina-monitor (sai de main)

- [x] 1/4 · Pendentes no git e a junção do TASK-2 ao main · 15:52 · uv run pytest com a junção sem gravar: 56 passaram; junção e48eaf4 no main (antes em 8d0536b), sem conflito; pendentes em 649e87d
- [x] 2/4 · O monitoramento por trás da página (monitor\server.py, sem HTTP) · 15:56 · uv run pytest: 79 passaram (antes: erro de coleta, sem monitor.server); relógio e Reader falsos, nenhum teste espera 30 s
- [x] 3/4 · Servidor HTTP e página (monitor\page.html) · 16:02 · uv run pytest: 107 passaram (antes: erro de coleta, sem APP_NAME em monitor.server); queda da conexão percebida em 4,03 s; script da página conferido no node com DOM falso (13 conferências ok)
- [x] 4/4 · Atalho abrir-monitor.cmd e README · 16:15 · uv run pytest: 111 passaram (antes: 4 testes da partida falhavam, sem main); atalho conferido numa cópia em pasta temporária, porta 8798: uv sync, fim sozinho em 31 s com saída 0, porta de outro programa com saída 1; TASK-3 em teste
