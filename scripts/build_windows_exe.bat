@echo off
chcp 65001 >nul
cd /d "%~dp0.."
rem 在 Windows 电脑上打包成单个 exe（需要先装 Python 3.10+）
python -m pip install --upgrade pillow pillow-heif pystray pyinstaller
python -m PyInstaller --noconfirm --clean --onefile --windowed --name 喝水提醒 --icon pets\pipi.ico --hidden-import pillow_heif --add-data "pets;pets" --add-data "sounds;sounds" "喝水提醒.py"
echo 完成：dist\喝水提醒.exe （双击会自动安装到本机并在桌面放图标）
pause
