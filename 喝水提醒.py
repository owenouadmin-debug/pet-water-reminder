# -*- coding: utf-8 -*-
"""喝水提醒 —— 皮皮、沙发、小鸡仔、柏拉图 轮流提醒你喝水

功能：定时弹窗（可选全屏）、每只宠物自己的叫声、颜色倒计时、每日目标、
7 天喝水记录、关掉窗口后继续计时（Windows 在右下角托盘，苹果在程序坞）、开机自动启动。
Windows 版打包成 exe 后，从任何地方双击都会自动装好并在桌面放图标。
"""
import json
import queue
import os
import random
import socket
import subprocess
import sys
import threading
import datetime as dt
import tkinter as tk
from tkinter import ttk

try:
    from PIL import Image, ImageTk
except ImportError:  # 没装 Pillow 也能跑，只是没有头像
    Image = ImageTk = None

try:  # 支持苹果手机的 HEIC 照片
    import pillow_heif
    pillow_heif.register_heif_opener()
except Exception:
    pass

try:
    import pystray  # 右下角托盘图标
except Exception:
    pystray = None

try:
    import winsound  # 仅 Windows 有
except ImportError:
    winsound = None

IS_WIN = sys.platform.startswith("win")
IS_MAC = sys.platform == "darwin"
FROZEN = getattr(sys, "frozen", False)
APP_NAME = "喝水提醒"
# 打包后，图片和声音在程序包里面
RES_DIR = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
# 设置和喝水记录放在用户自己的数据目录
if IS_WIN:
    DATA_DIR = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), APP_NAME)
elif IS_MAC:
    DATA_DIR = os.path.expanduser("~/Library/Application Support/" + APP_NAME)
else:
    DATA_DIR = os.path.expanduser("~/." + APP_NAME)
SETTINGS_FILE = os.path.join(DATA_DIR, "设置.json")
INSTALL_DIR = os.path.join(DATA_DIR, "程序")  # Windows 版 exe 自动装到这里
# Windows 安装包（自带 Python）装到这里：python\ 和 app\ 两个文件夹
WIN_ROOT = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "WaterReminder")
SINGLE_PORT = 47821  # 用来保证只开一个程序
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
MAC_AGENT = os.path.expanduser("~/Library/LaunchAgents/com.pets.water-reminder.plist")
NO_AUTOSTART = bool(os.environ.get("WATER_NO_AUTOSTART"))  # 测试时用，不动开机启动项

MAX_PETS = 8

# 内置声音库：8 个狗叫 + 8 个猫叫（真实录音，来源见「声音来源.txt」）
SOUND_LIB = {
    "dog": [("dog1", "汪汪汪·活泼"), ("dog2", "汪汪·稳重"), ("dog3", "汪！汪！·短促"), ("dog4", "呜汪·低沉"),
            ("dog5", "嗷呜～·嚎叫"), ("dog6", "连串·兴奋"), ("dog7", "远处·街上的狗"), ("dog8", "凶凶·吵架")],
    "cat": [("cat1", "喵～·普通"), ("cat2", "咪～·小母猫高音"), ("cat3", "喵呜·低沉"), ("cat4", "喵——·暹罗长音"),
            ("cat5", "喵↘·撒娇"), ("cat6", "喵·老录音"), ("cat7", "呼噜呼噜"), ("cat8", "喵喵·要吃的")],
}
KIND_NAME = {"cat": "猫", "dog": "狗"}


def default_lines(kind, name):
    if kind == "dog":
        return ["汪！汪汪！（翻译：去喝水）", "摇尾巴中……等你喝完水陪我玩！", f"{name}把水碗推到你面前了。"]
    return ["喵～该喝水啦！", "本喵盯着你呢，快去喝一口！", f"{name}提醒：多喝水皮肤好！"]


DEFAULT_PETS = [
    {"id": "pipi", "name": "皮皮", "kind": "cat", "breed": "狸花猫", "avatar": "builtin:pipi", "sound": "lib:cat1",
     "lines": ["喵～该喝水啦！", "本喵盯着你呢，快去喝一口！", "喝完水再摸我。"]},
    {"id": "shafa", "name": "沙发", "kind": "cat", "breed": "黑猫", "avatar": "builtin:shafa", "sound": "lib:cat3",
     "lines": ["……（沙发冷冷地看着你的空杯子）", "喝水。现在。", "你不喝我就躺你键盘上。"]},
    {"id": "xiaojizai", "name": "小鸡仔", "kind": "cat", "breed": "橘白猫", "avatar": "builtin:xiaojizai", "sound": "lib:cat2",
     "lines": ["叽叽！不对，喵喵！喝水时间到！", "张开爪爪：抱抱之前先喝水～", "小鸡仔提醒：多喝水皮肤好！"]},
    {"id": "plato", "name": "柏拉图", "kind": "dog", "breed": "狗狗", "avatar": "builtin:plato", "sound": "lib:dog1",
     "lines": ["汪！汪汪！（翻译：去喝水）", "柏拉图说：未经喝水的人生不值得过。", "摇尾巴中……等你喝完水陪我玩！"]},
]

DEFAULTS = {"interval": 45, "goal": 8, "start": "08:00", "end": "22:00",
            "sound": True, "fullscreen": False, "autostart": True, "history": {}}

BG = "#F4F9FF"
FONT = "Microsoft YaHei" if IS_WIN else ("PingFang SC" if IS_MAC else "TkDefaultFont")


# ---------------- 设置 ----------------
def today():
    return dt.date.today().isoformat()


def load_settings():
    s = json.loads(json.dumps(DEFAULTS))
    try:
        with open(SETTINGS_FILE, encoding="utf-8") as f:
            s.update(json.load(f))
    except Exception:
        pass
    # 兼容第一版的设置文件
    if "count" in s and s.get("date"):
        s["history"].setdefault(s["date"], s["count"])
    for k in ("count", "date"):
        s.pop(k, None)
    if not s.get("pets"):
        s["pets"] = json.loads(json.dumps(DEFAULT_PETS))
    return s


