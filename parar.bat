@echo off
setlocal EnableExtensions
chcp 65001 >nul
set "API_PORT=8000"
set "WEB_PORT=5000"
title News Intelligence - Parar

echo.
echo  Encerrando o News Intelligence...

rem Fecha as janelas abertas pelo iniciar.bat
taskkill /FI "WINDOWTITLE eq News Intelligence - API*" /T /F >nul 2>&1
taskkill /FI "WINDOWTITLE eq News Intelligence - Interface*" /T /F >nul 2>&1

rem Garante que as portas foram liberadas
for %%P in (%API_PORT% %WEB_PORT%) do (
    for /f "tokens=5" %%I in ('netstat -ano ^| findstr /R /C:":%%P .*LISTENING"') do (
        taskkill /PID %%I /T /F >nul 2>&1
    )
)

echo  Pronto. O sistema foi encerrado.
echo.
pause
