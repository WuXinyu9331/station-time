#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
极地科考站时间显示程序 - 数字模式精简版
"""

import tkinter as tk
from tkinter import Menu
import datetime
import sys
import ctypes
from pystray import Icon, Menu as TrayMenu, MenuItem
from PIL import Image, ImageDraw
import threading

TIMEZONES = {
    "中山站": 5,
    "长城站": -3,
    "秦岭站": 8,
    "黄河站": 1,
    "中冰站": 0,
}

class StationClockApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("极地时间")
        self.root.geometry("110x260")
        self.root.minsize(90, 220)
        self.root.resizable(True, True)
        
        self.root.overrideredirect(True)
        self.root.attributes('-topmost', True)
        self.root.attributes('-alpha', 0.95)
        
        self.hide_from_taskbar()
        
        self.is_topmost = True
        self.opacity = 0.95
        self.drag_data = {"x": 0, "y": 0}
        self.resize_data = {"x": 0, "y": 0, "width": 0, "height": 0}
        
        self.create_ui()
        self.bind_events()
        
        self.tray_icon = None
        self.tray_thread = threading.Thread(target=self.setup_tray, daemon=True)
        self.tray_thread.start()
        
        self.update_time()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        
    def hide_from_taskbar(self):
        GWL_EXSTYLE = -20
        WS_EX_TOOLWINDOW = 0x00000080
        hwnd = ctypes.windll.user32.GetForegroundWindow()
        style = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        ctypes.windll.user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style | WS_EX_TOOLWINDOW)
        
    def create_ui(self):
        # 主框架
        self.main_frame = tk.Frame(self.root, bg='#1a1a2e')
        self.main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 标题栏
        self.title_bar = tk.Frame(self.main_frame, bg='#16213e', height=20)
        self.title_bar.pack(fill=tk.X, side=tk.TOP)
        self.title_bar.pack_propagate(False)
        
        self.title_label = tk.Label(
            self.title_bar, text="极地时间", bg='#16213e', fg='white'
        )
        self.title_label.pack(side=tk.LEFT, padx=3, pady=1)
        
        btn_frame = tk.Frame(self.title_bar, bg='#16213e')
        btn_frame.pack(side=tk.RIGHT, padx=1)
        
        self.min_btn = tk.Label(
            btn_frame, text="—", bg='#16213e', fg='white',
            font=('微软雅黑', 7), cursor='hand2'
        )
        self.min_btn.pack(side=tk.LEFT, padx=1)
        self.min_btn.bind('<Button-1>', lambda e: self.hide_window())
        
        self.close_btn = tk.Label(
            btn_frame, text="✕", bg='#16213e', fg='white',
            font=('微软雅黑', 7), cursor='hand2'
        )
        self.close_btn.pack(side=tk.LEFT, padx=1)
        self.close_btn.bind('<Button-1>', lambda e: self.hide_window())
        
        # 内容区域
        self.content_frame = tk.Frame(self.main_frame, bg='#1a1a2e')
        self.content_frame.pack(fill=tk.BOTH, expand=True, padx=0, pady=0)
        
        self.station_frames = {}
        self.station_labels = {}
        self.station_name_labels = {}
        
        for station, offset in TIMEZONES.items():
            self.create_station_display(station, offset)
            
        # 调整大小手柄
        self.resize_handle = tk.Frame(self.main_frame, bg='#0f3460', height=10, width=10)
        self.resize_handle.place(relx=1.0, rely=1.0, anchor='se')
        self.resize_handle.bind('<Enter>', lambda e: self.resize_handle.config(bg='#00d4ff'))
        self.resize_handle.bind('<Leave>', lambda e: self.resize_handle.config(bg='#0f3460'))
        
        self.adjust_font_sizes()
        self.create_context_menu()
        
    def create_station_display(self, station, offset):
        frame = tk.Frame(self.content_frame, bg='#16213e')
        frame.pack(fill=tk.X, pady=0, padx=0)
        frame.pack_propagate(False)
        frame.config(height=40)
        
        name_label = tk.Label(
            frame, text=station, bg='#16213e', fg='#00d4ff'
        )
        name_label.place(relx=0.5, rely=0.2, anchor='center')
        
        time_label = tk.Label(
            frame, text="00:00", bg='#16213e', fg='#ffffff'
        )
        time_label.place(relx=0.5, rely=0.65, anchor='center')
        
        self.station_frames[station] = frame
        self.station_name_labels[station] = name_label
        self.station_labels[station] = time_label
        
    def create_context_menu(self):
        self.context_menu = Menu(self.root, tearoff=0, bg='#1a1a2e', fg='white',
                                  activebackground='#16213e', activeforeground='#00d4ff')
        
        # 置顶选项
        self.topmost_var = tk.BooleanVar(value=self.is_topmost)
        self.context_menu.add_checkbutton(
            label="置顶显示", variable=self.topmost_var, command=self.toggle_topmost
        )
        
        self.context_menu.add_separator()
        self.context_menu.add_command(label="关于", command=self.show_about)
        self.context_menu.add_command(label="退出", command=self.exit_app)
        
    def show_opacity_dialog(self):
        """显示透明度滑条对话框"""
        dialog = tk.Toplevel(self.root)
        dialog.title("透明度")
        dialog.geometry("200x100")
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.configure(bg='#1a1a2e')
        dialog.overrideredirect(True)
        
        # 居中显示
        x = self.root.winfo_x() + (self.root.winfo_width() - 200) // 2
        y = self.root.winfo_y() + (self.root.winfo_height() - 100) // 2
        dialog.geometry(f"+{x}+{y}")
        
        tk.Label(dialog, text="透明度", bg='#1a1a2e', fg='#00d4ff',
                font=('微软雅黑', 10, 'bold')).pack(pady=(10, 5))
        
        # 滑条
        slider = tk.Scale(dialog, from_=10, to=100, orient=tk.HORIZONTAL,
                         bg='#1a1a2e', fg='white', highlightthickness=0,
                         troughcolor='#16213e', activebackground='#00d4ff',
                         length=150, showvalue=0)
        slider.set(int(self.opacity * 100))
        slider.pack(pady=5)
        
        # 值显示
        value_label = tk.Label(dialog, text=f"{int(self.opacity * 100)}%",
                              bg='#1a1a2e', fg='white', font=('微软雅黑', 9))
        value_label.pack()
        
        def on_slider_change(val):
            opacity = int(val) / 100
            self.set_opacity(opacity)
            value_label.config(text=f"{int(val)}%")
            
        slider.config(command=on_slider_change)
        
        # 关闭按钮
        tk.Button(dialog, text="确定", command=dialog.destroy,
                 bg='#16213e', fg='white', activebackground='#0f3460',
                 font=('微软雅黑', 9), width=8).pack(pady=(5, 10))
        
    def bind_events(self):
        self.title_bar.bind('<Button-1>', self.on_drag_start)
        self.title_bar.bind('<B1-Motion>', self.on_drag)
        self.title_label.bind('<Button-1>', self.on_drag_start)
        self.title_label.bind('<B1-Motion>', self.on_drag)
        
        self.main_frame.bind('<Button-3>', self.show_context_menu)
        self.content_frame.bind('<Button-3>', self.show_context_menu)
        
        for frame in self.station_frames.values():
            frame.bind('<Button-3>', self.show_context_menu)
            
        self.resize_handle.bind('<Button-1>', self.on_resize_start)
        self.resize_handle.bind('<B1-Motion>', self.on_resize)
        self.root.bind('<Configure>', self.on_window_resize)
        
    def on_drag_start(self, event):
        self.drag_data["x"] = event.x_root - self.root.winfo_x()
        self.drag_data["y"] = event.y_root - self.root.winfo_y()
        
    def on_drag(self, event):
        x = event.x_root - self.drag_data["x"]
        y = event.y_root - self.drag_data["y"]
        self.root.geometry(f"+{x}+{y}")
        
    def on_resize_start(self, event):
        self.resize_data["x"] = event.x_root
        self.resize_data["y"] = event.y_root
        self.resize_data["width"] = self.root.winfo_width()
        self.resize_data["height"] = self.root.winfo_height()
        
    def on_resize(self, event):
        delta_x = event.x_root - self.resize_data["x"]
        delta_y = event.y_root - self.resize_data["y"]
        new_width = max(90, self.resize_data["width"] + delta_x)
        new_height = max(220, self.resize_data["height"] + delta_y)
        self.root.geometry(f"{new_width}x{new_height}")
        self.adjust_font_sizes()
        
    def on_window_resize(self, event):
        if event.widget == self.root:
            self.adjust_font_sizes()
            
    def adjust_font_sizes(self):
        width = self.root.winfo_width()
        scale = max(0.6, min(1.8, width / 110))
        
        title_size = max(6, int(8 * scale))
        name_size = max(6, int(8 * scale))
        time_size = max(8, int(12 * scale))
        
        self.title_label.config(font=('微软雅黑', title_size))
        self.min_btn.config(font=('微软雅黑', max(6, int(7 * scale))))
        self.close_btn.config(font=('微软雅黑', max(6, int(7 * scale))))
        
        for label in self.station_name_labels.values():
            label.config(font=('微软雅黑', name_size))
        for label in self.station_labels.values():
            label.config(font=('Consolas', time_size, 'bold'))
            
        row_height = max(32, int(40 * scale))
        for frame in self.station_frames.values():
            frame.config(height=row_height)
            
    def show_context_menu(self, event):
        self.context_menu.post(event.x_root, event.y_root)
        
    def set_opacity(self, opacity):
        self.opacity = opacity
        self.root.attributes('-alpha', opacity)
        
    def toggle_topmost(self):
        self.is_topmost = not self.is_topmost
        self.root.attributes('-topmost', self.is_topmost)
        
    def update_time(self):
        utc_now = datetime.datetime.utcnow()
        
        for station, offset in TIMEZONES.items():
            local_time = utc_now + datetime.timedelta(hours=offset)
            time_str = local_time.strftime("%H:%M")
            self.station_labels[station].config(text=time_str)
                
        self.root.after(1000, self.update_time)
        
    def setup_tray(self):
        image = self.create_tray_icon()
        menu = TrayMenu(
            MenuItem("显示", self.show_window),
            MenuItem("透明度", lambda: self.root.after(0, self.show_opacity_dialog)),
            MenuItem("退出", self.exit_app)
        )
        self.tray_icon = Icon("极地时间", image, "极地时间", menu)
        self.tray_icon.run()
        
    def create_tray_icon(self):
        width, height = 64, 64
        image = Image.new('RGBA', (width, height), (26, 26, 46, 255))
        draw = ImageDraw.Draw(image)
        cx, cy = width // 2, height // 2
        radius = 28
        draw.ellipse([cx-radius, cy-radius, cx+radius, cy+radius],
                    outline=(0, 212, 255), width=3)
        draw.line([cx, cy, cx, cy-15], fill=(255, 255, 255), width=3)
        draw.line([cx, cy, cx+12, cy], fill=(0, 212, 255), width=2)
        return image
        
    def show_window(self):
        self.root.deiconify()
        self.root.lift()
        
    def hide_window(self):
        self.root.withdraw()
        
    def on_close(self):
        self.hide_window()
        
    def show_about(self):
        about = tk.Toplevel(self.root)
        about.title("关于")
        about.geometry("240x140")
        about.resizable(False, False)
        about.transient(self.root)
        about.grab_set()
        about.configure(bg='#1a1a2e')
        
        tk.Label(about, text="极地科考站时间", bg='#1a1a2e', fg='#00d4ff',
                font=('微软雅黑', 11, 'bold')).pack(pady=10)
        tk.Label(about, text="中山站 | 长城站 | 秦岭站\n黄河站 | 中冰站",
                bg='#1a1a2e', fg='#ffffff', font=('微软雅黑', 9), justify=tk.CENTER).pack(pady=6)
        tk.Button(about, text="确定", command=about.destroy, bg='#16213e', fg='white',
                 activebackground='#0f3460', font=('微软雅黑', 9), width=8).pack(pady=10)
        
    def exit_app(self):
        if self.tray_icon:
            self.tray_icon.stop()
        self.root.quit()
        sys.exit(0)
        
    def run(self):
        self.root.mainloop()


def main():
    app = StationClockApp()
    app.run()


if __name__ == "__main__":
    main()