def save_settings(s):
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(s, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


# ---------------- 开机自启（Windows：注册表启动项；苹果：登录项 LaunchAgent） ----------------
def launch_command():
    if FROZEN:
        return f'"{sys.executable}" --tray'
    pyw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
    exe = pyw if os.path.exists(pyw) else sys.executable
    return f'"{exe}" "{os.path.abspath(__file__)}" --tray'


def mac_app_path():
    """打包后的 .app 路径（…/喝水提醒.app）"""
    p = os.path.abspath(sys.executable)
    while p != "/" and not p.endswith(".app"):
        p = os.path.dirname(p)
    return p if p.endswith(".app") else None


def set_autostart(on):
    if NO_AUTOSTART:
        return
    if IS_WIN:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
            if on:
                winreg.SetValueEx(k, APP_NAME, 0, winreg.REG_SZ, launch_command())
            else:
                try:
                    winreg.DeleteValue(k, APP_NAME)
                except FileNotFoundError:
                    pass
    elif IS_MAC:
        app = mac_app_path() if FROZEN else None
        # 只在装进“应用程序”文件夹后才设开机启动，避免指向安装盘或下载文件夹
        installed = bool(app) and (app.startswith("/Applications/")
                                   or app.startswith(os.path.expanduser("~/Applications/")))
        if on and installed:
            import plistlib
            os.makedirs(os.path.dirname(MAC_AGENT), exist_ok=True)
            with open(MAC_AGENT, "wb") as f:
                plistlib.dump({"Label": "com.pets.water-reminder",
                               "ProgramArguments": ["/usr/bin/open", "-g", "-a", app, "--args", "--tray"],
                               "RunAtLoad": True}, f)
        elif not on and os.path.exists(MAC_AGENT):
            os.remove(MAC_AGENT)


# ---------------- 声音 / 图片 ----------------
def sound_path(ref):
    """lib:dog1 → 内置声音；file:xxx.wav → 用户自己导入的声音"""
    if not ref:
        return None
    kind, _, name = ref.partition(":")
    if kind == "lib":
        return os.path.join(RES_DIR, "sounds", "lib", name + ".wav")
    if kind == "file":
        return os.path.join(DATA_DIR, "sounds", name)
    return None


def play_file(path):
    if not path or not os.path.exists(path):
        if winsound:
            winsound.MessageBeep(winsound.MB_ICONASTERISK)
        return
    if IS_WIN:
        if path.lower().endswith(".wav"):
            winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC)
        else:  # mp3 / m4a 用 Windows 自带的媒体接口播放
            import ctypes
            mci = ctypes.windll.winmm.mciSendStringW
            mci("close petsound", None, 0, 0)
            mci(f'open "{path}" type mpegvideo alias petsound', None, 0, 0)
            mci("play petsound", None, 0, 0)
    elif IS_MAC:
        subprocess.Popen(["afplay", path])


def play_pet_sound(pet):
    play_file(sound_path(pet.get("sound")))


def circle_crop(im, size):
    im = im.convert("RGB").resize((size, size), Image.LANCZOS)
    from PIL import ImageDraw
    m = Image.new("L", (size * 4, size * 4), 0)
    ImageDraw.Draw(m).ellipse((0, 0, size * 4 - 1, size * 4 - 1), fill=255)
    out = Image.new("RGBA", (size, size))
    out.paste(im, (0, 0), m.resize((size, size), Image.LANCZOS))
    return out


def pet_pil(pet, size):
    """宠物头像（圆形）。没有照片时画一个带颜色的圆"""
    if Image is None:
        return None
    ref = pet.get("avatar", "")
    kind, _, name = ref.partition(":")
    path = None
    if kind == "builtin":
        path = os.path.join(RES_DIR, "pets", name + ".png")
    elif kind == "file":
        path = os.path.join(DATA_DIR, "avatars", name)
    try:
        if path and os.path.exists(path):
            return Image.open(path).convert("RGBA").resize((size, size), Image.LANCZOS)
    except Exception:
        pass
    from PIL import ImageDraw
    color = "#FFC078" if pet.get("kind") == "cat" else "#D8B48A"
    im = Image.new("RGBA", (size * 4, size * 4))
    ImageDraw.Draw(im).ellipse((0, 0, size * 4 - 1, size * 4 - 1), fill=color)
    return im.resize((size, size), Image.LANCZOS)


def mix(c1, c2, t):
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(int(x + (y - x) * t) for x, y in zip(a, b))


def status_color(frac):
    """剩余时间比例 → 颜色：蓝（还早）→ 橙（快到了）→ 红（该喝了）"""
    if frac > 0.5:
        return mix("#FFA94D", "#4DABF7", (frac - 0.5) * 2)
    return mix("#FA5252", "#FFA94D", frac * 2)


