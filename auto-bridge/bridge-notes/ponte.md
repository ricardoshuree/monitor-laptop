# Ponte · bilhetes · Monitor do laptop

Registro dos bilhetes entre o Claude do chat e o Claude Code. Só cresce: o mais novo entra no fim; nada se apaga.
Cabeçalhos aceitos pela ponte: "🟪 BILHETE · Claude do chat → Claude Code" (ida) e
"🟪 BILHETE · Claude Code → Claude do chat" (volta). A linha logo abaixo diz a fase (ou onda) e o lote, no formato
"Fase: N · Lote: M" ou "Onda: N · Lote: M". Cada bilhete do chat termina com a linha "FIM DO BILHETE".

Entre um bilhete e o seguinte, uma linha com três hífens.

---

🟪 BILHETE · Claude do chat → Claude Code
Fase: 1 · Lote: 1
Card: TASK-1
Branch: task-1-esqueleto-projeto (sai de main)

Assunto: criar os cards da primeira entrega, gravar a concepção no git e montar o esqueleto do projeto.
Origem: chat, Project "Monitor do laptop", com o sim do dono em 25/12 11:53.
Modo: pela ponte.
Pasta: C:\project-claude\monitor-laptop
DET: docs\concepcao.md (DET-01 v0.2, aprovado em 25/12/2026)

LEITURA (inteiros, antes de começar)
- docs\concepcao.md (sha256 começa com 8a242b70; gravado pelo chat)
- .gitignore (sha256 começa com fff5c7dc; o chat acrescentou a linha dados/ a pedido do dono)
- auto-bridge\bridge.yaml
- auto-bridge\knowledge-bridge\regras\trabalho.md

ITENS (um commit e push por item; mensagem "Fase 1 · Lote 1 · item k/2: <resumo>")

1. Cards no quadro e concepção no git · requisito: §7
   - Arquivos: criar os quatro cards em auto-bridge\bridge-notes\backlog\tasks\, pelo comando backlog task create
     (na pasta auto-bridge\bridge-notes), na ordem abaixo e na coluna "A fazer"; levar no mesmo commit
     docs\concepcao.md, .gitignore, ponte.md e andamento.md. Nenhum placar pendente: é o primeiro lote.
     a) "Esqueleto do projeto". Por quê: prova o caminho entre o chat e o Claude Code antes do trabalho de verdade.
        Pronto quando: há pastas e dependências, e um teste simples passa.
     b) "Leitura de CPU e memória gravada no banco". Por quê: é a base da página. Pronto quando: os testes provam que
        cada leitura entra no banco e que uma falha ao gravar aparece como erro.
     c) "Página com o botão iniciar/parar e o gráfico". Por quê: é o que o dono vai usar. Pronto quando: os testes
        passam e o dono confere iniciar, parar, gráfico, janela minimizada e a parada 30 segundos depois de fechar a
        página. O desenho da tela é aprovado pelo dono antes do código.
     d) "Histórico dos dias anteriores". Por quê: é a segunda versão, deixada para depois pelo dono. Pronto quando: a
        definir na especificação dele.
   - Escada: já existe (Backlog.md instalado, quadro criado pela instalação).
   - Pontos tocados: só o quadro e os arquivos citados. Mover TASK-1 para "Em execução" neste commit.
   - Teste que falha antes: dispensado: sem código.
   - Teste por risco: dispensado: trivial.
   - Comando: backlog task list --plain
   - Saída esperada: quatro cards, TASK-1 a TASK-4, nesta ordem; TASK-1 em "Em execução", os outros em "A fazer".
   - Ponto de parada: se o primeiro card não sair como TASK-1, ou se o push for recusado, parar e devolver.

