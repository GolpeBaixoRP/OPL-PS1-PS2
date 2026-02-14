@echo off
setlocal EnableDelayedExpansion

REM ===============================
REM CONFIGURAÇÃO BASE
REM ===============================
set BASE=E:\Python app\meu_projeto\venv\Scripts\PSXOPL
set SRC=%BASE%\Temp_Conversion
set MERGE=%BASE%\Temp_Merge
set OUT=%BASE%\Temp_Output
set BACKUP=%BASE%\Backup_VCDs
set TOOLS=%BASE%\programas
set LOG=%BASE%\process.log

echo =============================== >> "%LOG%"
echo INICIO %DATE% %TIME% >> "%LOG%"

REM ===============================
REM GARANTIR PASTAS
REM ===============================
for %%D in ("%MERGE%" "%OUT%" "%BACKUP%") do (
    if not exist "%%D" mkdir "%%D"
)

REM ===============================
REM 1) DESCOMPACTAR ECM (se existir)
REM ===============================
if exist "%SRC%\*.ecm" (
    for %%F in ("%SRC%\*.ecm") do (
        echo [ECM] %%~nxF >> "%LOG%"
        "%TOOLS%\unecm.exe" "%%F" >> "%LOG%" 2>&1
    )
)

REM ===============================
REM 2) MERGE VIA MACRO (se existir cue)
REM ===============================
if exist "%SRC%\*.cue" (
    for %%C in ("%SRC%\*.cue" ) do (
        echo [MERGE] %%~nxC >> "%LOG%"
        cscript //nologo "%TOOLS%\CDMage_Macro.vbs" "%%~fC" >> "%LOG%" 2>&1
    )
)

REM ===============================
REM 3) MOVER APENAS MERGED_*
REM ===============================
if exist "%TOOLS%\MERGED_*.bin" (
    move /Y "%TOOLS%\MERGED_*.bin" "%MERGE%" >> "%LOG%"
)
if exist "%TOOLS%\MERGED_*.cue" (
    move /Y "%TOOLS%\MERGED_*.cue" "%MERGE%" >> "%LOG%"
)

REM ===============================
REM 4) COPIAR BIN ÚNICO (se houver)
REM ===============================
set BINCOUNT=0
for %%B in ("%SRC%\*.bin") do set /a BINCOUNT+=1

if !BINCOUNT! EQU 1 (
    echo Copiando BIN único para MERGE >> "%LOG%"
    copy "%SRC%\*.cue" "%MERGE%" >> "%LOG%"
    copy "%SRC%\*.bin" "%MERGE%" >> "%LOG%"
)

REM ===============================
REM 5) CONVERTER PARA VCD
REM ===============================
echo =============================== >> "%LOG%"
echo INICIO DA CONVERSÃO VCD %DATE% %TIME% >> "%LOG%"

if not exist "%TOOLS%\cue2pops.exe" (
    echo ERRO: cue2pops.exe nao encontrado em %TOOLS% >> "%LOG%"
    goto FIM_SCRIPT
)

pushd "%MERGE%" >nul 2>&1
if errorlevel 1 (
    echo ERRO: nao foi possivel acessar %MERGE% >> "%LOG%"
    goto FIM_SCRIPT
)

set CONVERTIDOS=0

if exist "*.cue" (
    for %%C in (*.cue) do (
        echo -------------------------------- >> "%LOG%"
        echo Convertendo %%C >> "%LOG%"
        "%TOOLS%\cue2pops.exe" "%%C" >> "%LOG%" 2>&1
        if exist "%%~nC.vcd" (
            echo SUCESSO: %%~nC.vcd criado >> "%LOG%"
            set /a CONVERTIDOS+=1
        ) else (
            echo FALHA: VCD nao criado para %%C >> "%LOG%"
        )
    )
) else (
    echo Nenhum arquivo CUE encontrado em %MERGE% >> "%LOG%"
)

echo Total convertidos: !CONVERTIDOS! >> "%LOG%"

popd

echo FIM DA CONVERSÃO VCD %DATE% %TIME% >> "%LOG%"
echo =============================== >> "%LOG%"

REM ===============================
REM 6) MOVER VCD PARA OUTPUT E BACKUP
REM ===============================
if exist "%MERGE%\*.vcd" (
    move /Y "%MERGE%\*.vcd" "%OUT%" >> "%LOG%"
)

if exist "%OUT%\*.vcd" (
    copy /Y "%OUT%\*.vcd" "%BACKUP%" >> "%LOG%"
)

REM ===============================
REM 7) LIMPEZA SEGURA
REM ===============================
echo Limpando BIN e CUE da pasta Temp_Merge... >> "%LOG%"

if exist "%MERGE%\*.bin" (
    del /q "%MERGE%\*.bin" >> "%LOG%" 2>&1
)
if exist "%MERGE%\*.cue" (
    del /q "%MERGE%\*.cue" >> "%LOG%" 2>&1
)

echo Limpeza concluida. >> "%LOG%"

:FIM_SCRIPT
echo FIM %DATE% %TIME% >> "%LOG%"
echo =============================== >> "%LOG%"
echo.
echo PROCESSAMENTO FINALIZADO
REM echo Pressione qualquer tecla para sair...
REM S pause
endlocal
exit /b