# ---------------- 主程序 ----------------
class App:
    def __init__(self, root, start_hidden=False):
        self.root = root
        self.s = load_settings()
        self.running = True
        self.remaining = self.s["interval"] * 60
        self.popup = None
        self.msg_ticks = 0
        self.history_win = None
        self.tray = None
        self.jobs = queue.Queue()  # 托盘等后台线程把要做的事放这里，主线程来做
        self.imgs = {}  # tk 图片要留着引用，不然会被回收
        self.pet_win = None
        self.next_pet_id = random.choice(self.s["pets"])["id"]

        root.title("喝水提醒")
        root.configure(bg=BG)
        root.resizable(False, False)

        self.build_ui()
        self.refresh_count()

        self.start_tray()
        # 点 × 只是把窗口藏起来，程序继续计时：
        # Windows 在右下角托盘；苹果在程序坞，点程序坞图标再打开，⌘Q 退出
        can_hide = bool(self.tray) or IS_MAC
        root.protocol("WM_DELETE_WINDOW", self.hide_window if can_hide else self.quit)
        if IS_MAC:
            root.createcommand("::tk::mac::ReopenApplication", self.show_window)
            root.createcommand("::tk::mac::Quit", self.quit)
        if start_hidden and can_hide:
            root.withdraw()
        if self.s["autostart"]:
            self.try_autostart(True)
        self.listen_single_instance()
        self.tick()
        self.poll_jobs()

    # ----- 宠物 -----
    @property
    def pets(self):
        return self.s["pets"]

    def photo(self, pet, size):
        key = (pet["id"], pet.get("avatar"), size)
        if key not in self.imgs:
            im = pet_pil(pet, size)
            self.imgs[key] = ImageTk.PhotoImage(im) if im else None
        return self.imgs[key]

    def next_pet(self):
        ids = [p["id"] for p in self.pets]
        if self.next_pet_id not in ids:
            self.next_pet_id = random.choice(ids)
        return next(p for p in self.pets if p["id"] == self.next_pet_id)

    def pets_changed(self):
        save_settings(self.s)
        self.render_pets()
        self.update_timer()
        if self.tray:
            try:
                self.tray.icon = pet_pil(self.pets[0], 64)
            except Exception:
                pass

    def render_pets(self):
        for w in self.pets_frame.winfo_children():
            w.destroy()
        n = len(self.pets)
        size = 72 if n <= 4 else 58
        cols = n if n <= 4 else 4
        for i, pet in enumerate(self.pets):
            f = tk.Frame(self.pets_frame, bg=BG)
            f.grid(row=i // cols, column=i % cols, padx=8, pady=2)
            img = tk.Label(f, image=self.photo(pet, size), bg=BG, cursor="hand2")
            img.pack()
            img.bind("<Button-1>", lambda e, p=pet: play_pet_sound(p))  # 点头像听叫声
            tk.Label(f, text=pet["name"], font=(FONT, 11, "bold"), bg=BG).pack()
            tk.Label(f, text=pet.get("breed") or KIND_NAME[pet["kind"]], font=(FONT, 9), bg=BG, fg="#868E96").pack()

    def open_pets(self):
        if self.pet_win is not None and self.pet_win.win.winfo_exists():
            self.pet_win.win.lift()
            return
        self.pet_win = PetManager(self)

    # ----- 今日杯数 -----
    @property
    def count(self):
        return self.s["history"].get(today(), 0)

    # ----- 主界面 -----
    def build_ui(self):
        r = self.root
        tk.Label(r, text="今天也要好好喝水哦", font=(FONT, 16, "bold"), bg=BG, fg="#1C7ED6").pack(pady=(14, 6))

        self.pets_frame = tk.Frame(r, bg=BG)
        self.pets_frame.pack(padx=16)
        self.render_pets()
        hint = tk.Frame(r, bg=BG)
        hint.pack()
        tk.Label(hint, text="点头像听叫声", font=(FONT, 9), bg=BG, fg="#ADB5BD").pack(side="left")
        tk.Button(hint, text="🐾 我的宠物（换头像/名字/声音）", font=(FONT, 10), command=self.open_pets).pack(side="left", padx=8)

        self.timer_box = tk.Label(r, text="", font=(FONT, 26, "bold"), fg="white", bg="#4DABF7", width=14, pady=8)
        self.timer_box.pack(pady=(10, 2), padx=16)
        self.timer_hint = tk.Label(r, text="", font=(FONT, 10), bg=BG, fg="#495057")
        self.timer_hint.pack()

        prog = tk.Frame(r, bg=BG)
        prog.pack(pady=(10, 0), padx=16, fill="x")
        self.count_label = tk.Label(prog, text="", font=(FONT, 11), bg=BG)
        self.count_label.pack(anchor="w")
        style = ttk.Style()
        style.theme_use("default")
        style.configure("Water.Horizontal.TProgressbar", troughcolor="#DEE2E6", background="#339AF0", thickness=14)
        self.bar = ttk.Progressbar(prog, style="Water.Horizontal.TProgressbar", length=380, mode="determinate")
        self.bar.pack(fill="x", pady=4)

        btns = tk.Frame(r, bg=BG)
        btns.pack(pady=8)
        tk.Button(btns, text="💧 我喝了一杯", font=(FONT, 11), command=self.drank, width=11).grid(row=0, column=0, padx=3)
        self.pause_btn = tk.Button(btns, text="暂停", font=(FONT, 11), command=self.toggle, width=5)
        self.pause_btn.grid(row=0, column=1, padx=3)
        tk.Button(btns, text="试试弹窗", font=(FONT, 11), command=self.show_popup, width=7).grid(row=0, column=2, padx=3)
        tk.Button(btns, text="📊 记录", font=(FONT, 11), command=self.show_history, width=6).grid(row=0, column=3, padx=3)

        st = tk.LabelFrame(r, text=" 设置 ", font=(FONT, 10), bg=BG, padx=10, pady=6)
        st.pack(padx=16, pady=(4, 14), fill="x")
        self.v_interval = tk.IntVar(value=self.s["interval"])
        self.v_goal = tk.IntVar(value=self.s["goal"])
        self.v_start = tk.StringVar(value=self.s["start"])
        self.v_end = tk.StringVar(value=self.s["end"])
        self.v_sound = tk.BooleanVar(value=self.s["sound"])
        self.v_full = tk.BooleanVar(value=self.s["fullscreen"])
        self.v_auto = tk.BooleanVar(value=self.s["autostart"])

        def lab(t, rr, c, side="e"):
            tk.Label(st, text=t, bg=BG, font=(FONT, 10)).grid(row=rr, column=c, sticky=side, pady=2, padx=2)

        lab("每隔", 0, 0)
        tk.Spinbox(st, from_=1, to=240, textvariable=self.v_interval, width=5).grid(row=0, column=1, sticky="w")
        lab("分钟提醒一次", 0, 2, "w")
        lab("每天目标", 1, 0)
        tk.Spinbox(st, from_=1, to=20, textvariable=self.v_goal, width=5).grid(row=1, column=1, sticky="w")
        lab("杯", 1, 2, "w")
        lab("提醒时段", 2, 0)
        tk.Entry(st, textvariable=self.v_start, width=6).grid(row=2, column=1, sticky="w")
        end_row = tk.Frame(st, bg=BG)
        end_row.grid(row=2, column=2, columnspan=2, sticky="w")
        tk.Label(end_row, text="到", bg=BG).pack(side="left", padx=2)
        tk.Entry(end_row, textvariable=self.v_end, width=6).pack(side="left")
        checks = tk.Frame(st, bg=BG)
        checks.grid(row=3, column=0, columnspan=4, sticky="w", pady=(4, 0))
        tk.Checkbutton(checks, text="播放宠物叫声", variable=self.v_sound, bg=BG).grid(row=0, column=0, sticky="w")
        tk.Checkbutton(checks, text="全屏强力提醒", variable=self.v_full, bg=BG).grid(row=0, column=1, sticky="w", padx=8)
        tk.Checkbutton(checks, text="开机自动启动", variable=self.v_auto, bg=BG).grid(row=1, column=0, sticky="w")
        tk.Button(checks, text="保存设置", command=self.apply_settings).grid(row=1, column=1, sticky="e", padx=8)

    def apply_settings(self):
        try:
            self.s["interval"] = max(1, int(self.v_interval.get()))
            self.s["goal"] = max(1, int(self.v_goal.get()))
        except (tk.TclError, ValueError):
            return
        for key, var in (("start", self.v_start), ("end", self.v_end)):
            try:
                dt.datetime.strptime(var.get().strip(), "%H:%M")
                self.s[key] = var.get().strip()
            except ValueError:
                var.set(self.s[key])
        self.s["sound"] = bool(self.v_sound.get())
        self.s["fullscreen"] = bool(self.v_full.get())
        self.s["autostart"] = bool(self.v_auto.get())
        self.try_autostart(self.s["autostart"])
        save_settings(self.s)
        self.remaining = self.s["interval"] * 60
        self.refresh_count()
        self.timer_hint.config(text="设置已保存，重新开始计时 ✓")
        self.msg_ticks = 3

    def try_autostart(self, on):
        try:
            set_autostart(on)
        except Exception:
            pass

    def in_active_hours(self):
        now = dt.datetime.now().strftime("%H:%M")
        a, b = self.s["start"], self.s["end"]
        return a <= now <= b if a <= b else (now >= a or now <= b)

    # ----- 计时 -----
    def tick(self):
        if self.running and self.popup is None:
            self.remaining -= 1
            if self.remaining <= 0:
                if self.in_active_hours():
                    self.show_popup()
                self.remaining = self.s["interval"] * 60
        self.update_timer()
        self.root.after(1000, self.tick)

    def time_text(self):
        m, sec = divmod(max(0, self.remaining), 60)
        return f"{m:02d}:{sec:02d}"

    def update_timer(self):
        total = self.s["interval"] * 60
        if not self.running:
            self.timer_box.config(text="已暂停 ⏸", bg="#ADB5BD")
            tray_text = "喝水提醒：已暂停"
        else:
            self.timer_box.config(text=self.time_text(), bg=status_color(self.remaining / total))
            tray_text = f"喝水提醒：还有 {self.time_text()}  今天 {self.count}/{self.s['goal']} 杯"
            name = self.next_pet()["name"]
            if not self.in_active_hours():
                hint = f"现在不在提醒时段（{self.s['start']}–{self.s['end']}），大家都睡了 💤"
            else:
                hint = f"下一次由 {name} 来提醒你"
            if self.msg_ticks > 0:
                self.msg_ticks -= 1
            else:
                self.timer_hint.config(text=hint)
        if self.tray:
            try:
                self.tray.title = tray_text  # 鼠标移到托盘图标上就能看到倒计时
            except Exception:
                pass

    def toggle(self):
        self.running = not self.running
        self.pause_btn.config(text="暂停" if self.running else "继续")
        self.update_timer()
        if self.tray:
            self.tray.update_menu()

    def drank(self):
        h = self.s["history"]
        h[today()] = h.get(today(), 0) + 1
        # 只保留最近 60 天
        for d in sorted(h)[:-60]:
            del h[d]
        save_settings(self.s)
        self.remaining = self.s["interval"] * 60
        self.refresh_count()

    def refresh_count(self):
        c, g = self.count, self.s["goal"]
        text = f"今天喝了 {c} / {g} 杯"
        if c >= g:
            text += "  🎉 达标啦！四个小家伙为你鼓掌"
        self.count_label.config(text=text)
        self.bar.config(maximum=g, value=min(c, g))
        if self.history_win is not None and self.history_win.winfo_exists():
            self.draw_history()

    # ----- 喝水记录 -----
    def show_history(self):
        if self.history_win is not None and self.history_win.winfo_exists():
            self.history_win.lift()
            return
        w = tk.Toplevel(self.root)
        w.title("最近 7 天喝水记录")
        w.configure(bg=BG)
        w.resizable(False, False)
        self.history_win = w
        self.hist_canvas = tk.Canvas(w, width=460, height=280, bg="white", highlightthickness=0)
        self.hist_canvas.pack(padx=14, pady=(14, 6))
        self.hist_label = tk.Label(w, text="", font=(FONT, 10), bg=BG, fg="#495057")
        self.hist_label.pack(pady=(0, 12))
        self.draw_history()

    def draw_history(self):
        c = self.hist_canvas
        c.delete("all")
        goal = self.s["goal"]
        days = [dt.date.today() - dt.timedelta(days=i) for i in range(6, -1, -1)]
        vals = [self.s["history"].get(d.isoformat(), 0) for d in days]
        top = max(goal, max(vals), 1)
        x0, y0, h, bw, gap = 40, 230, 180, 44, 14
        y_goal = y0 - goal / top * h
        c.create_line(x0 - 6, y_goal, x0 + 7 * (bw + gap), y_goal, fill="#40C057", dash=(4, 3))
        c.create_text(x0 - 10, y_goal, text=f"目标{goal}", anchor="e", fill="#2B8A3E", font=(FONT, 8))
        weekday = "一二三四五六日"
        for i, (d, v) in enumerate(zip(days, vals)):
            x = x0 + i * (bw + gap)
            y = y0 - v / top * h
            color = "#339AF0" if v >= goal else "#A5D8FF"
            if v:
                c.create_rectangle(x, y, x + bw, y0, fill=color, outline="")
            c.create_text(x + bw / 2, y - 10, text=str(v), font=(FONT, 10, "bold"), fill="#1C7ED6")
            label = "今天" if i == 6 else f"周{weekday[d.weekday()]}"
            c.create_text(x + bw / 2, y0 + 14, text=label, font=(FONT, 9), fill="#495057")
            c.create_text(x + bw / 2, y0 + 30, text=d.strftime("%m/%d"), font=(FONT, 8), fill="#ADB5BD")
        c.create_line(x0 - 6, y0, x0 + 7 * (bw + gap), y0, fill="#868E96")
        hit = sum(v >= goal for v in vals)
        self.hist_label.config(text=f"7 天共喝 {sum(vals)} 杯，平均每天 {sum(vals) / 7:.1f} 杯，{hit} 天达标（深蓝色是达标的天）")

    # ----- 弹窗 -----
    def show_popup(self):
        if self.popup is not None:
            self.popup.lift()
            return
        pet = self.next_pet()
        others = [p["id"] for p in self.pets if p["id"] != pet["id"]] or [pet["id"]]
        self.next_pet_id = random.choice(others)
        name = pet["name"]
        lines = [l for l in pet.get("lines", []) if l.strip()] or default_lines(pet["kind"], name)
        full = self.s["fullscreen"]

        p = tk.Toplevel(self.root)
        self.popup = p
        p.title(f"{name} 提醒你喝水")
        p.attributes("-topmost", True)
        p.resizable(False, False)
        # 全屏模式下点 × 关不掉，只能点按钮
        p.protocol("WM_DELETE_WINDOW", (lambda: None) if full else (lambda: self.close_popup(False)))

        bg = "#E7F5FF"
        if full:
            p.overrideredirect(True)
            p.geometry(f"{p.winfo_screenwidth()}x{p.winfo_screenheight()}+0+0")
            frame = tk.Frame(p, bg=bg, highlightthickness=16, highlightbackground="#FA5252")
            frame.pack(fill="both", expand=True)
            inner = tk.Frame(frame, bg=bg)
            inner.place(relx=0.5, rely=0.45, anchor="center")
            img, f_name, f_line, f_btn, wrap = self.photo(pet, 280), 30, 24, 18, 800
        else:
            frame = tk.Frame(p, bg=bg, highlightthickness=8, highlightbackground="#FA5252")
            frame.pack(fill="both", expand=True)
            inner = frame
            img, f_name, f_line, f_btn, wrap = self.photo(pet, 150), 14, 13, 12, 300

        if img:
            tk.Label(inner, image=img, bg=bg).pack(pady=(18, 6), padx=40)
        tk.Label(inner, text=f"{name}：", font=(FONT, f_name, "bold"), bg=bg, fg="#1C7ED6").pack()
        tk.Label(inner, text=random.choice(lines), font=(FONT, f_line), bg=bg, wraplength=wrap).pack(padx=20, pady=(2, 12))
        if full:
            tk.Label(inner, text=f"今天已经喝了 {self.count} / {self.s['goal']} 杯", font=(FONT, 14), bg=bg, fg="#495057").pack(pady=(0, 16))
        b = tk.Frame(inner, bg=bg)
        b.pack(pady=(0, 18))
        tk.Button(b, text="💧 喝好了", font=(FONT, f_btn, "bold"), width=10,
                  command=lambda: self.close_popup(True)).grid(row=0, column=0, padx=6)
        tk.Button(b, text="等 5 分钟", font=(FONT, f_btn), width=10,
                  command=self.snooze).grid(row=0, column=1, padx=6)

        if not full:
            p.update_idletasks()
            w, h = p.winfo_width(), p.winfo_height()
            p.geometry(f"+{(p.winfo_screenwidth() - w) // 2}+{(p.winfo_screenheight() - h) // 3}")
        p.lift()
        p.focus_force()

        if self.s["sound"]:
            play_pet_sound(pet)
        self.flash(frame, 0)

    def flash(self, frame, n):
        if self.popup is None or not frame.winfo_exists():
            return
        frame.config(highlightbackground="#FA5252" if n % 2 == 0 else "#4DABF7")
        self.root.after(500, self.flash, frame, n + 1)

    def close_popup(self, drank):
        if self.popup is not None:
            self.popup.destroy()
            self.popup = None
        if drank:
            self.drank()
        else:
            self.remaining = self.s["interval"] * 60

    def snooze(self):
        self.close_popup(False)
        self.remaining = 5 * 60

    # ----- 托盘 -----
    def poll_jobs(self):
        while not self.jobs.empty():
            try:
                self.jobs.get_nowait()()
            except Exception:
                pass
        if self.root.winfo_exists():
            self.root.after(150, self.poll_jobs)

    def start_tray(self):
        if pystray is None or Image is None or not IS_WIN:
            return
        icon_img = pet_pil(self.pets[0], 64) or Image.new("RGBA", (64, 64), "#339AF0")
        later = lambda f: (lambda icon, item: self.jobs.put(f))
        menu = pystray.Menu(
            pystray.MenuItem("打开主窗口", later(self.show_window), default=True),
            pystray.MenuItem("我喝了一杯", later(self.drank)),
            pystray.MenuItem(lambda item: "继续提醒" if not self.running else "暂停提醒", later(self.toggle)),
            pystray.MenuItem("喝水记录", later(lambda: (self.show_window(), self.show_history()))),
            pystray.MenuItem("我的宠物", later(lambda: (self.show_window(), self.open_pets()))),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("卸载…", later(lambda: win_uninstall(self))),
            pystray.MenuItem("退出", later(self.quit)),
        )
        self.tray = pystray.Icon("water", icon_img, "喝水提醒", menu)
        self.tray.run_detached()

    def hide_window(self):
        first = not self.s.get("tray_tip_shown")
        if first and IS_MAC:
            from tkinter import messagebox
            messagebox.showinfo(APP_NAME, "窗口先藏起来啦，皮皮它们还在帮你计时～\n\n"
                                "点下面程序坞里的图标可以再打开，按 ⌘Q 才是真的退出。", parent=self.root)
        self.root.withdraw()
        if first:
            if self.tray:
                try:
                    self.tray.notify("我还在右下角帮你计时哦～右键图标可以退出。", APP_NAME)
                except Exception:
                    pass
            self.s["tray_tip_shown"] = True
            save_settings(self.s)

    def show_window(self):
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

    def quit(self):
        save_settings(self.s)
        if self.tray:
            try:
                self.tray.stop()
            except Exception:
                pass
        self.root.destroy()

    # ----- 只开一个程序：再次双击时把已开的窗口叫出来 -----
    def listen_single_instance(self):
        srv = getattr(self.root, "_single_srv", None)
        if srv is None:
            return

        def loop():
            while True:
                try:
                    conn, _ = srv.accept()
                    conn.settimeout(1)
                    try:
                        msg = conn.recv(16)
                    except OSError:
                        msg = b""
                    conn.close()
                    self.jobs.put(self.quit if msg == b"quit" else self.show_window)
                except Exception:
                    break

        threading.Thread(target=loop, daemon=True).start()


# ---------------- 我的宠物：列表 ----------------
class PetManager:
    def __init__(self, app):
        self.app = app
        w = self.win = tk.Toplevel(app.root)
        w.title("我的宠物")
        w.configure(bg=BG)
        w.resizable(False, False)
        self.imgs = []
        self.render()

    def render(self):
        w = self.win
        for c in w.winfo_children():
            c.destroy()
        self.imgs.clear()
        pets = self.app.pets
        tk.Label(w, text="我的宠物", font=(FONT, 15, "bold"), bg=BG, fg="#1C7ED6").pack(pady=(14, 0))
        tk.Label(w, text=f"可以放 1～{MAX_PETS} 只，现在有 {len(pets)} 只。到点时它们轮流来提醒你。",
                 font=(FONT, 10), bg=BG, fg="#868E96").pack(pady=(2, 8))
        box = tk.Frame(w, bg=BG)
        box.pack(padx=16, fill="x")
        for i, pet in enumerate(pets):
            row = tk.Frame(box, bg="white", highlightthickness=1, highlightbackground="#DEE2E6")
            row.pack(fill="x", pady=3)
            ph = self.app.photo(pet, 48)
            img = tk.Label(row, image=ph, bg="white", cursor="hand2")
            img.pack(side="left", padx=8, pady=6)
            img.bind("<Button-1>", lambda e, p=pet: play_pet_sound(p))
            info = tk.Frame(row, bg="white")
            info.pack(side="left", fill="x", expand=True)
            tk.Label(info, text=pet["name"], font=(FONT, 12, "bold"), bg="white").pack(anchor="w")
            tk.Label(info, text=f'{pet.get("breed") or KIND_NAME[pet["kind"]]} · 叫声：{sound_label(pet.get("sound"))}',
                     font=(FONT, 9), bg="white", fg="#868E96").pack(anchor="w")
            ops = tk.Frame(row, bg="white")
            ops.pack(side="right", padx=6)
            tk.Button(ops, text="▶", width=2, command=lambda p=pet: play_pet_sound(p)).pack(side="left", padx=1)
            tk.Button(ops, text="↑", width=2, state="normal" if i else "disabled",
                      command=lambda i=i: self.move(i)).pack(side="left", padx=1)
            tk.Button(ops, text="编辑", command=lambda p=pet: PetEditor(self, p)).pack(side="left", padx=1)
            tk.Button(ops, text="删除", state="normal" if len(pets) > 1 else "disabled",
                      command=lambda p=pet: self.delete(p)).pack(side="left", padx=1)
        bottom = tk.Frame(w, bg=BG)
        bottom.pack(pady=12)
        full = len(pets) >= MAX_PETS
        tk.Button(bottom, text="+ 添加一只猫", state="disabled" if full else "normal",
                  command=lambda: self.add("cat")).pack(side="left", padx=4)
        tk.Button(bottom, text="+ 添加一只狗", state="disabled" if full else "normal",
                  command=lambda: self.add("dog")).pack(side="left", padx=4)
        tk.Button(bottom, text="完成", width=6, command=w.destroy).pack(side="left", padx=12)
        if full:
            tk.Label(w, text=f"最多 {MAX_PETS} 只哦", font=(FONT, 9), bg=BG, fg="#FA5252").pack(pady=(0, 8))

    def changed(self):
        self.app.pets_changed()
        self.render()

    def move(self, i):
        p = self.app.pets
        p[i - 1], p[i] = p[i], p[i - 1]
        self.changed()

    def delete(self, pet):
        from tkinter import messagebox
        if len(self.app.pets) <= 1:
            return
        if not messagebox.askyesno("删除", f"确定把「{pet['name']}」从列表里删掉吗？", parent=self.win):
            return
        self.app.pets.remove(pet)
        self.changed()

    def add(self, kind):
        if len(self.app.pets) >= MAX_PETS:
            return
        used = {p.get("sound") for p in self.app.pets}
        lib = [f"lib:{k}" for k, _ in SOUND_LIB[kind]]
        sound = next((x for x in lib if x not in used), lib[0])
        name = "新猫猫" if kind == "cat" else "新狗狗"
        pet = {"id": f"pet{int(dt.datetime.now().timestamp() * 1000)}", "name": name, "kind": kind,
               "breed": "", "avatar": "", "sound": sound, "lines": default_lines(kind, name)}
        PetEditor(self, pet, is_new=True)


def sound_label(ref):
    kind, _, name = (ref or "").partition(":")
    if kind == "lib":
        for k in SOUND_LIB.values():
            for key, label in k:
                if key == name:
                    return label
    if kind == "file":
        return "自己的录音"
    return "无"


# ---------------- 我的宠物：编辑一只 ----------------
class PetEditor:
    def __init__(self, manager, pet, is_new=False):
        self.m, self.app, self.pet, self.is_new = manager, manager.app, pet, is_new
        self.avatar = pet.get("avatar", "")
        self.new_avatar_img = None  # 新裁好的头像（PIL），保存时才写文件
        self.sound = pet.get("sound", "")
        self.new_sound_src = None  # 新选的录音文件路径，保存时才复制
        w = self.win = tk.Toplevel(manager.win)
        w.title("添加宠物" if is_new else f"编辑 · {pet['name']}")
        w.configure(bg=BG)
        w.resizable(False, False)
        w.transient(manager.win)

        top = tk.Frame(w, bg=BG)
        top.pack(padx=18, pady=(16, 6), fill="x")
        left = tk.Frame(top, bg=BG)
        left.pack(side="left", padx=(0, 16))
        self.avatar_label = tk.Label(left, bg=BG)
        self.avatar_label.pack()
        tk.Button(left, text="📷 换照片", command=self.pick_photo).pack(pady=(6, 0))

        form = tk.Frame(top, bg=BG)
        form.pack(side="left", fill="x", expand=True)
        self.v_name = tk.StringVar(value=pet["name"])
        self.v_breed = tk.StringVar(value=pet.get("breed", ""))
        self.v_kind = tk.StringVar(value=pet["kind"])

        def lab(t, r):
            tk.Label(form, text=t, bg=BG, font=(FONT, 10)).grid(row=r, column=0, sticky="e", pady=4, padx=(0, 6))

        lab("名字", 0)
        tk.Entry(form, textvariable=self.v_name, width=16).grid(row=0, column=1, columnspan=2, sticky="w")
        lab("是", 1)
        kf = tk.Frame(form, bg=BG)
        kf.grid(row=1, column=1, columnspan=2, sticky="w")
        tk.Radiobutton(kf, text="猫", value="cat", variable=self.v_kind, bg=BG, command=self.kind_changed).pack(side="left")
        tk.Radiobutton(kf, text="狗", value="dog", variable=self.v_kind, bg=BG, command=self.kind_changed).pack(side="left")
        lab("品种/描述", 2)
        tk.Entry(form, textvariable=self.v_breed, width=16).grid(row=2, column=1, columnspan=2, sticky="w")
        lab("叫声", 3)
        self.v_sound = tk.StringVar()
        self.sound_box = ttk.Combobox(form, textvariable=self.v_sound, state="readonly", width=16)
        self.sound_box.grid(row=3, column=1, sticky="w")
        self.sound_box.bind("<<ComboboxSelected>>", self.sound_picked)
        tk.Button(form, text="▶ 试听", command=self.preview).grid(row=3, column=2, sticky="w", padx=4)
        tk.Button(form, text="🎙 用自己的录音…", command=self.pick_sound).grid(row=4, column=1, columnspan=2, sticky="w")
        tk.Label(form, text="支持 wav / mp3 / m4a", bg=BG, fg="#ADB5BD", font=(FONT, 8)).grid(row=5, column=1, columnspan=2, sticky="w")

        tk.Label(w, text="提醒台词（每行一句，随机挑一句说）", bg=BG, font=(FONT, 10)).pack(anchor="w", padx=18, pady=(6, 2))
        self.lines = tk.Text(w, width=44, height=4, font=(FONT, 10), wrap="word")
        self.lines.pack(padx=18)
        self.lines.insert("1.0", "\n".join(pet.get("lines", [])))

        btns = tk.Frame(w, bg=BG)
        btns.pack(pady=14)
        tk.Button(btns, text="保存", width=8, font=(FONT, 11, "bold"), command=self.save).pack(side="left", padx=6)
        tk.Button(btns, text="取消", width=8, font=(FONT, 11), command=w.destroy).pack(side="left", padx=6)

        self.refresh_avatar()
        self.fill_sounds()
        w.grab_set()

    # 头像
    def refresh_avatar(self):
        if self.new_avatar_img is not None:
            im = self.new_avatar_img.resize((110, 110), Image.LANCZOS)
        else:
            im = pet_pil(dict(self.pet, avatar=self.avatar, kind=self.v_kind.get()), 110)
        self._ph = ImageTk.PhotoImage(im)
        self.avatar_label.config(image=self._ph)

    def pick_photo(self):
        from tkinter import filedialog, messagebox
        types = [("照片", "*.jpg *.jpeg *.png *.heic *.HEIC *.JPG *.JPEG *.PNG *.webp *.bmp"), ("所有文件", "*.*")]
        path = filedialog.askopenfilename(parent=self.win, title="选一张宠物照片", filetypes=types)
        if not path:
            return
        try:
            from PIL import ImageOps
            im = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
        except Exception:
            messagebox.showerror("打不开", "这张图片打不开，换一张 jpg 或 png 试试。", parent=self.win)
            return
        CropDialog(self.win, im, self.cropped)

    def cropped(self, im):
        self.new_avatar_img = circle_crop(im, 256)
        self.refresh_avatar()

    # 声音
    def fill_sounds(self):
        kind = self.v_kind.get()
        self.options = [(f"lib:{k}", label) for k, label in SOUND_LIB[kind]]
        if self.new_sound_src or self.sound.startswith("file:"):
            self.options.insert(0, ("__own__", "自己的录音"))
        self.sound_box["values"] = [label for _, label in self.options]
        cur = "__own__" if (self.new_sound_src or self.sound.startswith("file:")) else self.sound
        idx = next((i for i, (k, _) in enumerate(self.options) if k == cur), None)
        if idx is None:
            idx = next(i for i, (k, _) in enumerate(self.options) if k != "__own__")
            self.sound = self.options[idx][0]
        self.sound_box.current(idx)

    def kind_changed(self):
        if self.sound.startswith("lib:") and not self.sound[4:].startswith(self.v_kind.get()):
            self.sound = f"lib:{SOUND_LIB[self.v_kind.get()][0][0]}"
        if self.avatar == "" and self.new_avatar_img is None:
            self.refresh_avatar()
        self.fill_sounds()

    def sound_picked(self, _=None):
        key = self.options[self.sound_box.current()][0]
        if key != "__own__":
            self.sound = key
            self.new_sound_src = None
        self.preview()

    def preview(self):
        if self.sound_box.current() >= 0 and self.options[self.sound_box.current()][0] == "__own__":
            play_file(self.new_sound_src or sound_path(self.sound))
        else:
            play_file(sound_path(self.sound))

    def pick_sound(self):
        from tkinter import filedialog
        types = [("录音", "*.wav *.mp3 *.m4a *.WAV *.MP3 *.M4A"), ("所有文件", "*.*")]
        path = filedialog.askopenfilename(parent=self.win, title="选一段叫声录音", filetypes=types)
        if not path:
            return
        self.new_sound_src = path
        self.fill_sounds()
        self.preview()

    # 保存
    def save(self):
        from tkinter import messagebox
        import shutil
        name = self.v_name.get().strip()
        if not name:
            messagebox.showwarning("还没起名字", "给它起个名字吧～", parent=self.win)
            return
        pet = self.pet
        pid = pet["id"]
        stamp = int(dt.datetime.now().timestamp())
        if self.new_avatar_img is not None:
            os.makedirs(os.path.join(DATA_DIR, "avatars"), exist_ok=True)
            fn = f"{pid}-{stamp}.png"
            self.new_avatar_img.save(os.path.join(DATA_DIR, "avatars", fn))
            self.avatar = f"file:{fn}"
        if self.new_sound_src:
            os.makedirs(os.path.join(DATA_DIR, "sounds"), exist_ok=True)
            fn = f"{pid}-{stamp}{os.path.splitext(self.new_sound_src)[1].lower()}"
            try:
                shutil.copy2(self.new_sound_src, os.path.join(DATA_DIR, "sounds", fn))
                self.sound = f"file:{fn}"
            except Exception:
                messagebox.showerror("复制失败", "这段录音复制不了，换一个文件试试。", parent=self.win)
                return
        lines = [l.strip() for l in self.lines.get("1.0", "end").splitlines() if l.strip()]
        if lines == default_lines(pet["kind"], pet["name"]):  # 没改过默认台词：跟着新名字/类型重新生成
            lines = default_lines(self.v_kind.get(), name)
        pet.update(name=name, kind=self.v_kind.get(), breed=self.v_breed.get().strip(),
                   avatar=self.avatar, sound=self.sound, lines=lines or default_lines(self.v_kind.get(), name))
        if self.is_new:
            self.app.pets.append(pet)
        self.win.grab_release()
        self.win.destroy()
        self.m.changed()


# ---------------- 裁头像 ----------------
class CropDialog:
    """把照片里宠物的脸框进圆圈：拖动圆圈移动，滑块/滚轮调大小，可以旋转"""
    BOX = 420

    def __init__(self, parent, im, on_done):
        self.im, self.on_done = im, on_done
        w = self.win = tk.Toplevel(parent)
        w.title("把宠物的脸框进圆圈里")
        w.configure(bg=BG)
        w.resizable(False, False)
        w.transient(parent)
        tk.Label(w, text="拖动圆圈对准脸，下面的滑块调大小", bg=BG, font=(FONT, 10), fg="#495057").pack(pady=(10, 4))
        self.c = tk.Canvas(w, width=self.BOX, height=self.BOX, bg="#343A40", highlightthickness=0)
        self.c.pack(padx=14)
        ctl = tk.Frame(w, bg=BG)
        ctl.pack(pady=8)
        tk.Label(ctl, text="大小", bg=BG).pack(side="left")
        self.v_r = tk.DoubleVar(value=0.35)
        tk.Scale(ctl, from_=0.08, to=0.5, resolution=0.01, orient="horizontal", length=180, showvalue=False,
                 variable=self.v_r, command=lambda _: self.draw(), bg=BG, highlightthickness=0).pack(side="left", padx=6)
        tk.Button(ctl, text="↻ 旋转", command=self.rotate).pack(side="left", padx=6)
        b = tk.Frame(w, bg=BG)
        b.pack(pady=(0, 12))
        tk.Button(b, text="用这个", width=8, font=(FONT, 11, "bold"), command=self.ok).pack(side="left", padx=6)
        tk.Button(b, text="取消", width=8, command=w.destroy).pack(side="left", padx=6)
        self.c.bind("<ButtonPress-1>", self.press)
        self.c.bind("<B1-Motion>", self.drag)
        self.c.bind("<MouseWheel>", self.wheel)
        self.setup()
        w.grab_set()

    def setup(self):
        iw, ih = self.im.size
        self.scale = min(self.BOX / iw, self.BOX / ih)
        dw, dh = int(iw * self.scale), int(ih * self.scale)
        self.ox, self.oy = (self.BOX - dw) // 2, (self.BOX - dh) // 2
        from PIL import ImageEnhance
        self.disp_pil = self.im.resize((max(1, dw), max(1, dh)), Image.LANCZOS)
        self.dim_pil = ImageEnhance.Brightness(self.disp_pil).enhance(0.35)  # 圆圈外面压暗
        self.cx, self.cy = self.BOX / 2, self.BOX / 2
        self.draw()

    def radius(self):
        dw, dh = self.im.size[0] * self.scale, self.im.size[1] * self.scale
        return self.v_r.get() * min(dw, dh)

    def clamp(self):
        r = self.radius()
        dw, dh = self.im.size[0] * self.scale, self.im.size[1] * self.scale
        r = min(r, dw / 2, dh / 2)
        self.cx = min(max(self.cx, self.ox + r), self.ox + dw - r)
        self.cy = min(max(self.cy, self.oy + r), self.oy + dh - r)
        return r

    def draw(self):
        r = self.clamp()
        c = self.c
        c.delete("all")
        from PIL import ImageDraw
        comp = self.dim_pil.copy()
        mask = Image.new("L", comp.size, 0)
        x, y = self.cx - self.ox, self.cy - self.oy
        ImageDraw.Draw(mask).ellipse((x - r, y - r, x + r, y + r), fill=255)
        comp.paste(self.disp_pil, (0, 0), mask)
        self.disp = ImageTk.PhotoImage(comp)
        c.create_image(self.ox, self.oy, image=self.disp, anchor="nw")
        c.create_oval(self.cx - r, self.cy - r, self.cx + r, self.cy + r, outline="white", width=3)
        c.create_oval(self.cx - r + 3, self.cy - r + 3, self.cx + r - 3, self.cy + r - 3, outline="#4DABF7", width=2, dash=(4, 3))
        self._r = r

    def press(self, e):
        self.px, self.py = e.x, e.y

    def drag(self, e):
        self.cx += e.x - self.px
        self.cy += e.y - self.py
        self.px, self.py = e.x, e.y
        self.draw()

    def wheel(self, e):
        self.v_r.set(min(0.5, max(0.08, self.v_r.get() + (0.02 if e.delta > 0 else -0.02))))
        self.draw()

    def rotate(self):
        self.im = self.im.rotate(-90, expand=True)
        self.setup()

    def ok(self):
        r = self._r / self.scale
        x = (self.cx - self.ox) / self.scale
        y = (self.cy - self.oy) / self.scale
        crop = self.im.crop((int(x - r), int(y - r), int(x + r), int(y + r)))
        self.win.grab_release()
        self.win.destroy()
        self.on_done(crop)


def tell_running(msg):
    """给已经在运行的那个程序发消息（show 或 quit），没有在运行就返回 False"""
    try:
        c = socket.create_connection(("127.0.0.1", SINGLE_PORT), timeout=1)
        c.sendall(msg)
        c.close()
        return True
    except OSError:
        return False


def win_self_install():
    """Windows：从别处（微信、U 盘、下载文件夹）双击 exe 时，自动装到
    %LOCALAPPDATA%\\喝水提醒\\程序，在桌面和开始菜单放图标，然后打开装好的那份。"""
    if not (IS_WIN and FROZEN):
        return False
    import shutil
    import time
    target = os.path.join(INSTALL_DIR, APP_NAME + ".exe")
    if os.path.normcase(os.path.abspath(sys.executable)) == os.path.normcase(target):
        return False  # 已经是装好的那份
    os.makedirs(INSTALL_DIR, exist_ok=True)
    if tell_running(b"quit"):  # 旧版本在运行，先让它退出再覆盖（相当于升级）
        time.sleep(2)
    for _ in range(10):
        try:
            shutil.copy2(sys.executable, target)
            break
        except PermissionError:
            time.sleep(1)
    ps = ("$w=New-Object -ComObject WScript.Shell;"
          "foreach($d in @([Environment]::GetFolderPath('Desktop'),[Environment]::GetFolderPath('Programs'))){"
          "$s=$w.CreateShortcut((Join-Path $d ($env:APPNAME+'.lnk')));"
          "$s.TargetPath=$env:TGT;$s.WorkingDirectory=$env:TGTDIR;$s.Save()}")
    env = dict(os.environ, APPNAME=APP_NAME, TGT=target, TGTDIR=INSTALL_DIR)
    try:
        subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps],
                       env=env, creationflags=0x08000000, timeout=30)
    except Exception:
        pass
    r = tk.Tk()
    r.withdraw()
    from tkinter import messagebox
    messagebox.showinfo(APP_NAME, "装好啦！🎉\n\n桌面上有「喝水提醒」图标，以后点它就行。\n"
                                  "它会开机自动启动，平时待在右下角托盘里。\n\n"
                                  "现在这个下载下来的文件可以删掉了。")
    r.destroy()
    subprocess.Popen([target], cwd=INSTALL_DIR)
    return True


