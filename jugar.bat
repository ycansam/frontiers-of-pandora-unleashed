@echo off
rem Abre el vigilante de cuelgues y el juego. Soldado RDA, animaciones, velocidad y aliados van en la DLL.
cd /d "%~dp0"
start "colgado" /min python -I tools\colgado.py vigilar
start "" steam://rungameid/2840770
