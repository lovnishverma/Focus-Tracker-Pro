"""
Focus Tracker Pro - PyQt6 GUI edition
Single-file production-ready version for Windows (avoids cv2.imshow issues)

Dependencies (install via pip if missing):
pip install opencv-python-headless numpy pandas matplotlib scipy pygame PyQt6

Note:
- I recommend using opencv-python (normal) if you want contrib/GUI features, but this
  script uses PyQt6 to show video so you won't need OpenCV's GUI backend.
- If pygame.mixer.init() fails on some systems, audio will be disabled gracefully.
"""

from datetime import datetime, timedelta
import pygame
from PyQt6.QtWidgets import QMainWindow, QLabel, QPushButton, QVBoxLayout, QWidget, QHBoxLayout, QMessageBox, QLineEdit
from PyQt6.QtCore import pyqtSignal, QThread, Qt
from PyQt6 import QtWidgets, QtCore, QtGui
from scipy.ndimage import gaussian_filter1d
import matplotlib.pyplot as plt
import sys
import time
import json
from dataclasses import dataclass, asdict
from pathlib import Path
from collections import deque
from typing import List, Optional, Tuple, Dict

import cv2
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")

# PyQt6

# audio


# ----------------------------
# Configuration & Dataclasses
# ----------------------------


@dataclass
class Config:
    face_miss_frames: int = 10
    frame_resize: float = 0.7
    max_move_pixels: int = 150
    min_face_size: Tuple[int, int] = (80, 80)
    smoothing_alpha: float = 0.7

    distraction_alert_time: float = 3.0
    sound_enabled: bool = True
    visual_alert_enabled: bool = True
    alert_frequency: int = 1000
    alert_duration: float = 0.5

    graph_length: int = 150
    show_face_landmarks: bool = True
    show_movement_trail: bool = True
    trail_length: int = 30

    target_fps: int = 30
    skip_frames: int = 0

    auto_pause_minutes: int = 0
    break_reminder_minutes: int = 25

    def save(self, path: str):
        with open(path, 'w') as f:
            json.dump(asdict(self), f, indent=2)

    @classmethod
    def load(cls, path: str) -> 'Config':
        if Path(path).exists():
            with open(path, 'r') as f:
                return cls(**json.load(f))
        return cls()


@dataclass
class FocusEvent:
    timestamp: str
    status: str
    duration: float = 0.0
    focus_score: float = 0.0
    head_position: Optional[Tuple[float, float]] = None


@dataclass
class SessionMetrics:
    user_name: str
    session_start: str
    session_end: str
    total_duration: float
    focused_time: float
    unfocused_time: float
    focus_percentage: float
    distraction_count: int
    longest_focus_streak: int
    average_focus_duration: float
    average_distraction_duration: float
    peak_focus_period: str
    worst_focus_period: str
    focus_score: float
    recommendations: List[str]

# ----------------------------
# Analyzer, Visualizer, Report
# ----------------------------


class FocusAnalyzer:
    def __init__(self):
        self.events: List[FocusEvent] = []
        self.focus_scores = deque(maxlen=10000)

    def add_event(self, event: FocusEvent):
        self.events.append(event)

    def calculate_focus_score(self, movement: float, face_detected: bool, time_focused: float) -> float:
        score = 0.0
        if face_detected:
            score += 40
        if movement < 20:
            score += 30
        elif movement < 50:
            score += 20
        elif movement < 100:
            score += 10
        if time_focused > 300:
            score += 30
        elif time_focused > 120:
            score += 20
        elif time_focused > 60:
            score += 10
        self.focus_scores.append(score)
        return score

    def get_hourly_breakdown(self) -> Dict[int, float]:
        hourly_focus = {}
        for event in self.events:
            try:
                hour = datetime.strptime(
                    event.timestamp, "%Y-%m-%d %H:%M:%S").hour
            except Exception:
                continue
            if hour not in hourly_focus:
                hourly_focus[hour] = {'focused': 0, 'total': 0}
            hourly_focus[hour]['total'] += event.duration
            if event.status == "FOCUSED":
                hourly_focus[hour]['focused'] += event.duration
        return {h: (data['focused'] / data['total'] * 100) if data['total'] > 0 else 0
                for h, data in hourly_focus.items()}

    def generate_recommendations(self, metrics: SessionMetrics) -> List[str]:
        recs = []
        if metrics.focus_percentage < 50:
            recs.append(
                "Focus level is below 50%. Consider a quieter environment.")
        if metrics.distraction_count > 10:
            recs.append("High distraction count. Use app/phone blockers.")
        if metrics.average_focus_duration < 300:
            recs.append(
                "Short focus periods. Consider short meditation or Pomodoro.")
        if metrics.longest_focus_streak < 10:
            recs.append("Try Pomodoro: 25 minutes focus, 5 minute break.")
        if len(recs) == 0:
            recs.append("Excellent focus session! Keep it up.")
        return recs