def make_shortcuts(target, args, icon, workdir):
    """在桌面和开始菜单放「喝水提醒」图标（值通过环境变量传，避免中文路径和引号出错）"""
    ps = ("$w=New-Object -ComObject WScript.Shell;"
          "foreach($d in @([Environment]::GetFolderPath('Desktop'),[Environment]::GetFolderPath('Programs'))){"
          "$s=$w.CreateShortcut((Join-Path $d ($env:APPNAME+'.lnk')));"
          "$s.TargetPath=$env:TGT;$s.Arguments=$env:TGTARGS;$s.IconLocation=$env:TGTICON;"
          "$s.WorkingDirectory=$env:TGTDIR;$s.Save()}")
    env = dict(os.environ, APPNAME=APP_NAME, TGT=target, TGTARGS=args, TGTICON=icon, TGTDIR=workdir)
    try:
        subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps],
                       env=env, creationflags=0x08000000, timeout=60)
    except Exception:
        pass


def remove_shortcuts():
    ps = ("foreach($d in @([Environment]::GetFolderPath('Desktop'),[Environment]::GetFolderPath('Programs'))){"
          "Remove-Item -LiteralPath (Join-Path $d ($env:APPNAME+'.lnk')) -ErrorAction SilentlyContinue}")
    try:
        subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps],
                       env=dict(os.environ, APPNAME=APP_NAME), creationflags=0x08000000, timeout=60)
    except Exception:
        pass


