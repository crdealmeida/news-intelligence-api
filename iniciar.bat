@echo off
setlocal EnableExtensions
cd /d "%~dp0"
title News Intelligence - Iniciar

rem ---- Configuracao (altere aqui se alguma porta estiver ocupada) ----
set "API_PORT=8000"
set "WEB_PORT=5000"
set "PY=%~dp0.venv\Scripts\python.exe"
rem --------------------------------------------------------------------

echo.
echo  ==========================================
echo    News Intelligence - iniciando o sistema
echo  ==========================================
echo.

rem 1) Primeira execucao: cria o ambiente e instala as dependencias
if exist "%PY%" goto :ambiente_ok
echo  Primeira execucao: preparando o ambiente.
echo  Isso baixa varias bibliotecas e pode levar varios minutos. Aguarde...
set "PYCMD="
py -3 --version >nul 2>&1
if not errorlevel 1 set "PYCMD=py -3"
if defined PYCMD goto :tem_python
python --version >nul 2>&1
if not errorlevel 1 set "PYCMD=python"
if not defined PYCMD goto :sem_python
:tem_python
echo  Usando Python: %PYCMD%
%PYCMD% -m venv .venv
if errorlevel 1 goto :erro
"%PY%" -m pip install --upgrade pip
"%PY%" -m pip install -r requirements.txt
if errorlevel 1 goto :erro
:ambiente_ok

rem 2) Arquivo de configuracao
if not exist ".env" (
    if exist ".env.example" copy /y ".env.example" ".env" >nul
)

rem 3) Variaveis usadas pelos dois programas
set "NEWS_API_URL=http://localhost:%API_PORT%"

rem 4) Inicia a API, se ainda nao estiver rodando
curl.exe -s -f -o nul "http://localhost:%API_PORT%/health"
if not errorlevel 1 goto :api_ja_rodando
echo  Iniciando a API na porta %API_PORT%...
start "News Intelligence - API" cmd /k ""%PY%" -m uvicorn app.main:app --host 127.0.0.1 --port %API_PORT%"
goto :esperar_api
:api_ja_rodando
echo  A API ja esta em execucao.

rem 5) Espera a API responder (ate 90 segundos)
:esperar_api
set /a tentativas=0
:loop_api
curl.exe -s -f -o nul "http://localhost:%API_PORT%/health"
if not errorlevel 1 goto :api_ok
set /a tentativas+=1
if %tentativas% geq 45 goto :api_falhou
timeout /t 2 /nobreak >nul
goto :loop_api
:api_ok
echo  API pronta.

rem 6) Inicia a interface web, se ainda nao estiver rodando
curl.exe -s -o nul "http://localhost:%WEB_PORT%/"
if not errorlevel 1 goto :web_ja_rodando
echo  Iniciando a interface na porta %WEB_PORT%...
start "News Intelligence - Interface" cmd /k ""%PY%" -m web.app"
timeout /t 4 /nobreak >nul
goto :abrir
:web_ja_rodando
echo  A interface ja esta em execucao.

rem 7) Abre o navegador
:abrir
start "" "http://localhost:%WEB_PORT%"
echo.
echo  Pronto! O sistema abriu no navegador: http://localhost:%WEB_PORT%
echo.
echo  - Na primeira vez, clique em "Atualizar noticias" para buscar os assuntos do dia.
echo  - Duas janelas pretas ficam abertas: nao as feche enquanto estiver usando.
echo  - Para encerrar, execute o arquivo parar.bat.
echo.
pause
exit /b 0

:sem_python
echo.
echo  [ERRO] O Python nao foi encontrado neste computador.
echo  Instale em https://www.python.org/downloads/ e marque a opcao
echo  "Add Python to PATH" durante a instalacao. Depois execute este arquivo de novo.
echo.
echo  Observacao: se o Windows abrir a Microsoft Store ao digitar "python", esse e
echo  apenas um atalho. Instale o Python pelo site acima, nao pela Store.
echo.
pause
exit /b 1

:api_falhou
echo.
echo  [ERRO] A API nao respondeu. Veja a janela "News Intelligence - API"
echo  para entender o motivo. Feche-a e execute este arquivo novamente.
echo.
pause
exit /b 1

:erro
echo.
echo  [ERRO] Nao foi possivel preparar o ambiente. Veja as mensagens acima.
echo.
pause
exit /b 1