class Visualizer:
    def __init__(self, config: Config):
        self.config = config
        self.movement_trail = deque(maxlen=config.trail_length)
        self.colors = {
            'focused': (0, 255, 0),
            'distracted': (0, 0, 255),
            'warning': (0, 165, 255),
            'info': (255, 255, 255),
            'background': (0, 0, 0),
            'graph_bg': (40, 40, 40),
            'graph_line': (100, 100, 100)
        }

    def draw_dashboard(self, frame, metrics: dict, focus_history: deque):
        h, w = frame.shape[:2]
        overlay = frame.copy()
        # bottom panel
        cv2.rectangle(overlay, (0, h - 200), (w, h),
                      self.colors['background'], -1)
        cv2.addWeighted(overlay, 0.75, frame, 0.25, 0, frame)

        status_color = self.colors['focused'] if metrics['focused'] else self.colors['distracted']
        cv2.circle(frame, (30, h - 170), 12, status_color, -1)

        font = cv2.FONT_HERSHEY_SIMPLEX
        y = h - 165
        info_lines = [
            (f"User: {metrics['name']}", 0.7, self.colors['info'], 2),
            (f"Status: {metrics['status']}", 0.8, status_color, 2),
            (f"Focus: {metrics['focus_percent']:.1f}% | Score: {metrics['focus_score']:.0f}/100",
             0.7, self.colors['info'], 2),
            (f"Session: {self._format_duration(metrics['total_time'])} | Distractions: {metrics['distraction_count']}",
             0.6, self.colors['info'], 1),
            (f"Streak: {metrics['current_streak']} | Best: {metrics['max_streak']}",
             0.6, self.colors['warning'], 1),
        ]
        for i, (text, scale, color, thick) in enumerate(info_lines):
            cv2.putText(frame, text, (50, y + i * 30),
                        font, scale, color, thick)

        self._draw_focus_graph(frame, focus_history, w, h)
        self._draw_quality_bar(frame, metrics['focus_score'], w, h)
        return frame

    def _draw_focus_graph(self, frame, history, w, h):
        graph_x, graph_y = w - 320, h - 195
        graph_w, graph_h = 300, 120
        cv2.rectangle(frame, (graph_x, graph_y), (graph_x + graph_w,
                      graph_y + graph_h), self.colors['graph_bg'], -1)
        cv2.rectangle(frame, (graph_x, graph_y), (graph_x + graph_w,
                      graph_y + graph_h), self.colors['graph_line'], 2)
        for i in range(0, 101, 25):
            y = graph_y + graph_h - int(i * graph_h / 100)
            cv2.line(frame, (graph_x, y),
                     (graph_x + graph_w, y), (70, 70, 70), 1)
            cv2.putText(frame, f"{i}", (graph_x - 25, y + 5),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.35, (180, 180, 180), 1)
        cv2.putText(frame, "Focus Timeline", (graph_x + 10, graph_y - 8),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)

        if len(history) > 1:
            points = []
            for i, pct in enumerate(history):
                x = graph_x + int(i * graph_w / (len(history) - 1))
                y = graph_y + graph_h - int(pct * graph_h / 100)
                points.append([x, y])
            pts = np.array(points, np.int32)
            cv2.polylines(frame, [pts], False, (0, 255, 100), 2, cv2.LINE_AA)
            if len(points) > 0:
                fill_pts = points + \
                    [[graph_x + graph_w, graph_y + graph_h],
                        [graph_x, graph_y + graph_h]]
                cv2.fillPoly(
                    frame, [np.array(fill_pts, np.int32)], (0, 100, 50), cv2.LINE_AA)

    def _draw_quality_bar(self, frame, score, w, h):
        bar_x, bar_y = 50, h - 50
        bar_w, bar_h = 300, 25
        cv2.rectangle(frame, (bar_x, bar_y), (bar_x + bar_w,
                      bar_y + bar_h), (60, 60, 60), -1)
        fill_w = int((score / 100) * bar_w)
        color = self._get_quality_color(score)
        cv2.rectangle(frame, (bar_x, bar_y),
                      (bar_x + fill_w, bar_y + bar_h), color, -1)
        cv2.rectangle(frame, (bar_x, bar_y), (bar_x + bar_w,
                      bar_y + bar_h), (200, 200, 200), 2)
        cv2.putText(frame, "Quality", (bar_x, bar_y - 8),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)

    def _get_quality_color(self, score):
        if score >= 80:
            return (0, 255, 0)
        elif score >= 60:
            return (0, 255, 255)
        elif score >= 40:
            return (0, 165, 255)
        else:
            return (0, 0, 255)

    def _format_duration(self, seconds):
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        if hours > 0:
            return f"{hours}h {minutes}m"
        return f"{minutes}m {secs}s"

    def draw_movement_trail(self, frame, position):
        if self.config.show_movement_trail:
            self.movement_trail.append(position)
            pts = list(self.movement_trail)
            for i in range(1, len(pts)):
                alpha = i / len(pts)
                color = tuple(int(c * alpha) for c in (0, 255, 255))
                cv2.line(frame, tuple(
                    map(int, pts[i-1])), tuple(map(int, pts[i])), color, 2)