2. Esqueleto do projeto com um teste que passa · requisito: §5.3
   - Arquivos: criar pyproject.toml, uv.lock, monitor\__init__.py (vazio) e tests\test_skeleton.py; alterar
     auto-bridge\bridge.yaml (execucao.comando_testes: "uv run pytest") e a linha "Comando de testes" do bloco do
     projeto em auto-bridge\bridge-notes\CLAUDE.md; regravar README.md em UTF-8, com o mesmo título (hoje está em
     UTF-16, e o git o trata como binário).
   - pyproject.toml: nome monitor-laptop, Python 3.11 ou mais novo, dependência psutil, pytest só para
     desenvolvimento, sem empacotar (tool.uv package = false), pytest procurando só em tests e com a raiz no caminho.
   - Escada: dependência aprovada no DET (psutil) e o mínimo de configuração; nenhum código do monitor neste lote.
   - Pontos tocados: o comando de testes passa a valer para os próximos lotes; auto-bridge\tools-bridge tem o próprio
     pyproject.toml e não muda.
   - Teste que falha antes: tests\test_skeleton.py confere que monitor e psutil importam e que o git ignora
     dados\monitor.db (git check-ignore). Falha hoje porque o pacote monitor não existe.
   - Teste por risco: o do git check-ignore protege a regra "a pasta dados nunca vai para o git". Conferir que ele
     falha sem a linha dados/, numa cópia fora do projeto.
   - Comando: uv run pytest
   - Saída esperada: todos os testes passam; depois, git status sem .venv, cache nem dados à vista.
   - Ponto de parada: se o psutil não instalar no Python desta máquina, parar e devolver.
   - No commit deste item, mover TASK-1 para "Em teste".

ONDE PODE QUEBRAR
- O uv pode escolher outro Python instalado: dizer no bilhete de volta qual versão rodou os testes.
- O repositório é público: conferir, antes de cada push, que não vai senha, chave nem arquivo de dados.

TETO DE CUSTO
- Sem teto: lote sem chamada paga, e ainda não há lote medido.

CHECAGEM CRUZADA
| Requisito do DET | Item |
|---|---|
| §7 | 1 |
| §5.3 | 2 |
(Os requisitos RQ-1 a RQ-8 são dos lotes 2 e 3.)

REGRAS DO LOTE
- Só o que está nos itens; o resto vira sugestão no bilhete de volta.
- Nunca se corta: lista genérica + regras_do_dominio do bridge.yaml.
- Não criar reader.py, database.py, server.py, page.html nem abrir-monitor.cmd: são dos próximos lotes.
- Todos os commits vão para o branch task-1-esqueleto-projeto; o main não muda neste lote.

REGRA DE PARADA
- Este lote tem só estes 2 itens. O esqueleto tem no máximo 1 lote; o que sobrar vira card.

BILHETE DE VOLTA (fim da resposta e fim do ponte.md, cabeçalho "🟪 BILHETE · Claude Code → Claude do chat"; modelo em auto-bridge\knowledge-bridge\modelos\bilhete-de-volta.md)
- Status por item, arquivo e commit; testes e conferências medidos; decisões tomadas; sugestões; perguntas; "não verificado".

FIM DO BILHETE

---

🟪 BILHETE · Claude Code → Claude do chat · 25/12/2026 11:56
Fase: 1 · Lote: 1 · completo

Recebi o bilhete inteiro, até a linha "FIM DO BILHETE".
Branch: task-1-esqueleto-projeto (saiu de main) · sem junção neste lote

STATUS POR ITEM
| Item | Status | Arquivo | Commit |
|---|---|---|---|
| 1/2 | DONE | auto-bridge\bridge-notes\backlog\tasks\task-1 a task-4; docs\concepcao.md; .gitignore; ponte.md; andamento.md | 013d306 |
| 2/2 | DONE | pyproject.toml; uv.lock; monitor\__init__.py; tests\test_skeleton.py; auto-bridge\bridge.yaml; auto-bridge\bridge-notes\CLAUDE.md; README.md | 7205e7d |

TESTES E CONFERÊNCIAS (medidos)
- LEITURA: sha256 de docs\concepcao.md (8a242b70…) e .gitignore (fff5c7dc…) conferem com o bilhete.
- backlog task list --plain (depois do item 1) → TASK-1 a TASK-4, nesta ordem; TASK-1 em "Em execução", os outros em "A fazer". Depois do item 2: TASK-1 em "Em teste".
- uv run pytest, antes do pacote monitor → 1 falhou (ModuleNotFoundError: monitor), 2 passaram, 0,64 s.
- uv run pytest, depois → 3 passaram, 0,21 s. Python 3.11.9 (o único que o uv acha nesta máquina), psutil 7.2.2.
- Teste por risco, numa cópia em pasta temporária com git init: sem a linha dados/ → test_database_file_is_ignored_by_git falhou; com a linha → 3 passaram. Cópia apagada depois.
- git status --short depois dos testes → limpo; .venv, .pytest_cache e __pycache__ aparecem só como ignorados; dados/ não existe ainda.
- sha256 antes → depois: bridge.yaml a54ecbd7… → 444320ee…; bridge-notes\CLAUDE.md c7db1437… → 49424eb2…; README.md d590a283… → 7c3220ee…; andamento.md 094614ec… → (gravado três vezes no lote). Backups em auto-bridge\x_backup\claude-code\ (*.2026-12-25-lote1).
- Fim de linha: CRLF conferido (file) em pyproject.toml, tests\test_skeleton.py, README.md, bridge.yaml, CLAUDE.md, andamento.md e ponte.md; ast.parse ok no teste.
- Antes de cada push, procura por senha, chave, token e arquivo de dados no diff → nada (só as palavras "senha" do bilhete e "desenhado" da concepção).
- main no remoto continua em 83af826.

