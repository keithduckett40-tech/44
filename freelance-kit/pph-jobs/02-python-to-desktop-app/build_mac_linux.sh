#!/bin/sh
# Builds the app for macOS (MyTool.app) or Linux (MyTool binary).
python3 -m pip install --upgrade pyinstaller
pyinstaller --noconfirm --onefile --windowed --name MyTool app_gui.py
echo "Done: dist/"
