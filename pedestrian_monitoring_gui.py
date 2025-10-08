#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
行人异常行为监控系统
Pedestrian Abnormal Behavior Monitoring System
GUI Application with Real-time Behavior Detection

支持平台 / Supported Platforms:
- Windows 10/11
- Linux (Ubuntu, Debian, etc.)
- macOS 10.15+
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import cv2
import threading
import time
from PIL import Image, ImageTk
from behavior_detection import BehaviorDetector
import pygame
import os
import platform
import numpy as np
import sys

# Windows环境设置 / Windows Environment Setup
if platform.system() == "Windows":
    # 设置控制台编码为UTF-8 / Set console encoding to UTF-8
    if sys.stdout.encoding != 'utf-8':
        sys.stdout.reconfigure(encoding='utf-8')
    # 启用DPI感知 / Enable DPI awareness
    try:
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass


class PedestrianMonitoringGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("行人异常行为监控系统")
        self.root.geometry("1400x900")
        self.root.configure(bg='#f0f0f0')

        # Initialize behavior detector
        self.detector = BehaviorDetector()

        # State variables
        self.webcam_active = False
        self.cap = None
        self.monitoring_active = False

        # Behavior counters
        self.behavior_counts = {
            'loitering': 0,
            'running': 0,
            'erratic': 0
        }

        # Alert state
        self.last_alert_time = {}  # Track last alert time per person per behavior
        self.alert_cooldown = 3.0  # seconds

        # Initialize pygame for sound
        try:
            pygame.mixer.pre_init(frequency=22050, size=-16, channels=2, buffer=512)
            pygame.mixer.init()
        except pygame.error:
            pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=1024)

        # Setup GUI
        self.setup_gui()

    def setup_gui(self):
        """Create the main GUI layout"""

        # Title
        title_frame = tk.Frame(self.root, bg='#2c3e50', height=80)
        title_frame.pack(fill='x', padx=10, pady=5)
        title_frame.pack_propagate(False)

        # 根据操作系统选择字体 / Select font based on OS
        if platform.system() == "Windows":
            title_font = ('Microsoft YaHei UI', 24, 'bold')
            default_font = ('Microsoft YaHei UI', 10)
        elif platform.system() == "Darwin":  # macOS
            title_font = ('PingFang SC', 24, 'bold')
            default_font = ('PingFang SC', 10)
        else:  # Linux
            title_font = ('Noto Sans CJK SC', 24, 'bold')
            default_font = ('Noto Sans CJK SC', 10)

        self.title_font = title_font
        self.default_font = default_font

        title_label = tk.Label(title_frame, text="🚶 行人异常行为监控系统",
                              font=title_font, fg='white', bg='#2c3e50')
        title_label.pack(expand=True)

        # Main content area
        main_frame = tk.Frame(self.root, bg='#f0f0f0')
        main_frame.pack(fill='both', expand=True, padx=10, pady=5)

        # Left panel - Controls
        control_frame = tk.LabelFrame(main_frame, text="控制面板", font=('Microsoft YaHei', 14, 'bold'),
                                     bg='#f0f0f0', padx=10, pady=10)
        control_frame.pack(side='left', fill='y', padx=(0, 10))

        # Upload Video Button
        self.upload_btn = tk.Button(control_frame, text="📁 上传视频",
                                   font=('Microsoft YaHei', 12, 'bold'), bg='#3498db', fg='white',
                                   width=20, height=2, command=self.upload_video)
        self.upload_btn.pack(pady=5)

        # Start Webcam Button
        self.webcam_btn = tk.Button(control_frame, text="📷 启动摄像头",
                                   font=('Microsoft YaHei', 12, 'bold'), bg='#27ae60', fg='white',
                                   width=20, height=2, command=self.toggle_webcam)
        self.webcam_btn.pack(pady=5)

        # Stop Button
        self.stop_btn = tk.Button(control_frame, text="⏹ 停止",
                                 font=('Microsoft YaHei', 12, 'bold'), bg='#e74c3c', fg='white',
                                 width=20, height=2, command=self.stop_monitoring)
        self.stop_btn.pack(pady=5)

        # Separator
        separator = ttk.Separator(control_frame, orient='horizontal')
        separator.pack(fill='x', pady=10)

        # Behavior Counters
        counter_frame = tk.LabelFrame(control_frame, text="检测到的行为",
                                     font=('Microsoft YaHei', 12, 'bold'), bg='#f0f0f0', padx=10, pady=10)
        counter_frame.pack(pady=10, fill='x')

        # Loitering counter
        loiter_frame = tk.Frame(counter_frame, bg='#f0f0f0')
        loiter_frame.pack(pady=5, fill='x')
        tk.Label(loiter_frame, text="🚶 徘徊:", font=('Microsoft YaHei', 11),
                bg='#f0f0f0', anchor='w').pack(side='left')
        self.loiter_counter = tk.Label(loiter_frame, text="0",
                                      font=('Microsoft YaHei', 16, 'bold'), fg='#e67e22',
                                      bg='#f0f0f0')
        self.loiter_counter.pack(side='right')

        # Running counter
        run_frame = tk.Frame(counter_frame, bg='#f0f0f0')
        run_frame.pack(pady=5, fill='x')
        tk.Label(run_frame, text="🏃 奔跑:", font=('Microsoft YaHei', 11),
                bg='#f0f0f0', anchor='w').pack(side='left')
        self.run_counter = tk.Label(run_frame, text="0",
                                   font=('Microsoft YaHei', 16, 'bold'), fg='#e74c3c',
                                   bg='#f0f0f0')
        self.run_counter.pack(side='right')

        # Erratic counter
        erratic_frame = tk.Frame(counter_frame, bg='#f0f0f0')
        erratic_frame.pack(pady=5, fill='x')
        tk.Label(erratic_frame, text="⚡ 异常移动:", font=('Microsoft YaHei', 11),
                bg='#f0f0f0', anchor='w').pack(side='left')
        self.erratic_counter = tk.Label(erratic_frame, text="0",
                                       font=('Microsoft YaHei', 16, 'bold'), fg='#9b59b6',
                                       bg='#f0f0f0')
        self.erratic_counter.pack(side='right')

        # Separator
        separator2 = ttk.Separator(control_frame, orient='horizontal')
        separator2.pack(fill='x', pady=10)

        # Status Indicator
        status_frame = tk.Frame(control_frame, bg='#f0f0f0')
        status_frame.pack(pady=10)

        tk.Label(status_frame, text="状态:", font=('Microsoft YaHei', 12, 'bold'),
                bg='#f0f0f0').pack()

        self.status_label = tk.Label(status_frame, text="就绪",
                                    font=('Microsoft YaHei', 14, 'bold'), fg='#27ae60',
                                    bg='#f0f0f0')
        self.status_label.pack()

        # Detection Parameters (collapsible)
        params_frame = tk.LabelFrame(control_frame, text="检测参数",
                                     font=('Microsoft YaHei', 10, 'bold'), bg='#f0f0f0', padx=5, pady=5)
        params_frame.pack(pady=10, fill='x')

        # Loitering threshold
        tk.Label(params_frame, text="徘徊时长 (秒):", font=('Microsoft YaHei', 9),
                bg='#f0f0f0').pack(anchor='w')
        self.loiter_scale = tk.Scale(params_frame, from_=3, to=10, orient='horizontal',
                                     resolution=1, bg='#f0f0f0', command=self.update_loiter_threshold)
        self.loiter_scale.set(5)
        self.loiter_scale.pack(fill='x')

        # Running speed threshold
        tk.Label(params_frame, text="奔跑速度阈值 (像素/秒):", font=('Microsoft YaHei', 9),
                bg='#f0f0f0').pack(anchor='w')
        self.run_scale = tk.Scale(params_frame, from_=100, to=400, orient='horizontal',
                                  resolution=10, bg='#f0f0f0', command=self.update_run_threshold)
        self.run_scale.set(150)
        self.run_scale.pack(fill='x')

        # Erratic angle threshold
        tk.Label(params_frame, text="异常转向角度 (度):", font=('Microsoft YaHei', 9),
                bg='#f0f0f0').pack(anchor='w', pady=(5,0))
        self.erratic_scale = tk.Scale(params_frame, from_=30, to=120, orient='horizontal',
                                      resolution=5, bg='#f0f0f0', command=self.update_erratic_threshold)
        self.erratic_scale.set(60)
        self.erratic_scale.pack(fill='x')

        # Add tip
        tk.Label(params_frame, text="💡 数值越小，对转向越敏感",
                font=('Microsoft YaHei', 8), bg='#f0f0f0', fg='#7f8c8d').pack(anchor='w')

        # Right panel - Video display and results
        right_frame = tk.Frame(main_frame, bg='#f0f0f0')
        right_frame.pack(side='right', fill='both', expand=True)

        # Video display
        video_frame = tk.LabelFrame(right_frame, text="视频画面",
                                   font=('Microsoft YaHei', 14, 'bold'), bg='#f0f0f0')
        video_frame.pack(fill='both', expand=True, pady=(0, 10))

        self.video_label = tk.Label(video_frame, text="无视频信号",
                                   font=('Microsoft YaHei', 16), bg='black', fg='white')
        self.video_label.pack(fill='both', expand=True, padx=10, pady=10)

        # Results frame
        results_frame = tk.LabelFrame(right_frame, text="检测日志",
                                     font=('Microsoft YaHei', 14, 'bold'), bg='#f0f0f0')
        results_frame.pack(fill='x')

        # Alert display
        self.alert_frame = tk.Frame(results_frame, bg='#f0f0f0')
        self.alert_frame.pack(fill='x', padx=10, pady=5)

        self.alert_label = tk.Label(self.alert_frame, text="系统就绪",
                                   font=('Microsoft YaHei', 16, 'bold'), bg='#f0f0f0', fg='#27ae60')
        self.alert_label.pack()

        # Results text area with scrollbar
        text_frame = tk.Frame(results_frame)
        text_frame.pack(fill='x', padx=10, pady=5)

        scrollbar = tk.Scrollbar(text_frame)
        scrollbar.pack(side='right', fill='y')

        self.results_text = tk.Text(text_frame, height=10, font=('Microsoft YaHei', 10),
                                   bg='white', fg='black', yscrollcommand=scrollbar.set)
        self.results_text.pack(side='left', fill='x', expand=True)
        scrollbar.config(command=self.results_text.yview)

        # Add initial message
        self.add_result("系统初始化完成，准备开始监控。")

    def update_loiter_threshold(self, value):
        """Update loitering time threshold"""
        self.detector.loitering_time_threshold = float(value)

    def update_run_threshold(self, value):
        """Update running speed threshold"""
        self.detector.running_speed_threshold = float(value)

    def update_erratic_threshold(self, value):
        """Update erratic movement angle threshold"""
        # Update the threshold for all trackers
        for tracker in self.detector.trackers.values():
            tracker.erratic_angle_threshold = float(value)

    def upload_video(self):
        """Handle video file upload"""
        file_path = filedialog.askopenfilename(
            title="选择视频文件",
            filetypes=[("视频文件", "*.mp4 *.avi *.mov *.mkv"), ("所有文件", "*.*")]
        )

        if file_path:
            self.add_result(f"视频已上传: {os.path.basename(file_path)}")
            self.process_video_file(file_path)

    def process_video_file(self, video_path):
        """Process uploaded video file"""
        def process():
            self.status_label.config(text="处理视频中...", fg='#f39c12')
            self.monitoring_active = True

            cap = cv2.VideoCapture(video_path)
            if not cap.isOpened():
                self.add_result("错误: 无法打开视频文件")
                return

            # Get video properties
            fps = cap.get(cv2.CAP_PROP_FPS) or 30
            frame_delay = 1.0 / min(fps, 20)  # Limit to max 20 FPS for display

            frame_count = 0
            while cap.isOpened() and self.monitoring_active:
                ret, frame = cap.read()
                if not ret:
                    break

                frame_count += 1

                try:
                    # Process frame for behavior detection
                    processed_frame, detected_behaviors = self.detector.process_frame(frame.copy())

                    if detected_behaviors:
                        self.handle_behavior_detection(detected_behaviors)

                    # Display frame
                    self.display_frame(processed_frame)

                    # Control playback speed
                    time.sleep(frame_delay)

                except Exception as e:
                    print(f"Frame processing error: {e}")
                    continue

            cap.release()
            self.status_label.config(text="视频处理完成", fg='#27ae60')
            self.add_result("视频处理完成。")

        threading.Thread(target=process, daemon=True).start()

    def toggle_webcam(self):
        """Start/stop webcam monitoring"""
        if not self.webcam_active:
            self.start_webcam()
        else:
            self.stop_webcam()

    def start_webcam(self):
        """Start webcam feed"""
        camera_index = 0
        if platform.system() == "Windows":
            self.cap = cv2.VideoCapture(camera_index, cv2.CAP_DSHOW)
        else:
            self.cap = cv2.VideoCapture(camera_index)

        if not self.cap.isOpened() and platform.system() == "Windows":
            self.cap = cv2.VideoCapture(camera_index)

        if not self.cap.isOpened():
            messagebox.showerror("错误", "无法打开摄像头！\n请检查摄像头是否已连接且未被其他程序占用。")
            return

        self.webcam_active = True
        self.monitoring_active = True
        self.webcam_btn.config(text="📷 停止摄像头", bg='#e74c3c')
        self.status_label.config(text="监控中", fg='#e74c3c')
        self.add_result("摄像头监控已启动。")

        # Start webcam thread
        self.webcam_thread = threading.Thread(target=self.webcam_loop, daemon=True)
        self.webcam_thread.start()

    def stop_webcam(self):
        """Stop webcam feed"""
        self.webcam_active = False
        self.monitoring_active = False

        if self.cap:
            self.cap.release()

        self.webcam_btn.config(text="📷 启动摄像头", bg='#27ae60')
        self.status_label.config(text="就绪", fg='#27ae60')
        self.video_label.config(image='', text="无视频信号")
        self.add_result("摄像头监控已停止。")

    def webcam_loop(self):
        """Main webcam processing loop"""
        while self.webcam_active and self.cap.isOpened():
            ret, frame = self.cap.read()
            if not ret:
                continue

            # Process frame for behavior detection
            processed_frame, detected_behaviors = self.detector.process_frame(frame)

            if detected_behaviors:
                self.handle_behavior_detection(detected_behaviors)

            # Display frame
            self.display_frame(processed_frame)

            time.sleep(0.05)  # ~20 FPS

    def handle_behavior_detection(self, detected_behaviors):
        """Handle detected abnormal behaviors"""
        current_time = time.time()

        for detection in detected_behaviors:
            person_id = detection['person_id']
            behaviors = detection['behaviors']

            for behavior in behaviors:
                # Create unique key for this person-behavior combination
                alert_key = f"{person_id}_{behavior}"

                # Check cooldown
                if alert_key in self.last_alert_time:
                    if current_time - self.last_alert_time[alert_key] < self.alert_cooldown:
                        continue  # Skip if within cooldown period

                # Update last alert time
                self.last_alert_time[alert_key] = current_time

                # Increment counter
                if "Loitering" in behavior:
                    self.behavior_counts['loitering'] += 1
                    self.loiter_counter.config(text=str(self.behavior_counts['loitering']))
                    behavior_cn = "徘徊"
                elif "Running" in behavior:
                    self.behavior_counts['running'] += 1
                    self.run_counter.config(text=str(self.behavior_counts['running']))
                    behavior_cn = "奔跑"
                elif "Erratic" in behavior:
                    self.behavior_counts['erratic'] += 1
                    self.erratic_counter.config(text=str(self.behavior_counts['erratic']))
                    behavior_cn = "异常移动"
                else:
                    behavior_cn = behavior

                # Update alert display
                self.alert_label.config(text=f"⚠️ 检测到{behavior_cn}！(人物 {person_id})",
                                       fg='white', bg='#e74c3c')
                self.alert_frame.config(bg='#e74c3c')

                # Add to log
                timestamp = time.strftime("%H:%M:%S")
                self.add_result(f"[{timestamp}] 人物 {person_id}: 检测到{behavior_cn}！")

                # Play alarm sound
                self.play_alarm()

                # Reset alert after 2 seconds
                self.root.after(2000, self.reset_alert)

    def reset_alert(self):
        """Reset the alert display"""
        if self.monitoring_active:
            self.alert_label.config(text="监控中", fg='#27ae60', bg='#f0f0f0')
        else:
            self.alert_label.config(text="系统就绪", fg='#27ae60', bg='#f0f0f0')
        self.alert_frame.config(bg='#f0f0f0')

    def play_alarm(self):
        """Play alarm sound when abnormal behavior detected"""
        try:
            pygame.mixer.init()

            # Generate alarm beep sound
            sample_rate = 22050
            duration = 0.5  # Shorter beep
            frequency = 1000  # Higher pitch for alert

            frames = int(duration * sample_rate)
            arr = np.zeros(frames)

            for i in range(frames):
                arr[i] = np.sin(2 * np.pi * frequency * i / sample_rate)

            # Add envelope for smoother sound
            envelope = np.linspace(1, 0, frames)
            arr = arr * envelope

            # Convert to 16-bit integers
            arr = (arr * 32767).astype(np.int16)

            # Create stereo array
            stereo_arr = np.zeros((frames, 2), dtype=np.int16)
            stereo_arr[:, 0] = arr
            stereo_arr[:, 1] = arr

            sound = pygame.sndarray.make_sound(stereo_arr)
            sound.play()

        except Exception as e:
            print(f"Could not play alarm sound: {e}")

    def display_frame(self, frame):
        """Display frame in the GUI"""
        try:
            # Resize frame for display
            height, width = frame.shape[:2]
            max_width = 1000
            max_height = 700

            # Calculate scaling factor
            scale = min(max_width/width, max_height/height)
            new_width = int(width * scale)
            new_height = int(height * scale)

            frame_resized = cv2.resize(frame, (new_width, new_height))

            # Convert to RGB and then to PhotoImage
            frame_rgb = cv2.cvtColor(frame_resized, cv2.COLOR_BGR2RGB)
            frame_pil = Image.fromarray(frame_rgb)
            frame_tk = ImageTk.PhotoImage(frame_pil)

            # Update the label
            self.video_label.config(image=frame_tk, text="")
            self.video_label.image = frame_tk  # Keep a reference

        except Exception as e:
            print(f"Error displaying frame: {e}")
            self.video_label.config(text=f"Display Error: {e}", image="")

    def stop_monitoring(self):
        """Stop all monitoring activities"""
        self.monitoring_active = False
        self.stop_webcam()
        self.add_result("所有监控已停止。")

    def add_result(self, message):
        """Add a message to the results text area"""
        timestamp = time.strftime("%H:%M:%S")
        self.results_text.insert(tk.END, f"[{timestamp}] {message}\n")
        self.results_text.see(tk.END)

    def on_closing(self):
        """Handle application closing"""
        self.stop_monitoring()
        if hasattr(self.detector, 'pose'):
            self.detector.pose.close()
        self.root.destroy()


def main():
    root = tk.Tk()
    app = PedestrianMonitoringGUI(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()


if __name__ == "__main__":
    main()
