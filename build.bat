@echo off
setlocal

if not exist .\build\* mkdir build

set flags=
if "%1"=="--italics-hack-off" (
	set flags=%1
	shift
)
rem only build passed in font
if not "%1"=="" (
	call :build_font %1 %flags%
	exit /b
)

rem build all fonts
for /d %%d in (.\ligature\*) do (
	call :build_font %%~nd %flags%
	if errorlevel 1 exit /b 1
)
exit /b


:build_font
set lig=%1
set flags=%2
set otf=%lig:Lig-=-%

if not exist .\ligature\%lig%\glyphs\* exit /b 0
set "source=.\fonts\%otf%.otf"
for /d %%d in (.\fonts\*) do if not exist "%source%" if exist "%%d\%otf%.otf" set "source=%%d\%otf%.otf"
if not exist "%source%" set "source=.\original\%otf%.otf"
if not exist "%source%" exit /b 0

@echo Building %lig%
set "FONT_TTX_PATH=.\build\source-%otf%.ttx"
set "FONT_SOURCE_OTF=%source%"
ttx -f -o "%FONT_TTX_PATH%" "%source%"
if errorlevel 1 exit /b 1
node index.js %otf% %flags%
if errorlevel 1 exit /b 1
ttx -f .\build\%lig%.ttx
if errorlevel 1 exit /b 1
rem check if "SSm" is in name since the features are slightly different
@echo.%lig% | findstr /C:"SSm" 1>nul
if errorlevel 1 (
	set fea=".\features\default.fea"
) else (
	set fea=".\features\defaultSSm.fea"
)
fonttools feaLib -v -o ".\build\%lig%.otf" %fea% ".\build\%lig%.otf"
if errorlevel 1 exit /b 1

exit /b
