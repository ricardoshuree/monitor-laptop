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