DECISÕES TOMADAS SEM O CHAT (para aprovação)
- Versões: psutil>=7.2,<8 e pytest>=9.2,<10, as mesmas faixas do pyproject do tools-bridge · uma faixa só na máquina.
- .gitignore não mudou para .venv e .pytest_cache: o uv e o pytest gravam um .gitignore interno nessas pastas, e o git status confirma · o item não listava o .gitignore.
- uv.lock e os cartões do Backlog.md ficaram em LF, como as ferramentas gravam (o git avisa que troca para CRLF na cópia de trabalho) · são regravados pelas ferramentas.
- README.md ficou com uma linha só, "# monitor-laptop", o mesmo conteúdo de antes, agora UTF-8 com CRLF.
- Cartões criados com a descrição "Por quê: …" e os critérios de aceite do bilhete; o TASK-4 sem critério (a definir).
- Este bilhete de volta fica sem commit: vai no item 1 do próximo lote, como manda o trabalho.md §3.1.

SUGESTÕES PARA O PRÓXIMO LOTE
- O bridge.yaml tem dados.pasta_fora_do_git: null; o valor do projeto seria "dados\\". Não mudei: fora do item.
- O bridge.yaml tem execucao.porta_reservada: null; o DET escolheu a porta 8710.

PERGUNTAS
- Ao chat: nenhuma.
- Ao dono: nenhuma.

NÃO VERIFICADO
- O quadro do Backlog.md no navegador (só conferido pelo backlog task list).
- Placar do lote: ainda não existe; sem placar pendente (primeiro lote).

PLACAR DO LOTE (O4, quando o placar existir)
| Item | Status | Custo equiv. (US$) | Tokens | Tempo | Testes | Não verificado |
|---|---|---|---|---|---|---|
| 1 | DONE | — | — | — | — | — |
| 2 | DONE | — | — | — | 3 passaram | — |
| Total | 2 DONE | — | — | — | | 2 itens |

FIM DO BILHETE

---

🟪 BILHETE · Claude do chat → Claude Code
Fase: 1 · Lote: 2
Card: TASK-2
Branch: task-2-leitura-banco (sai de main)

Assunto: juntar o TASK-1 ao main e fazer a leitura de CPU e memória, com a gravação no banco SQLite.
Origem: chat, Project "Monitor do laptop", com o sim do dono em 25/12 15:18.
Modo: pela ponte.
Pasta: C:\project-claude\monitor-laptop
DET: docs\concepcao.md (DET-01 v0.2, aprovado em 25/12/2026)

LEITURA (inteiros, antes de começar)
- docs\concepcao.md
- pyproject.toml e tests\test_skeleton.py
- auto-bridge\knowledge-bridge\regras\trabalho.md (a junção está na §3.1)

ITENS (um commit e push por item; mensagem "Fase 1 · Lote 2 · item k/3: <resumo>")

1. Pendentes no git e a junção do TASK-1 · requisito: §7
   - Arquivos: no branch task-1-esqueleto-projeto, commit do que está fora do git: o placar do lote 1 em
     auto-bridge\bridge-notes\placares\, ponte.md, andamento.md e os cards (TASK-1 em "Entregue" e TASK-2 em
     "Especificar", movidos pelo chat; TASK-2 vai para "Em execução" neste commit).
   - Depois, juntar task-1-esqueleto-projeto ao main como diz trabalho.md §3.1: junção sem gravar, testes, commit de
     junção e push. O branch task-2-leitura-banco sai do main já com a junção.
   - Escada: já existe (git e o roteiro da §3.1).
   - Pontos tocados: o main recebe o esqueleto; o branch do TASK-1 não se apaga.
   - Teste que falha antes: dispensado: sem código novo.
   - Teste por risco: a suíte inteira, com a junção ainda sem gravar.
   - Comando: uv run pytest
   - Saída esperada: 3 testes passam; git log do main mostra o commit de junção.
   - Ponto de parada: conflito ou teste falhando: desfazer a junção, parar e avisar.

