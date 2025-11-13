@echo off
chcp 1251 >nul
setlocal EnableDelayedExpansion

:: ===============================================
:: Инициализация логирования
:: ===============================================
set "INSTALL_DIR=C:\DJinMonitor"
set "LOG_DIR=%INSTALL_DIR%\logs"
set "LOG_FILE=%LOG_DIR%\installation.log"

:: Создание директории для логов
if not exist "%LOG_DIR%" mkdir "%LOG_DIR%"

:: Функция логирования
call :Log "==============================================="
call :Log "DJin Monitor - Начало установки"
call :Log "==============================================="

:: ===============================================
:: Проверка и запрос прав администратора
:: ===============================================
call :Log "Проверка прав администратора..."
NET SESSION >nul 2>&1
IF %ERRORLEVEL% NEQ 0 (
    call :Log "ERROR: Требуются права администратора. Запрос повышения прав..."
    PowerShell -Command "Start-Process -Verb RunAs -FilePath '%~0' -ArgumentList '%~1'"
    call :Log "Завершение текущего экземпляра установщика..."
    exit /b
)
call :Log "SUCCESS: Права администратора подтверждены"

:: ===============================================
:: DJin Monitor - Установщик
:: ===============================================
echo.
echo ===============================================
echo    DJin Monitor - Установщик
echo ===============================================
echo.

call :Log "Установка в директорию: %INSTALL_DIR%"

set "PYTHON_URL=https://www.python.org/ftp/python/3.9.13/python-3.9.13-amd64.exe"
set "PYTHON_INSTALLER=%TEMP%\python_installer.exe"
set "PYTHON_PATH=%INSTALL_DIR%\Python39"
set "SCRIPTS_PATH=%INSTALL_DIR%\scripts"

:: Создание директорий
call :Log "Создание структуры директорий..."
if not exist "%INSTALL_DIR%" (
    mkdir "%INSTALL_DIR%"
    call :Log "Создана директория: %INSTALL_DIR%"
)
if not exist "%SCRIPTS_PATH%" (
    mkdir "%SCRIPTS_PATH%"
    call :Log "Создана директория: %SCRIPTS_PATH%"
)

:: Скачивание Python
call :Log "Этап 1/6: Скачивание Python..."
echo [1/6] Скачивание Python...
powershell -Command "Invoke-WebRequest -Uri '%PYTHON_URL%' -OutFile '%PYTHON_INSTALLER%'" 2>nul
if not exist "%PYTHON_INSTALLER%" (
    call :Log "ERROR: Не удалось скачать Python"
    echo Ошибка скачивания Python!
    pause
    exit /b 1
)
call :Log "SUCCESS: Python успешно скачан"

:: Установка Python
call :Log "Этап 2/6: Установка Python..."
echo [2/6] Установка Python...
start /wait "" "%PYTHON_INSTALLER%" /quiet InstallAllUsers=1 PrependPath=1 TargetDir="%PYTHON_PATH%" Include_test=0

:: Ожидание завершения установки Python
timeout /t 10 /nobreak >nul

:: Проверка установки Python
if not exist "%PYTHON_PATH%\python.exe" (
    call :Log "ERROR: Установка Python не удалась"
    echo Ошибка установки Python!
    pause
    exit /b 1
)
call :Log "SUCCESS: Python успешно установлен в %PYTHON_PATH%"

:: Обновление PATH
call :Log "Этап 3/6: Настройка переменных окружения..."
echo [3/6] Настройка переменных окружения...
setx PATH "%PYTHON_PATH%;%PYTHON_PATH%\Scripts;%PATH%" /M >nul
call :Log "SUCCESS: Переменные окружения обновлены"

:: Создание основного скрипта Python
call :Log "Этап 4/6: Создание файлов мониторинга..."
echo [4/6] Создание файлов мониторинга...

:: Создание простейшего скрипта для начала
call :Log "Создание базового скрипта main.py..."
(
echo print("DJin Monitor установлен успешно!")
echo print("Для настройки запустите 'DJin Monitor Setup' с рабочего стола")
echo input("Нажмите Enter для выхода...")
) > "%SCRIPTS_PATH%\main.py"

if %ERRORLEVEL% EQU 0 (
    call :Log "SUCCESS: Базовый скрипт main.py создан"
) else (
    call :Log "ERROR: Не удалось создать базовый скрипт"
    echo Ошибка создания основного скрипта!
    pause
    exit /b 1
)

:: Создание полного скрипта через PowerShell
call :Log "Скачивание полной версии скрипта..."
echo [4.1/6] Скачивание полной версии мониторинга...
powershell -Command "Invoke-WebRequest -Uri 'https://raw.githubusercontent.com/your-repo/djin-monitor/main/djin_monitor.py' -OutFile '%SCRIPTS_PATH%\djin_monitor.py'" 2>nul

if exist "%SCRIPTS_PATH%\djin_monitor.py" (
    call :Log "SUCCESS: Полная версия скрипта скачана"
    :: Заменяем базовый скрипт на полный
    move /Y "%SCRIPTS_PATH%\djin_monitor.py" "%SCRIPTS_PATH%\main.py" >nul
    call :Log "SUCCESS: Основной скрипт заменен на полную версию"
) else (
    call :Log "WARNING: Не удалось скачать полную версию, используется базовая"
)

:: Создание requirements.txt
call :Log "Создание файла requirements.txt..."
echo cryptography==3.4.8 > "%SCRIPTS_PATH%\requirements.txt"
echo schedule==1.1.0 >> "%SCRIPTS_PATH%\requirements.txt"
call :Log "SUCCESS: Файл requirements.txt создан"

