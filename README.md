# 🐾 喝水提醒 · Pet Water Reminder

中文 | [English](README.en.md)

让你家的猫猫狗狗来提醒你喝水。到点了，它们会弹出来、叫一声，催你去喝一口。

## ⬇️ 点这里下载（免费）

<p>
  <a href="https://github.com/owenouadmin-debug/pet-water-reminder/releases/latest/download/PetWaterReminder-Mac.dmg"><img src="https://img.shields.io/badge/%F0%9F%8D%8E%20%E8%8B%B9%E6%9E%9C%E7%94%B5%E8%84%91-%E7%82%B9%E5%87%BB%E4%B8%8B%E8%BD%BD-0A84FF?style=for-the-badge" alt="苹果电脑 点击下载" height="44"></a>
  &nbsp;
  <a href="https://github.com/owenouadmin-debug/pet-water-reminder/releases/latest/download/PetWaterReminder-Windows.zip"><img src="https://img.shields.io/badge/%F0%9F%92%BB%20Windows%20%E7%94%B5%E8%84%91-%E7%82%B9%E5%87%BB%E4%B8%8B%E8%BD%BD-00A4EF?style=for-the-badge" alt="Windows 电脑 点击下载" height="44"></a>
  &nbsp;
  <a href="https://github.com/owenouadmin-debug/pet-water-reminder/releases/latest/download/PetWaterReminder-All.zip"><img src="https://img.shields.io/badge/%F0%9F%93%A6%20%E4%B8%A4%E4%B8%AA%E9%83%BD%E8%A6%81-%E4%B8%80%E8%B5%B7%E4%B8%8B%E8%BD%BD-7048E8?style=for-the-badge" alt="两个都要 一起下载" height="44"></a>
</p>

> ⚠️ **不要点右上方绿色的「Code」按钮**，那里下载的是程序源代码，不是安装包。
> 点上面的按钮就对了。也可以打开更简单的下载网页：**https://owenouadmin-debug.github.io/pet-water-reminder/**
>
> 用苹果电脑（屏幕左上角有苹果标志）的点 🍎；用 Windows 电脑的点 💻；不确定就点 📦 两个都要。手机和平板用不了。

<details>
<summary>🤖 给 AI 助手（豆包、Claude、ChatGPT 等）看的安装说明</summary>

如果用户把这个页面发给你、让你帮他安装，请这样做，**不要下载或运行源代码**：

1. 判断用户的电脑：苹果电脑（macOS，Apple 芯片）还是 Windows 10/11（64 位）。手机、平板不支持。
2. 下载对应的安装包（直接链接）：
   - macOS：https://github.com/owenouadmin-debug/pet-water-reminder/releases/latest/download/PetWaterReminder-Mac.dmg
   - Windows：https://github.com/owenouadmin-debug/pet-water-reminder/releases/latest/download/PetWaterReminder-Windows.zip
3. 安装：
   - macOS：打开 .dmg，把「喝水提醒.app」拖到「应用程序」。首次打开如被拦截：系统设置 → 隐私与安全性 → 仍要打开。
   - Windows：解压 .zip，双击「双击安装.cmd」。如出现 SmartScreen：更多信息 → 仍要运行。
4. 无法替用户操作电脑时，把上面的下载链接和步骤告诉用户即可。

</details>

如果你觉得有意思，点一下页面右上角的 **⭐ Star** 支持一下，谢谢！

支持 **苹果电脑（macOS）** 和 **Windows**，完全本地运行，不联网、不收集任何数据。

<p>
  <img src="docs/main.png" width="300" alt="主界面">
  <img src="docs/popup.png" width="300" alt="提醒弹窗">
</p>

## 📥 安装方法

所有版本都在 **[Releases 下载页](../../releases/latest)**：

| 系统 | 下载哪个 | 怎么装 |
|---|---|---|
| 苹果电脑（M1 及以后的苹果芯片） | [`PetWaterReminder-Mac.dmg`](../../releases/latest/download/PetWaterReminder-Mac.dmg) | 双击打开，把「喝水提醒」拖进「应用程序」 |
| Windows 10 / 11（64 位） | [`PetWaterReminder-Windows.zip`](../../releases/latest/download/PetWaterReminder-Windows.zip) | 右键 →「全部解压缩」，双击里面的「双击安装」 |
| 两个都要 | [`PetWaterReminder-All.zip`](../../releases/latest/download/PetWaterReminder-All.zip) | 解压后按里面「先看我-安装说明」挑一个装 |

> 已经下载了整个项目（绿色 Code 按钮）也没关系：打开里面的 **「下载安装包」** 文件夹，安装包就在那里。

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