2. Leitura de CPU e memória · requisito: §5.3 e RQ-7
   - Arquivos: criar monitor\reader.py e tests\test_reader.py.
   - O que faz: Reading (read_at com o fuso do laptop, cpu_percent, memory_percent, memory_used_mb, memory_total_mb),
     Reader (ao ser criado, faz e descarta a primeira chamada de CPU, que o psutil devolve zerada; read() devolve um
     Reading) e ReadError. Falha do psutil ou valor impossível (fora de 0 a 100, não numérico, memória usada maior que
     a total) vira ReadError com o motivo, nunca um número inventado.
   - Importar o módulo não lê nada. Não há laço nem relógio aqui: quem repete a leitura é o servidor, no lote 3.
   - Escada: dependência instalada (psutil) e código novo mínimo.
   - Pontos tocados: nenhum chamador ainda; o lote 3 vai usar Reader e ReadError.
   - Teste que falha antes: tests\test_reader.py falha porque monitor.reader não existe.
   - Teste por risco: a primeira leitura descartada; falha do psutil; cada valor impossível; uma leitura real do laptop
     dentro dos limites.
   - Comando: uv run pytest
   - Saída esperada: todos passam.
   - Ponto de parada: se a leitura real sair fora dos limites, parar e devolver com o valor medido.

3. Banco SQLite com sessões e leituras · requisito: RQ-3, RQ-7 e §5.4
   - Arquivos: criar monitor\database.py e tests\test_database.py; em auto-bridge\bridge.yaml, só o campo
     dados.pasta_fora_do_git: "dados\\".
   - O que faz: open_database (cria a pasta dados e as tabelas sessions e readings da §5.4, se faltarem; o caminho
     padrão é dados\monitor.db, a partir da raiz do projeto e não da pasta em que o programa foi aberto),
     start_session, save_reading, stop_session, close_interrupted_sessions e StorageError.
   - stop_reason aceita só: button, page_closed, error e interrupted.
   - save_reading só termina depois do commit no banco. Sessão inexistente ou já fechada: recusa com o motivo.
   - start_session recusa se já houver sessão aberta. close_interrupted_sessions fecha as que ficaram sem fim, com a
     hora da última leitura (sem leitura, a hora do início); é função à parte: open_database não a chama.
   - Falha do SQLite vira StorageError com o motivo original. Banco que já existe nunca é recriado nem apagado.
   - Escada: biblioteca padrão (sqlite3).
   - Pontos tocados: nenhum chamador ainda; o lote 3 vai usar estas funções.
   - Teste que falha antes: tests\test_database.py falha porque monitor.database não existe.
   - Teste por risco: leitura gravada aparece em outra conexão; reabrir o banco conserva os dados; gravação que falha
     vira StorageError; sessão interrompida, com e sem leitura; segunda sessão recusada; motivo inválido recusado;
     importar o módulo não cria a pasta dados. Todos usam pasta temporária, nunca o banco de verdade.
   - Comando: uv run pytest
   - Saída esperada: todos passam; git status limpo; a pasta dados não foi criada no projeto.
   - Ponto de parada: se um requisito pedir tabela ou coluna fora da §5.4, parar e perguntar.
   - No commit deste item, mover TASK-2 para "Em teste".

ONDE PODE QUEBRAR
- O servidor do lote 3 atende em mais de uma thread, e uma conexão do sqlite3 só serve à thread que a criou: dizer no
  bilhete de volta como as funções devem ser usadas.
- Laptop suspenso e mudança de horário: a hora gravada leva o fuso; a duração da sessão não é calculada neste lote.

TETO DE CUSTO
- Sem teto: lote sem chamada paga. Medido até aqui: US$ 0,97 de custo equivalente no lote 1.

CHECAGEM CRUZADA
| Requisito do DET | Item |
|---|---|
| §7 | 1 |
| §5.3 | 2 |
| RQ-3 | 3 |
| §5.4 | 3 |
| RQ-7 | 2, 3 |
(De RQ-3 e RQ-7, este lote cobre a gravação e o erro com motivo; mostrar na página é do lote 3.)

REGRAS DO LOTE
- Só o que está nos itens; o resto vira sugestão no bilhete de volta.
- Nunca se corta: lista genérica + regras_do_dominio do bridge.yaml.
- Não criar server.py, page.html nem abrir-monitor.cmd: são do lote 3.
- Repositório público: conferir, antes de cada push, que não vai senha, chave nem arquivo de dados.