class ReportGenerator:
    def __init__(self, output_dir: str = "reports"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)

    def generate_report(self, metrics: SessionMetrics, analyzer: FocusAnalyzer):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        csv_path = self.output_dir / \
            f"focus_log_{metrics.user_name}_{timestamp}.csv"
        df = pd.DataFrame([asdict(e) for e in analyzer.events])
        if not df.empty:
            df.to_csv(csv_path, index=False)
        summary_path = self.output_dir / \
            f"summary_{metrics.user_name}_{timestamp}.csv"
        pd.DataFrame([asdict(metrics)]).to_csv(summary_path, index=False)
        self._generate_charts(metrics, analyzer, timestamp)
        return csv_path, summary_path

    def _generate_charts(self, metrics: SessionMetrics, analyzer: FocusAnalyzer, timestamp: str):
        fig, axes = plt.subplots(2, 2, figsize=(15, 10))
        fig.suptitle(
            f'Focus Analysis Report - {metrics.user_name}', fontsize=16, fontweight='bold')
        ax1 = axes[0, 0]
        sizes = [metrics.focused_time, metrics.unfocused_time]
        colors = ['#2ecc71', '#e74c3c']
        ax1.pie(sizes, labels=['Focused', 'Unfocused'],
                colors=colors, autopct='%1.1f%%', startangle=90)
        ax1.set_title('Time Distribution')

        ax2 = axes[0, 1]
        if analyzer.focus_scores:
            smooth_scores = gaussian_filter1d(
                list(analyzer.focus_scores), sigma=2)
            ax2.plot(smooth_scores, linewidth=2)
            ax2.fill_between(range(len(smooth_scores)),
                             smooth_scores, alpha=0.3)
            ax2.set_title('Focus Quality Over Time')
            ax2.set_xlabel('Time (frames)')
            ax2.set_ylabel('Focus Score')
            ax2.grid(True, alpha=0.3)

        ax3 = axes[1, 0]
        hourly = analyzer.get_hourly_breakdown()
        if hourly:
            hours = sorted(hourly.keys())
            percentages = [hourly[h] for h in hours]
            ax3.bar(hours, percentages, alpha=0.7)
            ax3.set_title('Focus by Hour')
            ax3.set_xlabel('Hour of Day')
            ax3.set_ylabel('Focus %')
            ax3.grid(True, alpha=0.3)

        ax4 = axes[1, 1]
        ax4.axis('off')
        metrics_text = f"""
Session Duration: {timedelta(seconds=int(metrics.total_duration))}
Focus Percentage: {metrics.focus_percentage:.1f}%
Focus Score: {metrics.focus_score:.0f}/100

Distractions: {metrics.distraction_count}
Longest Streak: {metrics.longest_focus_streak}

Avg Focus Duration: {metrics.average_focus_duration:.1f}s
Avg Distraction: {metrics.average_distraction_duration:.1f}s

Peak Period: {metrics.peak_focus_period}
Worst Period: {metrics.worst_focus_period}
"""
        ax4.text(0.1, 0.9, metrics_text, transform=ax4.transAxes, fontsize=11, verticalalignment='top',
                 family='monospace', bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.3))
        plt.tight_layout()
        chart_path = self.output_dir / \
            f"analysis_{metrics.user_name}_{timestamp}.png"
        plt.savefig(chart_path, dpi=300, bbox_inches='tight')
        plt.close()
        print(f"Charts saved: {chart_path}")