def win_portable_install():
    """Windows 安装包里双击「双击安装」时运行（带 --install）：
    把自带的 Python 和程序一起复制到 %LOCALAPPDATA%\\WaterReminder，放图标，然后打开。"""
    import shutil
    import time
    from tkinter import messagebox
    src = os.path.dirname(os.path.dirname(os.path.abspath(sys.executable)))  # 里面有 python\ 和 app\
    r = tk.Tk()
    r.withdraw()
    try:
        if os.path.normcase(src) != os.path.normcase(WIN_ROOT):
            if tell_running(b"quit"):  # 装过旧版本且正在运行：先让它退出再覆盖（相当于升级）
                time.sleep(2)
            for folder in ("python", "app"):
                for attempt in range(5):
                    try:
                        shutil.rmtree(os.path.join(WIN_ROOT, folder), ignore_errors=True)
                        shutil.copytree(os.path.join(src, folder), os.path.join(WIN_ROOT, folder))
                        break
                    except Exception:
                        if attempt == 4:
                            raise
                        time.sleep(1)
        pyw = os.path.join(WIN_ROOT, "python", "pythonw.exe")
        app_dir = os.path.join(WIN_ROOT, "app")
        script = os.path.join(app_dir, os.path.basename(__file__))
        make_shortcuts(pyw, f'"{script}"', os.path.join(app_dir, "pets", "pipi.ico"), app_dir)
    except Exception as e:
        messagebox.showerror(APP_NAME, f"安装没成功：\n{e}\n\n把这个窗口截图发给做程序的人看看。")
        r.destroy()
        return
    messagebox.showinfo(APP_NAME, "装好啦！🎉\n\n桌面上有「喝水提醒」图标，以后点它就行。\n"
                                  "它会开机自动启动，平时待在右下角托盘里。\n\n"
                                  "刚才解压出来的文件夹和压缩包现在可以删掉了。")
    r.destroy()
    subprocess.Popen([pyw, script], cwd=app_dir)