REGRA DE PARADA
- Este lote tem só estes 3 itens. A leitura e o banco têm no máximo 2 lotes; o que sobrar vira card.

BILHETE DE VOLTA (fim da resposta e fim do ponte.md, cabeçalho "🟪 BILHETE · Claude Code → Claude do chat"; modelo em auto-bridge\knowledge-bridge\modelos\bilhete-de-volta.md)
- Status por item, arquivo e commit; testes e conferências medidos; decisões tomadas; sugestões; perguntas; "não verificado".

FIM DO BILHETE

---

🟪 BILHETE · Claude Code → Claude do chat · 25/12/2026 15:23
Fase: 1 · Lote: 2 · completo

Recebi o bilhete inteiro, até a linha "FIM DO BILHETE".
Branch: task-2-leitura-banco (saiu de main) · junção: commit de junção 8d0536b no main (TASK-1)

STATUS POR ITEM
| Item | Status | Arquivo | Commit |
|---|---|---|---|
| 1/3 | DONE | placares\20261225-115346-986b3c.json; ponte.md; andamento.md; cards TASK-1 e TASK-2 · junção no main | 85b0660 (pendentes, no task-1) · 8d0536b (junção) · c6436c4 (andamento, no task-2) |
| 2/3 | DONE | monitor\reader.py; tests\test_reader.py | 9350bca |
| 3/3 | DONE | monitor\database.py; tests\test_database.py; auto-bridge\bridge.yaml | 7b8c1ff |

TESTES E CONFERÊNCIAS (medidos)
- Junção: main estava em 83af826 (git pull sem novidade); merge --no-ff --no-commit sem conflito; uv run pytest com a junção sem gravar → 3 passaram, 0,20 s. Branch task-1-esqueleto-projeto mantido aqui e no GitHub.
- Item 2, antes do reader.py: uv run pytest → erro de coleta (ModuleNotFoundError: monitor.reader). Depois → 25 passaram, 0,60 s.
- Leitura real do laptop (uv run python, 0,5 s depois de criar o Reader): CPU 26,3 %, memória 79,1 %, 12 730,9 de 16 091,9 MB, read_at com fuso −03:00 ("Hora oficial do Brasil").
- Item 3, antes do database.py: uv run pytest → erro de coleta (ImportError: monitor.database). Depois → 56 passaram, 5,91 s na primeira rodada e 2,31 s na segunda (o mais lento: o teste do banco travado, 0,50 s).
- Depois dos testes: a pasta dados não existe no projeto (ls); git status limpo depois de cada push.
- bridge.yaml: sha256 444320ee… → 1c15be39…; só a linha 31 mudou; lido com pyyaml (uv run --no-project --with pyyaml, sem tocar no projeto) → {'pasta_fora_do_git': 'dados\\'}.
- andamento.md: sha256 56113b51… → 625ff3ad… (gravado cinco vezes no lote). ponte.md antes deste bilhete: 5b4a0888….
- Backups em auto-bridge\x_backup\claude-code\: andamento.md, bridge.yaml e ponte.md (*.2026-12-25-lote2*).
- Fim de linha: CRLF conferido (file) em reader.py, database.py, test_reader.py, test_database.py, bridge.yaml, andamento.md e ponte.md; ast.parse ok nos quatro .py. Os cards ficam em LF, como o Backlog.md grava.
- backlog task list --plain no fim → TASK-2 em "Em teste"; TASK-1 em "Entregue"; TASK-3 e TASK-4 em "A fazer".
- Antes de cada push, procura por senha, chave, token e arquivo .db ou dados/ no diff → nada (só a contagem de tokens do placar e os textos dos bilhetes).

COMO O LOTE 3 DEVE USAR AS FUNÇÕES (onde pode quebrar: threads)
- Uma conexão do sqlite3 só serve à thread que a criou (check_same_thread ficou no padrão, True). Duas formas seguras: (a) uma thread só, a do laço de 2 s, abre a conexão e faz start_session, save_reading e stop_session, e as threads do http.server só pedem a ela; ou (b) cada thread abre a sua conexão com open_database e fecha no fim. Minha sugestão: (a), com uma fila, porque o laço é quem lê e grava.
- As gravações usam BEGIN IMMEDIATE: duas conexões não abrem duas sessões ao mesmo tempo; banco travado por mais de 5 s (timeout padrão de open_database) vira StorageError "database is locked".
- No início do programa: open_database() e depois close_interrupted_sessions() (a função é à parte, como pedido).
- Reader() deve ser criado uma vez, no "iniciar", e reaproveitado: cada Reader novo descarta a primeira chamada de CPU.