# ----------------------------
# Video processing thread
# ----------------------------


class VideoWorker(QThread):
    frame_ready = pyqtSignal(QtGui.QImage)
    status_log = pyqtSignal(str)
    finished_session = pyqtSignal(object, object)  # metrics, analyzer

    def __init__(self, username: str, config: Config):
        super().__init__()
        self.username = username
        self.config = config
        self.analyzer = FocusAnalyzer()
        self.visualizer = Visualizer(config)
        self.report_gen = ReportGenerator()
        self.face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
        self.eye_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + "haarcascade_eye.xml")
        if self.face_cascade.empty():
            raise IOError("Haar cascade not found!")
        # state
        self.state = {
            'face_miss_counter': 0,
            'focus_state': False,
            'focused_time': 0.0,
            'unfocused_time': 0.0,
            'start_time': time.time(),
            'last_status_change': time.time(),
            'prev_cx': None,
            'prev_cy': None,
            'distracted_since': None,
            'distraction_count': 0,
            'was_distracted': False,
            'current_streak': 0,
            'max_streak': 0,
            'focus_history': deque(maxlen=self.config.graph_length),
            'last_break_reminder': time.time(),
            'frame_count': 0,
            'fps': 0.0,
            'fps_time': time.time()
        }
        self._running = True
        self._paused = False
        # init audio
        self.alert_sound = None
        self._init_audio()

    def _init_audio(self):
        if not self.config.sound_enabled:
            return
        try:
            pygame.mixer.init(frequency=22050, size=-
                              16, channels=1, buffer=512)
            t = np.linspace(0, self.config.alert_duration, int(
                22050 * self.config.alert_duration), False)
            wave = np.sin(2 * np.pi * self.config.alert_frequency * t) * 0.3
            samples = (wave * 32767).astype(np.int16)
            self.alert_sound = pygame.mixer.Sound(
                buffer=bytearray(samples.tobytes()))
            self.alert_sound.set_volume(0.5)
        except Exception as e:
            print("Audio init failed, disabling sound:", e)
            self.alert_sound = None

    def stop(self):
        self._running = False

    def pause(self):
        self._paused = True

    def resume(self):
        self._paused = False

    def detect_focus(self, frame, gray):
        h, w = frame.shape[:2]
        focused = False
        movement = 0.0
        faces = self.face_cascade.detectMultiScale(
            gray, scaleFactor=1.2, minNeighbors=5, minSize=self.config.min_face_size)
        if len(faces) > 0:
            self.state['face_miss_counter'] = 0
            x, y, fw, fh = max(faces, key=lambda r: r[2] * r[3])
            cx, cy = x + fw / 2, y + fh / 2
            if self.state['prev_cx'] is not None:
                movement = np.sqrt(
                    (cx - self.state['prev_cx'])**2 + (cy - self.state['prev_cy'])**2)
                cx = self.config.smoothing_alpha * cx + \
                    (1 - self.config.smoothing_alpha) * self.state['prev_cx']
                cy = self.config.smoothing_alpha * cy + \
                    (1 - self.config.smoothing_alpha) * self.state['prev_cy']
            color = (0, 255, 0) if movement < self.config.max_move_pixels else (
                0, 165, 255)
            cv2.rectangle(frame, (x, y), (x + fw, y + fh), color, 3)
            roi_gray = gray[y:y+fh, x:x+fw]
            eyes = self.eye_cascade.detectMultiScale(
                roi_gray, scaleFactor=1.1, minNeighbors=5)
            for (ex, ey, ew, eh) in eyes:
                cv2.rectangle(frame, (x+ex, y+ey),
                              (x+ex+ew, y+ey+eh), (255, 255, 0), 2)
            self.visualizer.draw_movement_trail(frame, (cx, cy))
            if self.state['prev_cx'] is None or movement <= self.config.max_move_pixels:
                focused = True
            self.state['prev_cx'], self.state['prev_cy'] = cx, cy
        else:
            self.state['face_miss_counter'] += 1
            focused = self.state['face_miss_counter'] <= self.config.face_miss_frames
        return focused, movement

    def update_state(self, focused, movement):
        curr_time = time.time()
        time_in_state = curr_time - self.state['last_status_change']
        focus_score = self.analyzer.calculate_focus_score(
            movement, self.state['face_miss_counter'] == 0, self.state['focused_time'])
        if focused != self.state['focus_state']:
            duration = time_in_state
            if self.state['focus_state']:
                self.state['focused_time'] += duration
            else:
                self.state['unfocused_time'] += duration
            event = FocusEvent(timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                               status="FOCUSED" if focused else "DISTRACTED",
                               duration=duration, focus_score=focus_score,
                               head_position=(self.state['prev_cx'], self.state['prev_cy']))
            self.analyzer.add_event(event)
            self.status_log.emit(
                f"[{event.timestamp}] -> {event.status} (Score: {focus_score:.0f}/100)")
            self.state['last_status_change'] = curr_time
            self.state['focus_state'] = focused
            if not focused:
                self.state['distracted_since'] = curr_time
                self.state['current_streak'] = 0
            else:
                self.state['distracted_since'] = None
                self.state['current_streak'] += 1
                self.state['max_streak'] = max(
                    self.state['max_streak'], self.state['current_streak'])
        else:
            if focused:
                self.state['current_streak'] += 1
                self.state['max_streak'] = max(
                    self.state['max_streak'], self.state['current_streak'])
        return focus_score

    def handle_alerts(self, frame, focused):
        curr_time = time.time()
        if (not focused and self.state['distracted_since'] and (curr_time - self.state['distracted_since'] > self.config.distraction_alert_time)):
            if self.config.visual_alert_enabled:
                cv2.putText(frame, "⚠️ DISTRACTED! REFOCUS ⚠️", (150, 60),
                            cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 255), 3)
            if self.alert_sound and not pygame.mixer.get_busy():
                try:
                    self.alert_sound.play()
                except Exception:
                    pass
            if not self.state['was_distracted']:
                self.state['distraction_count'] += 1
                self.state['was_distracted'] = True
        else:
            self.state['was_distracted'] = False

        if (self.config.break_reminder_minutes > 0 and curr_time - self.state['last_break_reminder'] > self.config.break_reminder_minutes * 60):
            cv2.putText(frame, "💡 Time for a break!", (200, 100),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 165, 0), 2)
            self.state['last_break_reminder'] = curr_time

    def run(self):
        cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        cap.set(cv2.CAP_PROP_FPS, self.config.target_fps)
        if not cap.isOpened():
            self.status_log.emit("Unable to open webcam.")
            return

        last_time = time.time()
        try:
            while self._running:
                if self._paused:
                    time.sleep(0.1)
                    continue

                ret, frame = cap.read()
                if not ret:
                    self.status_log.emit("Frame read failed, stopping.")
                    break

                frame = cv2.resize(
                    frame, None, fx=self.config.frame_resize, fy=self.config.frame_resize)
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

                focused, movement = self.detect_focus(frame, gray)
                focus_score = self.update_state(focused, movement)
                self.handle_alerts(frame, focused)

                curr_time = time.time()
                total_time = curr_time - self.state['start_time']
                focus_percent = (
                    self.state['focused_time'] / total_time * 100) if total_time > 0 else 0
                self.state['fps'] = 1 / \
                    (curr_time - self.state['fps_time'] + 1e-6)
                self.state['fps_time'] = curr_time
                self.state['focus_history'].append(focus_percent)

                display_metrics = {
                    'name': self.username,
                    'status': 'FOCUSED' if focused else 'DISTRACTED',
                    'focused': focused,
                    'focus_percent': focus_percent,
                    'focus_score': focus_score,
                    'total_time': total_time,
                    'distraction_count': self.state['distraction_count'],
                    'current_streak': self.state['current_streak'],
                    'max_streak': self.state['max_streak']
                }

                frame = self.visualizer.draw_dashboard(
                    frame, display_metrics, self.state['focus_history'])

                # draw FPS on top-left
                cv2.putText(frame, f"FPS: {self.state['fps']:.1f}", (
                    10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1)

                # convert BGR->RGB then to QImage
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                h, w, ch = rgb.shape
                bytes_per_line = ch * w
                qt_img = QtGui.QImage(
                    rgb.data, w, h, bytes_per_line, QtGui.QImage.Format.Format_RGB888)
                scaled = qt_img.scaled(
                    960, 540, Qt.AspectRatioMode.KeepAspectRatio)
                self.frame_ready.emit(scaled)

                # regulate fps
                elapsed = time.time() - last_time
                sleep_for = max(0, (1.0 / self.config.target_fps) - elapsed)
                time.sleep(sleep_for)
                last_time = time.time()

        finally:
            try:
                cap.release()
            except Exception:
                pass
            # finalize report
            self._generate_final_report()

    def _generate_final_report(self):
        end_time = time.time()
        duration = end_time - self.state['last_status_change']
        if self.state['focus_state']:
            self.state['focused_time'] += duration
        else:
            self.state['unfocused_time'] += duration

        total_time = end_time - self.state['start_time']
        focus_percent = (self.state['focused_time'] /
                         total_time * 100) if total_time > 0 else 0

        focus_events = [
            e for e in self.analyzer.events if e.status == "FOCUSED"]
        distract_events = [
            e for e in self.analyzer.events if e.status == "DISTRACTED"]
        avg_focus_duration = (
            np.mean([e.duration for e in focus_events]) if focus_events else 0)
        avg_distract_duration = (
            np.mean([e.duration for e in distract_events]) if distract_events else 0)

        hourly = self.analyzer.get_hourly_breakdown()
        if hourly:
            peak_hour = max(hourly.items(), key=lambda x: x[1])
            worst_hour = min(hourly.items(), key=lambda x: x[1])
            peak_period = f"{peak_hour[0]}:00 ({peak_hour[1]:.1f}%)"
            worst_period = f"{worst_hour[0]}:00 ({worst_hour[1]:.1f}%)"
        else:
            peak_period = "N/A"
            worst_period = "N/A"

        overall_score = (
            focus_percent * 0.4 +
            min(100, self.state['max_streak'] * 5) * 0.3 +
            max(0, 100 - self.state['distraction_count'] * 5) * 0.3
        )

        metrics = SessionMetrics(
            user_name=self.username,
            session_start=datetime.fromtimestamp(
                self.state['start_time']).strftime("%Y-%m-%d %H:%M:%S"),
            session_end=datetime.fromtimestamp(
                end_time).strftime("%Y-%m-%d %H:%M:%S"),
            total_duration=total_time,
            focused_time=self.state['focused_time'],
            unfocused_time=self.state['unfocused_time'],
            focus_percentage=focus_percent,
            distraction_count=self.state['distraction_count'],
            longest_focus_streak=self.state['max_streak'],
            average_focus_duration=avg_focus_duration,
            average_distraction_duration=avg_distract_duration,
            peak_focus_period=peak_period,
            worst_focus_period=worst_period,
            focus_score=overall_score,
            recommendations=[]
        )

        metrics.recommendations = self.analyzer.generate_recommendations(
            metrics)
        if self.analyzer.events:
            csv_path, summary_path = self.report_gen.generate_report(
                metrics, self.analyzer)
        else:
            csv_path = summary_path = None

        # emit finished signal with metrics & analyzer
        self.finished_session.emit(metrics, self.analyzer)
        self.status_log.emit("Session report generated.")
        if csv_path:
            self.status_log.emit(f"Saved: {csv_path} and {summary_path}")

# ----------------------------
# Main PyQt GUI
# ----------------------------


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Focus Tracker Pro - GUI Edition")
        self.setGeometry(100, 100, 1000, 700)
        self.config = Config.load("focus_config.json")
        if not Path("focus_config.json").exists():
            self.config.save("focus_config.json")

        self._build_ui()
        self.worker: Optional[VideoWorker] = None

    def _build_ui(self):
        central = QWidget()
        main_layout = QVBoxLayout()
        top_h = QHBoxLayout()

        # video display
        self.video_label = QLabel("Camera preview will appear here.")
        self.video_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.video_label.setFixedSize(960, 540)
        self.video_label.setStyleSheet("background: #111; color: #ddd;")
        # controls
        controls = QVBoxLayout()
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Enter your name (default 'User')")
        start_btn = QPushButton("Start")
        stop_btn = QPushButton("Stop")
        pause_btn = QPushButton("Pause")
        resume_btn = QPushButton("Resume")
        savecfg_btn = QPushButton("Save Config")
        start_btn.clicked.connect(self.start_session)
        stop_btn.clicked.connect(self.stop_session)
        pause_btn.clicked.connect(self.pause_session)
        resume_btn.clicked.connect(self.resume_session)
        savecfg_btn.clicked.connect(self.save_config)

        # status log
        self.log_label = QLabel("Ready.")
        self.log_label.setWordWrap(True)
        self.log_label.setFixedHeight(60)
        self.log_label.setStyleSheet(
            "background: #222; color: #fff; padding: 6px;")

        controls.addWidget(self.name_input)
        controls.addWidget(start_btn)
        controls.addWidget(pause_btn)
        controls.addWidget(resume_btn)
        controls.addWidget(stop_btn)
        controls.addWidget(savecfg_btn)
        controls.addStretch()

        top_h.addWidget(self.video_label)
        top_h.addLayout(controls)

        main_layout.addLayout(top_h)
        main_layout.addWidget(self.log_label)
        central.setLayout(main_layout)
        self.setCentralWidget(central)

    def start_session(self):
        username = self.name_input.text().strip() or "User"
        if self.worker and self.worker.isRunning():
            QMessageBox.information(
                self, "Already running", "A session is already running.")
            return
        self.worker = VideoWorker(username, self.config)
        self.worker.frame_ready.connect(self.update_frame)
        self.worker.status_log.connect(self.log)
        self.worker.finished_session.connect(self.session_finished)
        self.worker.start()
        self.log(f"Session started for {username}")

    def stop_session(self):
        if self.worker:
            self.worker.stop()
            self.worker.wait(2000)
            self.log("Session stopped.")
            # ensure pygame released
            try:
                pygame.mixer.quit()
            except Exception:
                pass

    def pause_session(self):
        if self.worker:
            self.worker.pause()
            self.log("Session paused.")

    def resume_session(self):
        if self.worker:
            self.worker.resume()
            self.log("Session resumed.")

    def save_config(self):
        self.config.save("focus_config.json")
        self.log("Configuration saved to focus_config.json")

    @QtCore.pyqtSlot(QtGui.QImage)
    def update_frame(self, qimg: QtGui.QImage):
        self.video_label.setPixmap(QtGui.QPixmap.fromImage(qimg))

    @QtCore.pyqtSlot(str)
    def log(self, text: str):
        ts = datetime.now().strftime("%H:%M:%S")
        self.log_label.setText(f"[{ts}] {text}")

    @QtCore.pyqtSlot(object, object)
    def session_finished(self, metrics: SessionMetrics, analyzer: FocusAnalyzer):
        # Show summary dialog
        msg = (f"Session complete for {metrics.user_name}\n"
               f"Duration: {timedelta(seconds=int(metrics.total_duration))}\n"
               f"Focus: {metrics.focus_percentage:.1f}%  Score: {metrics.focus_score:.0f}/100\n"
               f"Distractions: {metrics.distraction_count}\n")
        QMessageBox.information(self, "Session Complete", msg)
        # show recommendations in the log
        for rec in metrics.recommendations:
            self.log(f"REC: {rec}")

    def closeEvent(self, event):
        # ensure worker stops cleanly
        if self.worker and self.worker.isRunning():
            self.worker.stop()
            self.worker.wait(2000)
        try:
            pygame.mixer.quit()
        except Exception:
            pass
        event.accept()

# ----------------------------
# Entry point
# ----------------------------


def main():
    app = QtWidgets.QApplication(sys.argv)
    win = MainWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
