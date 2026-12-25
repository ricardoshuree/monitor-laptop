# DET-01 · Monitor do laptop · concepção

| Campo | Valor |
|---|---|
| Versão | 0.2 (aprovado em 25/12/2026) |
| Data | 25/12/2026 |
| Fontes | A conversa de instalação e o roteiro A no Project "Monitor do laptop"; `auto-bridge\bridge.yaml`; princípios, ciclo e regras do método |
| Regra | Nenhum código nasce antes do sim deste DET (Portão 1). Cada lote só sai com o sim do bilhete (Portão 2). |

Legenda de autoria: **[R]** decidido pelo dono · **[C]** proposto pelo chat, aprovado pelo dono com este DET em
25/12/2026.

---

## 1. Para que serve

Mostrar ao dono, numa página aberta no próprio laptop, quanto de CPU e de memória está em uso, e guardar cada leitura
num banco de dados do projeto. O monitoramento só existe enquanto o dono quer: começa no botão "iniciar" e termina no
mesmo botão, que vira "parar". Quando estiver pronto, o dono abre a página, aperta um botão, vê os números e o gráfico,
e as leituras ficam guardadas para consulta futura.

## 2. Decisões

1. **[R] Página HTML com CPU e memória.** É o pedido do projeto.
2. **[R] A leitura só começa no botão "iniciar".** Abrir ou recarregar a página nunca inicia a leitura.
3. **[R] O mesmo botão vira "parar".** Um botão só, dois estados.
4. **[R] Toda leitura vai para um banco SQLite na pasta do projeto.**
5. **[R] O programa por trás da página é em Python.** O navegador não deixa uma página ler a CPU nem gravar no SQLite, e
   o Python já está instalado.
6. **[R] Página fechada sem "parar": a leitura para sozinha em 30 segundos.** Os 30 segundos contam a partir do
   fechamento da página; com ela aberta, a leitura segue até o "parar".
7. **[R] As leituras ficam só neste laptop, e a pasta `dados` nunca vai para o git.** O repositório é público.
8. **[R] A primeira versão mostra os valores atuais e o gráfico desde o último "iniciar".** O histórico dos dias
   anteriores fica para a segunda.
9. **[C] Uma leitura a cada 2 segundos.** Dá um gráfico fluido e poucas gravações.
10. **[C] Só uma biblioteca de fora: `psutil`, para ler CPU e memória.** Servidor e banco usam o que já vem no Python
    (`http.server` e `sqlite3`). Alternativa descartada: FastAPI, que traria mais dependências para uma página só.
11. **[C] O gráfico é desenhado pela própria página, sem biblioteca baixada da internet.** Funciona sem rede e nada sai do
    laptop. Alternativa descartada: Chart.js por endereço externo.
12. **[C] Abrir com dois cliques em `abrir-monitor.cmd`.** Ele liga o programa e abre a página no navegador.
13. **[C] Passados os 30 segundos sem página, o programa também se encerra.** Nada fica rodando esquecido.
14. **[C] Nenhuma leitura é apagada automaticamente.** Limpar o banco é decisão do dono.
15. **[C] O `uv`, já instalado, cuida das dependências, e o `pytest`, dos testes.** Comando de testes: `uv run pytest`.

## 3. Objetivos, não-objetivos e anti-objetivos

**Objetivos**
- Ver CPU e memória atuais e o gráfico da sessão aberta.
- Ter no banco todas as leituras mostradas na página.

**Não-objetivos (agora)**
- Histórico dos dias anteriores na página: segunda versão.
- Disco, rede, temperatura, bateria e uso por programa: ninguém pediu.
- Alertas e exportação: ninguém pediu.

**Anti-objetivos (nunca)**
- Ler o laptop sem o dono ter apertado "iniciar", nem ligar junto com o Windows.
- Enviar leituras para fora do laptop ou aceitar acesso de outro aparelho.

## 4. Nunca se corta

- **Genérica:** a lista de `knowledge-bridge\regras\nunca-se-corta.md` vale inteira.
- **Do domínio:** as `regras_do_dominio` do `bridge.yaml` deste projeto, copiadas aqui:
  - O monitoramento só começa quando o usuário aperta o botão iniciar na página, nunca sozinho
  - Toda leitura de CPU e memória é salva em um banco SQLite dentro da pasta do projeto
  - As leituras ficam só neste laptop e nunca são enviadas para a internet
  - A pasta dados, onde fica o banco, nunca vai para o git
- **Deste DET:** a parada automática em 30 segundos (RQ-4) e a recusa de pedidos de outros sites (RQ-6).

## 5. Desenho

### 5.1 Requisitos

| Código | Requisito |
|---|---|
| RQ-1 | Só o botão "iniciar" começa a leitura; abrir ou recarregar a página não começa |
| RQ-2 | O mesmo botão mostra "iniciar" ou "parar" conforme o estado real do programa |
| RQ-3 | Cada leitura é gravada no banco antes de aparecer na página |
| RQ-4 | Sem nenhuma página aberta por 30 segundos, a leitura para, com o motivo gravado, e o programa se encerra |
| RQ-5 | A página mostra CPU e memória atuais e o gráfico desde o último "iniciar" |
| RQ-6 | O programa atende só este laptop (127.0.0.1) e recusa pedido vindo de outro site aberto no navegador |
| RQ-7 | Falha de leitura ou de gravação para o monitoramento e aparece na página, com o motivo |
| RQ-8 | A página não carrega nada da internet |