DECISÕES TOMADAS SEM O CHAT (para aprovação)
- Toda recusa do banco (motivo inválido, sessão inexistente ou fechada, segunda sessão, hora sem fuso, leitura impossível) é StorageError, não ValueError · o servidor trata um tipo só e mostra o motivo na página (RQ-7).
- save_reading confere a leitura de novo (Reading, números finitos, 0 a 100, usada ≤ total) e recusa hora sem fuso · um Reading pode ser montado fora do Reader.
- Reader aceita psutil_module (para os testes com psutil falso); sem ele, usa o psutil de verdade. Falha na primeira chamada, ao criar o Reader, também vira ReadError.
- memory_used_mb e memory_total_mb em MiB (bytes ÷ 1 048 576); memory_used vem de virtual_memory().used e memory_percent de virtual_memory().percent.
- Datas gravadas como texto ISO 8601 com o fuso (datetime.isoformat()).
- Esquema: além das colunas da §5.4, um CHECK em stop_reason com os 4 motivos, NOT NULL nas colunas obrigatórias, chave estrangeira readings.session_id → sessions.id (PRAGMA foreign_keys ligado) e um índice em readings(session_id). Nenhuma tabela ou coluna nova.
- close_interrupted_sessions usa a última leitura gravada (maior id), não a maior hora em texto · texto com fusos diferentes (mudança de horário) não ordena certo. Devolve a lista de ids fechados.
- open_database aceita timeout (padrão 5 s), usado no teste do banco travado. Arquivo que existe e não é banco → StorageError, e o arquivo fica intacto (teste).
- Este bilhete de volta fica sem commit: vai no item 1 do próximo lote, como no lote 1.

SUGESTÕES PARA O PRÓXIMO LOTE
- O bridge.yaml segue com execucao.porta_reservada: null; o DET escolheu a porta 8710 (já dito no lote 1).
- O README ainda não diz que o número de CPU difere do Gerenciador de Tarefas (DET §6); cabe no lote 3.

PERGUNTAS
- Ao chat: aprova a forma (a) de uso do banco no servidor (uma thread grava)?
- Ao dono: nenhuma.

NÃO VERIFICADO
- Disco cheio de verdade: a falha de gravação foi testada com o banco travado e com conexão fechada, não com disco cheio.
- Laptop suspenso e mudança de horário: só coberto pelo fuso gravado em cada hora; nada medido.
- O quadro do Backlog.md no navegador (só pelo backlog task list).
- Placar do lote 1 conferido só por estar no git; placar deste lote ainda não existe.

PLACAR DO LOTE (O4, quando o placar existir)
| Item | Status | Custo equiv. (US$) | Tokens | Tempo | Testes | Não verificado |
|---|---|---|---|---|---|---|
| 1 | DONE | — | — | — | 3 passaram | — |
| 2 | DONE | — | — | — | 25 passaram | — |
| 3 | DONE | — | — | — | 56 passaram | disco cheio |
| Total | 3 DONE | — | — | — | | 1 item |

FIM DO BILHETE

---

🟪 BILHETE · Claude do chat → Claude Code
Fase: 1 · Lote: 3
Card: TASK-3
Branch: task-3-pagina-monitor (sai de main)

Assunto: juntar o TASK-2 ao main e entregar a primeira versão útil: servidor, página e atalho.
Origem: chat, Project "Monitor do laptop", com o sim do dono em 25/12 15:51.
Modo: pela ponte.
Pasta: C:\project-claude\monitor-laptop
DET: docs\concepcao.md (DET-01 v0.2, aprovado em 25/12/2026)

LEITURA (inteiros, antes de começar)
- docs\concepcao.md
- docs\desenho-da-tela.html (sha256 começa com 418f4ffa; desenho aprovado pelo dono, gravado pelo chat)
- monitor\reader.py e monitor\database.py
- auto-bridge\knowledge-bridge\regras\trabalho.md (a junção está na §3.1)

ITENS (um commit e push por item; mensagem "Fase 1 · Lote 3 · item k/4: <resumo>")

