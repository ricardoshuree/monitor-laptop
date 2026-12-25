# Monitor do laptop

Uma página, aberta no próprio laptop, que mostra quanto de CPU e de memória está em uso e guarda cada leitura num
banco de dados do projeto. A leitura só existe enquanto você quer: começa no botão **Iniciar** e termina no mesmo
botão, que vira **Parar**.

## Como abrir

Dê dois cliques em `abrir-monitor.cmd`, na pasta do projeto. Ele:

1. prepara o ambiente na primeira vez (`uv sync`, que cria a pasta `.venv`);
2. liga o programa e abre `http://127.0.0.1:8710` no navegador;
3. deixa aberta uma janela preta, que diz que o monitor está ligado.

Abrir ou recarregar a página **não** inicia a leitura: ela só começa quando você aperta **Iniciar**. A cada 2 segundos
o programa lê a CPU e a memória, grava no banco e só então mostra na página.

Se o monitor já estiver ligado, `abrir-monitor.cmd` só abre a página de novo. Se a porta 8710 estiver ocupada por
outro programa, a janela preta avisa e espera uma tecla.

## Como parar

- **Parar a leitura:** aperte **Parar** na página. O programa continua ligado enquanto a página estiver aberta.
- **Fechar tudo:** feche a aba da página. Em **30 segundos** sem nenhuma página aberta, a leitura para sozinha (com o
  motivo "página fechada" gravado) e o programa se encerra; a janela preta se fecha sozinha. Se você reabrir a página
  antes dos 30 segundos, a leitura continua de onde estava.
- **Fechar na hora:** feche a janela preta. A sessão fica sem fim gravado e, na próxima vez que o monitor ligar, é
  marcada como interrompida, com a hora da última leitura.

Se a página mostrar "O programa foi encerrado", abra de novo pelo `abrir-monitor.cmd`.

## Onde ficam os dados

Em `dados\monitor.db`, um banco SQLite dentro da pasta do projeto, com as sessões (início, fim e motivo) e as leituras
(hora, CPU e memória). As leituras ficam só neste laptop: o programa atende só o endereço `127.0.0.1`, recusa pedidos
de outros sites abertos no navegador e a página não carrega nada da internet. A pasta `dados` nunca vai para o git.
Nenhuma leitura é apagada automaticamente: limpar o banco é decisão sua.

A página mostra os valores atuais e o gráfico desde o último **Iniciar**. O histórico dos dias anteriores fica para a
segunda versão.

## Por que a CPU pode diferir do Gerenciador de Tarefas

Os dois medem de formas diferentes, e a diferença é esperada:

- o monitor usa a média de todos os núcleos nos 2 segundos entre uma leitura e a outra (pelo `psutil`), enquanto o
  Gerenciador de Tarefas atualiza a cada segundo;
- no Windows 10 e 11, o Gerenciador de Tarefas mostra a "utilidade" do processador, que leva em conta a velocidade
  do momento (o turbo) e pode passar do tempo de uso que o monitor mede.

## Para quem mexe no código

- Dependências com o `uv`: `uv sync`. Testes: `uv run pytest`.
- O programa: `monitor\server.py` (servidor, inicia, para e conta os 30 segundos), `monitor\page.html` (a página),
  `monitor\reader.py` (lê CPU e memória) e `monitor\database.py` (o banco).
- A concepção está em `docs\concepcao.md`.
