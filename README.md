# 🐾 喝水提醒 · Pet Water Reminder

让你家的猫猫狗狗来提醒你喝水。到点了，它们会弹出来、叫一声，催你去喝一口。

支持 **苹果电脑（macOS）** 和 **Windows**，完全本地运行，不联网、不收集任何数据。

<p>
  <img src="docs/main.png" width="300" alt="主界面">
  <img src="docs/popup.png" width="300" alt="提醒弹窗">
</p>

## ⬇️ 下载

到 **[Releases 下载页](../../releases/latest)** 下载最新版：

| 系统 | 下载哪个 | 怎么装 |
|---|---|---|
| 苹果电脑（M1 及以后的苹果芯片） | [`PetWaterReminder-Mac.dmg`](../../releases/latest/download/PetWaterReminder-Mac.dmg) | 双击打开，把「喝水提醒」拖进「应用程序」 |
| Windows 10 / 11（64 位） | [`PetWaterReminder-Windows.zip`](../../releases/latest/download/PetWaterReminder-Windows.zip) | 右键 →「全部解压缩」，双击里面的「双击安装」 |

> **第一次打开被拦住？** 这个小程序没有花钱买签名，系统会提示一下，不是病毒。
> - **苹果**：打开「系统设置」→「隐私与安全性」，往下找到「喝水提醒」，点「仍要打开」。
> - **Windows**：在蓝色的「Windows 已保护你的电脑」窗口里，点「更多信息」→「仍要运行」。

## ✨ 能做什么

- ⏰ **定时提醒**：每隔几分钟提醒一次，自己设置；还能设提醒时段，晚上不打扰。
- 🎨 **颜色倒计时**：离喝水时间越近，色块从蓝变橙再变红。
- 🐱 **宠物弹窗 + 叫声**：轮流由不同的宠物来提醒，每只有自己的叫声和台词。
- 🖥️ **全屏强力提醒**（可选）：铺满屏幕，不点「喝好了」关不掉。
- 📊 **喝水记录**：每天目标几杯、进度条，还能看最近 7 天的柱状图。
- 🔔 **后台运行**：关掉窗口照样计时（Windows 在右下角托盘，苹果在程序坞），可以开机自动启动。

## 🐾 DIY 你自己的宠物

点主界面的「🐾 我的宠物」：

- 放 **1～8 只** 猫或狗；
- **换照片**：选一张照片，拖动圆圈框住宠物的脸（支持 iPhone 的 HEIC 照片）；
- **改名字、品种、提醒台词**；
- **选叫声**：内置 **8 个狗叫 + 8 个猫叫** 的真实录音，也可以用你自己的录音（wav / mp3 / m4a）。

<p>
  <img src="docs/pets.png" width="330" alt="我的宠物">
  <img src="docs/editor.png" width="330" alt="编辑宠物">
</p>
<p>
  <img src="docs/crop.png" width="260" alt="裁头像">
  <img src="docs/history.png" width="400" alt="喝水记录">
</p>

## 😺 默认的四位吉祥物

| | 名字 | 是谁 |
|---|---|---|
| <img src="pets/pipi.png" width="56"> | **皮皮** | 狸花猫 |
| <img src="pets/shafa.png" width="56"> | **沙发** | 黑猫 |
| <img src="pets/xiaojizai.png" width="56"> | **小鸡仔** | 橘白猫 |
| <img src="pets/plato.png" width="56"> | **柏拉图** | 狗狗，名言：「未经喝水的人生不值得过。」 |

## 🗑️ 卸载

- **苹果**：在设置里取消「开机自动启动」并保存，按 ⌘Q 退出，再把「应用程序」里的「喝水提醒」拖进废纸篓。
- **Windows**：右键右下角托盘图标 →「卸载…」。

## 🛠️ 自己从源代码运行或打包

程序是一个 Python 文件 `喝水提醒.py`，界面用 Python 自带的 tkinter。

```bash
pip install pillow pillow-heif pystray
python 喝水提醒.py
```

- 苹果打包成 `.dmg`：`scripts/build_mac.sh`
- Windows 打包成单个 `.exe`：在 Windows 上双击 `scripts/build_windows_exe.bat`

## 📄 许可

- 程序代码：[MIT](LICENSE)
- `sounds/lib` 里的 16 段叫声来自 Wikimedia Commons，各自沿用原授权（CC0 / 公共领域 / CC BY / CC BY-SA），作者和出处见 [声音来源.txt](声音来源.txt)。
