@echo off
REM Builds MyTool.exe (single file, no console window). Run on Windows with Python 3.10+.
python -m pip install --upgrade pyinstaller
pyinstaller --noconfirm --onefile --windowed --name MyTool --icon app.ico app_gui.py
echo.
echo Done: dist\MyTool.exe
echo Optional installer: open installer.iss in Inno Setup and press Compile.