:: Установка Python зависимостей
call :Log "Этап 5/6: Установка зависимостей Python..."
echo [5/6] Установка зависимостей Python...
call :Log "Обновление pip..."
"%PYTHON_PATH%\python.exe" -m pip install --upgrade pip >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    call :Log "SUCCESS: pip успешно обновлен"
) else (
    call :Log "WARNING: Не удалось обновить pip, продолжение установки..."
)

call :Log "Установка cryptography..."
"%PYTHON_PATH%\python.exe" -m pip install cryptography >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    call :Log "SUCCESS: cryptography установлен"
) else (
    call :Log "ERROR: Не удалось установить cryptography"
    echo Ошибка установки cryptography!
    pause
    exit /b 1
)

call :Log "Установка schedule..."
"%PYTHON_PATH%\python.exe" -m pip install schedule >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    call :Log "SUCCESS: schedule установлен"
) else (
    call :Log "ERROR: Не удалось установить schedule"
    echo Ошибка установки schedule!
    pause
    exit /b 1
)

:: Создание ярлыков
call :Log "Этап 6/6: Создание ярлыков и настройка автозагрузки..."
echo [6/6] Создание ярлыков и настройка автозагрузки...

call :Log "Создание ярлыка для настройки..."
powershell -Command "$WshShell = New-Object -comObject WScript.Shell; $Shortcut = $WshShell.CreateShortcut('%USERPROFILE%\Desktop\DJin Monitor Setup.lnk'); $Shortcut.TargetPath = '%PYTHON_PATH%\python.exe'; $Shortcut.Arguments = '\"%SCRIPTS_PATH%\main.py\" --setup'; $Shortcut.WorkingDirectory = '%SCRIPTS_PATH%'; $Shortcut.Description = 'DJin Monitor Setup'; $Shortcut.Save()" >nul
if %ERRORLEVEL% EQU 0 (
    call :Log "SUCCESS: Ярлык для настройки создан"
) else (
    call :Log "ERROR: Не удалось создать ярлык для настройки"
)

call :Log "Создание ярлыка для запуска мониторинга..."
powershell -Command "$WshShell = New-Object -comObject WScript.Shell; $Shortcut = $WshShell.CreateShortcut('%USERPROFILE%\Desktop\DJin Monitor.lnk'); $Shortcut.TargetPath = '%PYTHON_PATH%\python.exe'; $Shortcut.Arguments = '\"%SCRIPTS_PATH%\main.py\"'; $Shortcut.WorkingDirectory = '%SCRIPTS_PATH%'; $Shortcut.Description = 'DJin Monitor'; $Shortcut.Save()" >nul
if %ERRORLEVEL% EQU 0 (
    call :Log "SUCCESS: Ярлык для мониторинга создан"
) else (
    call :Log "ERROR: Не удалось создать ярлык для мониторинга"
)

call :Log "Добавление в автозагрузку через реестр..."
reg add "HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Windows\CurrentVersion\Run" /v "DJinMonitor" /t REG_SZ /d "\"%PYTHON_PATH%\python.exe\" \"%SCRIPTS_PATH%\main.py\"" /f >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    call :Log "SUCCESS: Добавлено в автозагрузку Windows"
) else (
    call :Log "WARNING: Не удалось добавить в автозагрузку"
)

:: Создание файла удаления
call :Log "Создание деинсталлятора..."
(
echo @echo off
echo chcp 1251 ^>nul
echo.
echo DJin Monitor - Деинсталлятор
echo ============================
echo.
echo Удаление DJin Monitor...
echo.
echo Удаление из автозагрузки...
reg delete "HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Windows\CurrentVersion\Run" /v "DJinMonitor" /f ^>nul 2^>^&1
echo.
echo Удаление ярлыков...
del "%USERPROFILE%\Desktop\DJin Monitor Setup.lnk" ^>nul 2^>^&1
del "%USERPROFILE%\Desktop\DJin Monitor.lnk" ^>nul 2^>^&1
echo.
echo Удаление директории установки...
timeout /t 3 /nobreak ^>nul
rmdir /s /q "C:\DJinMonitor" ^>nul 2^>^&1
echo.
echo DJin Monitor успешно удален.
echo.
pause
) > "%INSTALL_DIR%\uninstall.bat"
call :Log "SUCCESS: Деинсталлятор создан"

:: Завершение установки
call :Log "==============================================="
call :Log "Установка успешно завершена"
call :Log "Лог установки сохранен в: %LOG_FILE%"
call :Log "==============================================="

echo.
echo ===============================================
echo    Установка завершена успешно!
echo ===============================================
echo.
echo Установленные компоненты:
echo - Python 3.9.13
echo - DJin Monitor
echo - Ярлыки на рабочем столе
echo - Автозагрузка при старте системы
echo.
echo Для настройки запустите "DJin Monitor Setup" на рабочем столе.
echo.
echo Лог установки: %LOG_FILE%
echo Деинсталлятор: %INSTALL_DIR%\uninstall.bat
echo.

pause
exit /b 0

:: ===============================================
:: Функция логирования
:: ===============================================
:Log
setlocal
set "message=%~1"
for /f "tokens=1-3 delims=/" %%a in ('date /t') do set "date=%%c-%%a-%%b"
for /f "tokens=1-2 delims=:" %%a in ('time /t') do set "time=%%a:%%b"
set "timestamp=[%date% %time%]"
echo %timestamp% %message% >> "%LOG_FILE%"
echo %timestamp% %message%
endlocal
goto :eof