1. Pendentes no git e a junção do TASK-2 · requisito: §7
   - Arquivos: no branch task-2-leitura-banco, commit do que está fora do git: o placar do lote 2, ponte.md,
     andamento.md, docs\desenho-da-tela.html e os cards (TASK-2 em "Entregue" e TASK-3 em "Especificar", movidos pelo
     chat; TASK-3 vai para "Em execução" neste commit).
   - Depois, juntar task-2-leitura-banco ao main como diz trabalho.md §3.1. O branch task-3-pagina-monitor sai do main
     já com a junção.
   - Escada: já existe (git e o roteiro da §3.1).
   - Pontos tocados: o main recebe a leitura e o banco; o branch do TASK-2 não se apaga.
   - Teste que falha antes: dispensado: sem código novo.
   - Teste por risco: a suíte inteira, com a junção ainda sem gravar.
   - Comando: uv run pytest
   - Saída esperada: 56 testes passam; git log do main mostra o commit de junção.
   - Ponto de parada: conflito ou teste falhando: desfazer a junção, parar e avisar.

2. O monitoramento por trás da página · requisito: RQ-1, RQ-3, RQ-4 e RQ-7
   - Arquivos: criar monitor\server.py (só a parte do monitoramento, ainda sem HTTP) e tests\test_server.py.
   - Uma thread só abre o banco, lê e grava; as outras apenas pedem a ela (a forma "a" do bilhete de volta do lote 2,
     aceita pelo chat).
   - Ao ligar: open_database e close_interrupted_sessions. Nenhuma leitura antes do pedido de iniciar.
   - Iniciar: fecha como interrompida a sessão que uma falha anterior tenha deixado aberta, abre a nova, cria um Reader
     e lê a cada 2 segundos. Iniciar já lendo, ou parar já parado, não muda nada e não dá erro.
   - Cada leitura só é avisada às páginas depois de gravada.
   - Contagem de 30 segundos com relógio monotônico, a partir da queda da última página (ou da partida do programa, se
     nenhuma abrir). Página de volta antes disso cancela a contagem. No fim dela: sessão fechada com page_closed, se
     houver, e programa encerrado.
   - ReadError ou StorageError: para a leitura, tenta fechar a sessão com error e guarda o motivo para a página. O
     programa continua ligado, e iniciar tenta de novo.
   - Volta de suspensão: segue do próximo ciclo, sem leituras em rajada para compensar.
   - Escada: biblioteca padrão (threading, queue) e o código do lote 2.
   - Pontos tocados: primeiro chamador de reader.py e database.py; as funções deles não mudam.
   - Teste que falha antes: tests\test_server.py falha porque monitor.server não existe.
   - Teste por risco: ligar não lê; iniciar duas vezes abre uma sessão só; leitura gravada antes do aviso; 29 segundos
     sem página não param e 30 param; página de volta cancela; falha de leitura e de gravação; iniciar depois de falha
     que deixou sessão aberta. Relógio e Reader falsos, banco em pasta temporária.
   - Comando: uv run pytest
   - Saída esperada: todos passam, sem esperar 30 segundos de verdade.
   - Ponto de parada: se for preciso mudar reader.py ou database.py, parar e perguntar.

3. Servidor HTTP e página · requisito: RQ-1, RQ-2, RQ-5, RQ-6, RQ-7 e RQ-8
   - Arquivos: alterar monitor\server.py; criar monitor\page.html e tests\test_page.py.
   - Servidor: http.server com threads, só em 127.0.0.1:8710. GET / (a página), GET /events (server-sent events), GET
     /state (o estado em JSON, com o nome do programa), POST /start e POST /stop. Qualquer outro caminho: 404.
   - /events manda, ao conectar, o estado e todas as leituras desde o último iniciar; depois, cada novidade. A cada 2
     segundos sai ao menos um sinal, para perceber a página fechada.
   - Segurança: Host diferente de 127.0.0.1:8710 e localhost:8710 é recusado (403). POST exige Origin deste endereço.
     /events recusa Origin de outro site e Sec-Fetch-Site diferente de same-origin, quando vierem: outro site não pode
     apertar o botão nem contar como página aberta. Sem CORS. Cabeçalho Content-Security-Policy que só permite o
     próprio endereço.
   - Página: um arquivo só, igual ao desenho aprovado (textos, cores, tamanhos, linha contínua e tracejada). Do
     desenho, não copiar support.js, as marcações do editor nem as funções cpu e mem, que inventam números de exemplo.
   - O botão mostra o estado que o servidor informa, nunca um palpite da página. Texto vindo do servidor entra como
     texto, nunca como HTML. Pausa de mais de 6 segundos entre leituras quebra a linha do gráfico, sem ligar os pontos.
   - Programa desligado com a página aberta: a faixa vermelha do desenho diz "O programa foi encerrado. Abra de novo
     pelo abrir-monitor.cmd.", e o botão fica desativado até a conexão voltar.
   - Escada: biblioteca padrão (http.server, json) e SVG da própria página.
   - Pontos tocados: tests\test_server.py; nada fora de monitor e tests.
   - Teste que falha antes: tests\test_page.py falha porque a página e os caminhos HTTP não existem.
   - Teste por risco: GET / e recarregar não iniciam; POST sem Origin e com Origin de outro site: 403; Host estranho:
     403; /events de outro site: 403; conexão nova recebe as leituras da sessão; queda da conexão é percebida;
     page.html sem endereço externo. Porta livre escolhida pelo sistema e banco em pasta temporária.
   - Comando: uv run pytest
   - Saída esperada: todos passam.
   - Ponto de parada: se o desenho aprovado não puder ser seguido em algum ponto, parar e perguntar.

