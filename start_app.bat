@echo off
title ChatEditor Launcher

echo ========================================
echo    ChatEditor - Iniciando aplicacion
echo ========================================
echo.

echo Verificando la version de Python...
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python no esta instalado o no se encuentra en el PATH.
    echo Por favor, instala Python 3 desde https://python.org y asegurate de que este en el PATH.
    pause
    exit /b 1
)
echo Python encontrado.

echo.
echo Instalando/verificando dependencias de requirements.txt...
pip install -r requirements.txt
if errorlevel 1 (
    echo ERROR: No se pudieron instalar las dependencias.
    echo Verifica tu conexion a internet y el archivo requirements.txt.
    pause
    exit /b 1
)
echo Dependencias correctas.

echo.
echo Iniciando servidor Flask en una nueva ventana...
rem Inicia el servidor en una nueva ventana para no bloquear este script.
start "ChatEditor Server" python server.py

echo.
echo Esperando 5 segundos para que el servidor arranque...
timeout /t 5 /nobreak >nul

echo.
echo Abriendo la aplicacion en tu navegador web...
start http://localhost:5000

echo.
echo =================================================================
echo  La aplicacion se esta ejecutando en la ventana del servidor.
echo  Puedes cerrar esta ventana de forma segura.
echo  Para detener la aplicacion, cierra la ventana "ChatEditor Server".
echo =================================================================
echo.

rem Salir de este script, ya que el servidor se ejecuta en otro proceso.
exit /b 0
