@echo off
setlocal EnableExtensions
chcp 65001 >nul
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

rem 1) Primeira execução: cria o ambiente e instala as dependências
if exist "%PY%" goto :ambiente_ok
echo  Primeira execução: preparando o ambiente.
echo  Isso baixa várias bibliotecas e pode levar vários minutos. Aguarde...
where python >nul 2>&1
if errorlevel 1 goto :sem_python
python -m venv .venv
if errorlevel 1 goto :erro
"%PY%" -m pip install --upgrade pip
"%PY%" -m pip install -r requirements.txt
if errorlevel 1 goto :erro
:ambiente_ok

rem 2) Arquivo de configuração
if not exist ".env" (
    if exist ".env.example" copy /y ".env.example" ".env" >nul
)

rem 3) Variáveis usadas pelos dois programas
set "NEWS_API_URL=http://localhost:%API_PORT%"

rem 4) Inicia a API, se ainda não estiver rodando
curl.exe -s -f -o nul "http://localhost:%API_PORT%/health"
if not errorlevel 1 goto :api_ja_rodando
echo  Iniciando a API na porta %API_PORT%...
start "News Intelligence - API" cmd /k ""%PY%" -m uvicorn app.main:app --host 127.0.0.1 --port %API_PORT%"
goto :esperar_api
:api_ja_rodando
echo  A API já está em execução.

rem 5) Espera a API responder (até 90 segundos)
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

rem 6) Inicia a interface web, se ainda não estiver rodando
curl.exe -s -o nul "http://localhost:%WEB_PORT%/"
if not errorlevel 1 goto :web_ja_rodando
echo  Iniciando a interface na porta %WEB_PORT%...
start "News Intelligence - Interface" cmd /k ""%PY%" -m web.app"
timeout /t 4 /nobreak >nul
goto :abrir
:web_ja_rodando
echo  A interface já está em execução.

rem 7) Abre o navegador
:abrir
start "" "http://localhost:%WEB_PORT%"
echo.
echo  Pronto! O sistema abriu no navegador: http://localhost:%WEB_PORT%
echo.
echo  - Na primeira vez, clique em "Atualizar notícias" para buscar os assuntos do dia.
echo  - Duas janelas pretas ficam abertas: não as feche enquanto estiver usando.
echo  - Para encerrar, execute o arquivo parar.bat.
echo.
pause
exit /b 0

:sem_python
echo.
echo  [ERRO] O Python não foi encontrado neste computador.
echo  Instale em https://www.python.org/downloads/ e marque a opção
echo  "Add Python to PATH" durante a instalação. Depois execute este arquivo de novo.
echo.
pause
exit /b 1

:api_falhou
echo.
echo  [ERRO] A API não respondeu. Veja a janela "News Intelligence - API"
echo  para entender o motivo. Feche-a e execute este arquivo novamente.
echo.
pause
exit /b 1

:erro
echo.
echo  [ERRO] Não foi possível preparar o ambiente. Veja as mensagens acima.
echo.
pause
exit /b 1
