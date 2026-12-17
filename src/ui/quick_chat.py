import os
import tkinter as tk
from concurrent.futures import ThreadPoolExecutor

from assets import get_asset
from core.constants import DEFAULT_PROCESS_NAME
from core.platform import send_text
from core.quick_chat import create_quick_chat_file, read_quick_chat_file
from core.shortcuts import GRAVE, GRAVE_KEYS, NUMBER_KEYS, HoldShortcut
from ui.utils import reset_list_box_colors


class QuickChatDialog(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app.root)
        self.app = app
        self.hotkey = None
        self.shortcut = None
        self.game = None
        self.binding = None
        self.sender = None
        self.drag_origin = None
        self.chat_messages = []

        # UI setup
        self.default_bg = "#264C47"
        self.default_fg = "#8F7A48"
        self.border_color = "#927934"
        self.border_color_inactive = "#463714"
        self.hover_bg = "#C89B3C"
        self.hover_fg = "#010A13"
        self.withdraw()
        self.title("一键喊话")
        self.iconbitmap(get_asset('icon.ico'))
        # A borderless popup can be shown without activating the launcher.
        self.overrideredirect(True)
        self.hint = tk.Label(self, bg=self.default_bg, fg=self.hover_bg, anchor="w")
        self.hint.pack(fill=tk.X, padx=6, pady=(4, 0))
        self.chat_listbox = self.create_listbox(self)
        self.attributes('-topmost', True)
        self.attributes('-alpha', 0.95)
        self.config(
            background=self.default_bg,
            highlightthickness=3,
            highlightcolor=self.border_color,
            highlightbackground=self.border_color_inactive,
            cursor='fleur',
        )
        self.init_geometry()

        self.protocol("WM_DELETE_WINDOW", self.on_window_minimizing)
        self.bind("<ButtonPress-1>", self.start_move)
        self.bind("<ButtonRelease-1>", self.stop_move)
        self.bind("<B1-Motion>", self.do_move)

        self.bind('<Configure>', self.on_resize)

    def on_resize(self, event):
        if event.widget is self:
            self.app.ui_config.update(
                QuickChatWidth=self.winfo_width(),
                QuickChatHeight=self.winfo_height(),
                QuickChatX=self.winfo_x(),
                QuickChatY=self.winfo_y(),
            )

    def init_geometry(self):
        config = self.app.ui_config
        width = max(config.get("QuickChatWidth", 300), 300)
        height = max(config.get("QuickChatHeight", 220), 120)
        screen_height = self.winfo_screenheight()
        position_top = config.get("QuickChatY", screen_height - height - 500)
        position_top = max(0, min(position_top, screen_height - height))
        position_left = max(config.get("QuickChatX", 100), 0)
        self.geometry(f"{width}x{height}+{position_left}+{position_top}")
        self.minsize(300, 120)

    def create_listbox(self, parent):
        # NOTE: set exportselection=False to prevent the listbox from triggering the on_chat_text_selected event
        list_box = tk.Listbox(
            parent,
            selectmode=tk.SINGLE,
            font=("Helvetica", 16),
            exportselection=False,
            bg=self.default_bg, fg=self.default_fg,
            highlightthickness=0,
            borderwidth=0,
        )
        list_box.pack(expand=True, fill=tk.BOTH, padx=2, pady=4, anchor=tk.NW)
        list_box.bind("<<ListboxSelect>>", self.on_chat_text_selected)

        list_box.bind("<Motion>", self.on_mouse_move)
        list_box.bind("<Leave>", self.on_mouse_leave)

        return list_box

    def on_mouse_move(self, event):
        list_box = event.widget
        index = list_box.nearest(event.y)
        reset_list_box_colors(list_box, self.default_bg, self.default_fg)
        if 0 <= index < list_box.size():
            list_box.config(cursor='hand2')
            list_box.itemconfig(index, {'bg': self.hover_bg, 'fg': self.hover_fg})
        else:
            list_box.config(cursor='arrow')

    def on_mouse_leave(self, event):
        list_box = event.widget
        reset_list_box_colors(list_box, self.default_bg, self.default_fg)

    def on_chat_text_selected(self, event):
        selection = event.widget.curselection()
        if not selection:
            return
        self.send_chat(selection[0])

    def send_chat(self, index: int) -> None:
        if self.game and self.sender and 0 <= index < len(self.chat_messages):
            self.sender.submit(send_text, self.chat_messages[index], self.game)
            self.chat_listbox.selection_clear(0, tk.END)

    def hide_window(self) -> None:
        self.game = None
        self.withdraw()

    def disable_hotkey(self):
        self.binding = None
        if self.hotkey is not None:
            self.hotkey()
            self.hotkey = None
            self.shortcut = None
        if self.sender:
            self.sender.shutdown(wait=False, cancel_futures=True)
            self.sender = None
        self.hide_window()

    def set_hotkey(self, shortcut):
        import keyboard

        if not shortcut or shortcut == self.shortcut:
            return
        self.disable_hotkey()
        triggers = (GRAVE,) if shortcut in GRAVE_KEYS else keyboard.key_to_scan_codes(shortcut)

        def post(action, *args):
            # Ignore queued events from a previous binding after disabling or rebinding.
            def dispatch():
                if self.binding is binding and self.app.quick_chat_enabled:
                    action(*args)
            self.app.post_to_ui(dispatch)

        binding = HoldShortcut(
            triggers, self.app.config.get("Process Name", DEFAULT_PROCESS_NAME),
            lambda game: post(self.show_window, game),
            lambda index: post(self.send_chat, index),
            lambda: post(self.hide_window),
        )
        self.binding = binding
        self.sender = ThreadPoolExecutor(max_workers=1, thread_name_prefix="quick-chat")
        self.hotkey = keyboard.hook(binding, suppress=True)
        self.shortcut = shortcut

    def show_window(self, game):
        # A fast chord may finish before Tk runs. Load its messages even when
        # there is no longer a reason to draw the popup.
        self.refresh_chat_list()
        self.game = game
        if self.binding.active:
            self.hint.configure(text="按 1–9 发送，松开快捷键收起" if game else "仅预览 · 请切回游戏后重按快捷键")
            self.deiconify()
            self.lift()

    def refresh_chat_list(self):
        path = self.app.quick_chat_filename
        if not os.path.exists(path):
            create_quick_chat_file(self.app.config_filename)
        self.chat_messages = read_quick_chat_file(path)
        self.chat_listbox.delete(0, tk.END)
        for index, message in enumerate(self.chat_messages, start=1):
            # 前 9 条带上数字前缀，和面板显示期间可用的数字键一一对应。
            prefix = f"{index}. " if index <= len(NUMBER_KEYS) else "   "
            self.chat_listbox.insert(tk.END, f"{prefix}{message}")

    def do_move(self, event):
        if self.drag_origin is not None:
            x, y = self.drag_origin
            self.geometry(f"+{event.x_root - x}+{event.y_root - y}")

    def start_move(self, event):
        self.drag_origin = event.x_root - self.winfo_x(), event.y_root - self.winfo_y()

    def stop_move(self, event):
        self.drag_origin = None

    def on_window_minimizing(self):
        self.hide_window()