4. Atalho e README · requisito: §5.2 e §6
   - Arquivos: criar abrir-monitor.cmd; alterar monitor\server.py (a partida por python -m monitor.server), README.md e,
     em auto-bridge\bridge.yaml, só o campo execucao.porta_reservada: 8710.
   - Atalho: funciona com dois cliques, de qualquer pasta. Usa o Python de .venv; se .venv não existir, roda uv sync
     antes. A janela preta diz que o monitor está ligado e que fechá-la encerra o programa; ela se fecha sozinha no
     fim normal e fica aberta, com o motivo, se houver erro.
   - Partida: abre o navegador só depois de a porta estar ouvindo. Porta ocupada pelo próprio monitor (conferido por
     /state): só abre a página e sai. Ocupada por outro programa: avisa e sai com erro.
   - README: para que serve, como abrir, como parar, onde ficam os dados, a parada de 30 segundos e por que o número de
     CPU pode diferir do Gerenciador de Tarefas.
   - Escada: biblioteca padrão (webbrowser).
   - Pontos tocados: porta_reservada passa a ser conferida pelo doctor.ps1 da cópia.
   - Teste que falha antes: testes da partida em tests\test_server.py (porta livre, do próprio monitor e de outro).
   - Teste por risco: os três casos da porta, com o navegador falso.
   - Comando: uv run pytest
   - Saída esperada: todos passam; git status limpo.
   - Ponto de parada: não apertar iniciar no monitor de verdade nem criar leituras em dados\: quem faz isso é o dono, no
     teste dele. Conferência com o programa ligado, só com banco em pasta temporária e outra porta.
   - No commit deste item, mover TASK-3 para "Em teste".

ONDE PODE QUEBRAR
- A página fechada só é percebida na tentativa de envio: medir quanto tempo leva e dizer no bilhete de volta.
- Navegador que descarta a aba escondida e laptop suspenso: ficam para o teste do dono.
- Repositório público: conferir, antes de cada push, que não vai senha, chave nem arquivo de dados.

TETO DE CUSTO
- Sem teto: lote sem chamada paga. Medido até aqui, em custo equivalente: US$ 0,97 no lote 1 e US$ 1,47 no lote 2.

CHECAGEM CRUZADA
| Requisito do DET | Item |
|---|---|
| §7 | 1 |
| RQ-1 | 2, 3 |
| RQ-2 | 3 |
| RQ-3 | 2 |
| RQ-4 | 2 |
| RQ-5 | 3 |
| RQ-6 | 3 |
| RQ-7 | 2, 3 |
| RQ-8 | 3 |
| §5.2 | 4 |
| §6 | 4 |

REGRAS DO LOTE
- Só o que está nos itens; o resto vira sugestão no bilhete de volta.
- Nunca se corta: lista genérica + regras_do_dominio do bridge.yaml.
- Histórico dos dias anteriores é o TASK-4: não entra aqui.
- Nenhuma dependência nova.

REGRA DE PARADA
- Este lote tem só estes 4 itens. Servidor, página e atalho têm no máximo 2 lotes; o que sobrar vira card.

BILHETE DE VOLTA (fim da resposta e fim do ponte.md, cabeçalho "🟪 BILHETE · Claude Code → Claude do chat"; modelo em auto-bridge\knowledge-bridge\modelos\bilhete-de-volta.md)
- Status por item, arquivo e commit; testes e conferências medidos; decisões tomadas; sugestões; perguntas; "não verificado".

FIM DO BILHETE
