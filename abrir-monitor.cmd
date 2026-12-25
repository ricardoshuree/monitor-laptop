@echo off
rem Abre o Monitor do laptop: liga o programa e abre a página no navegador.
rem Funciona com dois cliques, de qualquer pasta. A leitura só começa no botão Iniciar da página.
chcp 65001 >nul
setlocal
title Monitor do laptop
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Preparando o ambiente pela primeira vez com o uv sync...
    uv sync
    if errorlevel 1 goto erro_ambiente
)

echo Monitor do laptop: ligando...
echo Fechar esta janela encerra o programa.
echo.
".venv\Scripts\python.exe" -m monitor.server
if errorlevel 1 goto erro_monitor
exit /b 0

:erro_ambiente
echo.
echo Não foi possível preparar o ambiente com o uv sync. Confira se o uv está instalado.
pause
exit /b 1

:erro_monitor
echo.
echo O monitor parou com erro. O motivo está escrito acima.
pause
exit /b 1
