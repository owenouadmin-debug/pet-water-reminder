#!/bin/bash
# 在苹果电脑上打包成 .app 和 .dmg（需要 Python 3.10+）
set -e
cd "$(dirname "$0")/.."
python3 -m pip install --upgrade pillow pillow-heif pyinstaller
python3 -m PyInstaller --noconfirm --windowed --name 喝水提醒 --icon pets/pipi.icns \
  --osx-bundle-identifier com.pets.water-reminder --hidden-import pillow_heif \
  --add-data "pets:pets" --add-data "sounds:sounds" 喝水提醒.py
rm -rf dist/dmg && mkdir dist/dmg && cp -R dist/喝水提醒.app dist/dmg/ && ln -s /Applications dist/dmg/应用程序
hdiutil create -volname 喝水提醒 -srcfolder dist/dmg -fs HFS+ -format UDZO -ov dist/喝水提醒-苹果版.dmg
echo "完成：dist/喝水提醒-苹果版.dmg"