### 5.2 Como funciona

1. `abrir-monitor.cmd` liga o programa e abre `http://127.0.0.1:8710` no navegador.
2. "iniciar" abre uma sessão no banco; a cada 2 segundos o programa lê, grava e envia o valor à página.
3. Os valores chegam por uma conexão que a página mantém aberta (server-sent events). Quando ela cai, começa a contagem
   dos 30 segundos. Página reaberta antes disso retoma a sessão, com o botão em "parar".
4. "parar" fecha a sessão. O programa continua ligado enquanto houver página aberta.

### 5.3 Arquivos (nomes aprovados)

| Arquivo | Para que serve |
|---|---|
| `abrir-monitor.cmd` | Atalho de dois cliques |
| `pyproject.toml` e `uv.lock` | Dependências do projeto |
| `monitor\reader.py` | Lê CPU e memória |
| `monitor\database.py` | Cria o banco e grava |
| `monitor\server.py` | Atende a página, inicia, para e conta os 30 segundos |
| `monitor\page.html` | A página, num arquivo só |
| `tests\` | Os testes |
| `dados\monitor.db` | O banco (fora do git) |

### 5.4 Banco

- `sessions`: `id`, `started_at`, `stopped_at`, `stop_reason` (botão, página fechada, erro ou interrompida).
- `readings`: `id`, `session_id`, `read_at`, `cpu_percent`, `memory_percent`, `memory_used_mb`, `memory_total_mb`.

Datas com o fuso horário do laptop.

### 5.5 Tela

Uma página: o botão no alto, com o estado ao lado (parado, lendo há quanto tempo ou erro); dois números grandes, CPU e
memória; embaixo, o gráfico com as duas linhas, de 0 a 100%. O desenho é mostrado ao dono antes do lote da página.

## 6. Onde pode quebrar

- **Aba escondida por muito tempo:** o navegador desacelera os relógios da página, e um sinal de vida por relógio
  falharia com a página aberta · por isso a conexão aberta, e não um relógio · teste do dono com a janela minimizada.
- **Navegador descarta a aba para poupar memória:** conta como página fechada, e a leitura para · a verificar.
- **Página recarregada:** a conexão cai e volta · teste: a sessão continua, sem abrir outra.
- **Laptop suspenso:** ficam minutos sem leitura, e a conexão pode cair · o gráfico mostra o vazio, sem inventar linha ·
  a verificar.
- **Programa ou laptop desligado no meio:** a sessão fica sem fim gravado · na próxima vez, é marcada como interrompida,
  com a hora da última leitura · teste.
- **Primeira leitura de CPU:** o `psutil` devolve zero na primeira chamada · ela é descartada · teste.
- **Número diferente do Gerenciador de Tarefas:** os dois medem a CPU de formas diferentes · diferença esperada, dita no
  README.
- **Disco cheio ou banco travado:** RQ-7 · teste com gravação que falha.
- **Porta 8710 ocupada ou programa já aberto:** se for o próprio monitor, só abre a página; se for outro, avisa · teste.
- **Outro site tenta apertar "iniciar" por trás:** RQ-6 · teste com origem diferente.

## 7. Fases e lotes

| Lote | Card | Entrega | Critério de aceite | Regra de parada |
|---|---|---|---|---|
| 1 | a criar | Cards no quadro, concepção no git e esqueleto do projeto | `uv run pytest` passa; o comando está no `bridge.yaml`; `dados/` está no `.gitignore` enviado | máx. 1 lote; o que sobrar vira card |
| 2 | a criar | Leitura e banco (RQ-3; parte de RQ-7) | Testes de leitura, gravação, sessão interrompida e falha de gravação | máx. 2 lotes; o que sobrar vira card |
| 3 | a criar | Servidor, página e atalho (RQ-1, RQ-2, RQ-4 a RQ-8) | Testes do botão, dos 30 segundos e da origem; teste do dono na página | máx. 2 lotes; o que sobrar vira card |
| Segunda versão | a criar | Histórico dos dias anteriores na página | A definir na especificação dela | A definir |

Os lotes 1 a 3 são a primeira entrega útil. Cada lote tem o seu card no quadro do Backlog.md.

## 8. Leitura a frio

| Data | Revisor | Achado | Tipo | Destino |
|---|---|---|---|---|
| — | — | Não feita: só o chat, que escreveu, leu o documento | — | — |

## 9. Perguntas

**Respondidas**
- **P-1 · [R]** A primeira versão mostra valores atuais e o gráfico da sessão; histórico depois (25/12/2026).
- **P-2 · [R]** Página fechada sem "parar": para sozinha em 30 segundos (25/12/2026).

- **P-3 · [C]** Só o dono usa a página: suposição do chat, aceita com a aprovação deste DET (25/12/2026).

**Abertas**
- Nenhuma.

## 10. Fora deste plano

- **Página sem programa por trás:** impossível, porque o navegador não lê a CPU nem grava no SQLite.
- **Leitura contínua com a página fechada:** oferecida ao dono, que preferiu a parada automática.
- **Serviço do Windows ou início automático:** contraria a regra 1.
