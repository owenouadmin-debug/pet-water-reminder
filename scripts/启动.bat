@echo off
rem 不打包、直接用电脑上的 Python 运行（需要先 pip install pillow pystray）
cd /d "%~dp0.."
start "" pythonw "喝水提醒.py"
