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