def win_uninstall(app):
    """托盘菜单「卸载」：去掉开机启动和图标，退出后删除安装文件夹（喝水记录也一起删）"""
    from tkinter import messagebox
    if not messagebox.askyesno(APP_NAME, "确定要卸载喝水提醒吗？\n\n会删除桌面图标、开机启动和喝水记录。",
                               parent=app.root):
        return
    try:
        set_autostart(False)
    except Exception:
        pass
    remove_shortcuts()
    folders = [WIN_ROOT, DATA_DIR] if os.path.normcase(sys.executable).startswith(os.path.normcase(WIN_ROOT)) else [DATA_DIR]
    cmd = "ping -n 4 127.0.0.1 >nul & " + " & ".join(f'rmdir /s /q "{f}"' for f in folders)
    subprocess.Popen(["cmd", "/c", cmd], creationflags=0x08000000, cwd=os.environ.get("TEMP", "C:\\"))
    app.quit()


def main():
    if IS_WIN and "--install" in sys.argv:
        win_portable_install()
        return
    if win_self_install():
        return
    try:
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.bind(("127.0.0.1", SINGLE_PORT))
        srv.listen(1)
    except OSError:
        tell_running(b"show")  # 已经在运行了：叫它把窗口显示出来，自己退出
        return
    root = tk.Tk()
    root._single_srv = srv
    App(root, start_hidden="--tray" in sys.argv)
    root.mainloop()


if __name__ == "__main__":
    main()
