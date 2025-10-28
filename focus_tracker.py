from scipy.ndimage import gaussian_filter1d
import matplotlib.pyplot as plt
import cv2
import numpy as np
import pandas as pd
import time
import json
from datetime import datetime, timedelta
from pathlib import Path
import sys
from PyQt6 import QtWidgets, QtCore
from PyQt6.QtWidgets import QLineEdit, QMessageBox
from collections import deque
import pygame
from dataclasses import dataclass, asdict
from typing import List, Dict, Optional, Tuple
import matplotlib
matplotlib.use('Agg')

# CONFIGURATION


@dataclass
class Config:
    """Configuration settings for the focus tracker"""
    # Detection parameters
    face_miss_frames: int = 10
    frame_resize: float = 0.7
    max_move_pixels: int = 150
    min_face_size: Tuple[int, int] = (80, 80)
    smoothing_alpha: float = 0.7

    # Alert settings
    distraction_alert_time: float = 3.0
    sound_enabled: bool = True
    visual_alert_enabled: bool = True
    alert_frequency: int = 1000  # Hz
    alert_duration: float = 0.5  # seconds

    # Visualization
    graph_length: int = 150
    show_face_landmarks: bool = True
    show_movement_trail: bool = True
    trail_length: int = 30

    # Performance
    target_fps: int = 30
    skip_frames: int = 0

    # Session
    auto_pause_minutes: int = 0  # 0 = disabled
    break_reminder_minutes: int = 25  # Pomodoro-style

    def save(self, path: str):
        """Save configuration to JSON"""
        with open(path, 'w') as f:
            json.dump(asdict(self), f, indent=2)

    @classmethod
    def load(cls, path: str) -> 'Config':
        """Load configuration from JSON"""
        if Path(path).exists():
            with open(path, 'r') as f:
                return cls(**json.load(f))
        return cls()


# DATA STRUCTURES
@dataclass
class FocusEvent:
    """Individual focus state change event"""
    timestamp: str
    status: str
    duration: float = 0.0
    focus_score: float = 0.0
    head_position: Optional[Tuple[float, float]] = None


@dataclass
class SessionMetrics:
    """Comprehensive session metrics"""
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
    focus_score: float  # Overall quality score 0-100
    recommendations: List[str]


# FOCUS ANALYZER
class FocusAnalyzer:
    """Advanced analytics for focus patterns"""

    def __init__(self):
        self.events: List[FocusEvent] = []
        self.focus_scores = deque(maxlen=1000)

    def add_event(self, event: FocusEvent):
        """Add focus event for analysis"""
        self.events.append(event)

    def calculate_focus_score(self, movement: float, face_detected: bool,
                              time_focused: float) -> float:
        """Calculate real-time focus quality score (0-100)"""
        score = 0.0

        # Face detection (40 points)
        if face_detected:
            score += 40

        # Movement stability (30 points)
        if movement < 20:
            score += 30
        elif movement < 50:
            score += 20
        elif movement < 100:
            score += 10

        # Time consistency (30 points)
        if time_focused > 300:  # 5 minutes
            score += 30
        elif time_focused > 120:  # 2 minutes
            score += 20
        elif time_focused > 60:  # 1 minute
            score += 10

        self.focus_scores.append(score)
        return score

    def get_hourly_breakdown(self) -> Dict[int, float]:
        """Analyze focus percentage by hour"""
        hourly_focus = {}
        for event in self.events:
            hour = datetime.strptime(event.timestamp, "%Y-%m-%d %H:%M:%S").hour
            if hour not in hourly_focus:
                hourly_focus[hour] = {'focused': 0, 'total': 0}

            hourly_focus[hour]['total'] += event.duration
            if event.status == "FOCUSED":
                hourly_focus[hour]['focused'] += event.duration

        return {h: (data['focused'] / data['total'] * 100) if data['total'] > 0 else 0
                for h, data in hourly_focus.items()}

    def generate_recommendations(self, metrics: SessionMetrics) -> List[str]:
        """Generate personalized recommendations"""
        recs = []

        if metrics.focus_percentage < 50:
            recs.append(
                "Focus level is below 50%. Consider studying in a quieter environment.")

        if metrics.distraction_count > 10:
            recs.append(
                "High distraction count detected. Try using website blockers or phone restrictions.")

        if metrics.average_focus_duration < 300:  # 5 minutes
            recs.append(
                "Short focus periods detected. Practice building concentration through meditation.")

        if metrics.longest_focus_streak < 10:
            recs.append(
                "Try the Pomodoro Technique: 25 minutes focused work, 5 minute breaks.")

        if len(recs) == 0:
            recs.append("Excellent focus session! Keep up the great work.")

        return recs


# VISUALIZATION
class Visualizer:
    """Advanced visualization and UI rendering"""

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
        """Draw comprehensive dashboard overlay"""
        h, w = frame.shape[:2]

        # Semi-transparent background
        overlay = frame.copy()
        cv2.rectangle(overlay, (0, h - 200), (w, h),
                      self.colors['background'], -1)
        cv2.addWeighted(overlay, 0.75, frame, 0.25, 0, frame)

        # Status indicator
        status_color = self.colors['focused'] if metrics['focused'] else self.colors['distracted']
        cv2.circle(frame, (30, h - 170), 12, status_color, -1)

        # Text information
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

        # Real-time graph
        self._draw_focus_graph(frame, focus_history, w, h)

        # Focus quality indicator
        self._draw_quality_bar(frame, metrics['focus_score'], w, h)

        return frame

    def _draw_focus_graph(self, frame, history, w, h):
        """Draw real-time focus percentage graph"""
        graph_x, graph_y = w - 320, h - 195
        graph_w, graph_h = 300, 120

        # Background
        cv2.rectangle(frame, (graph_x, graph_y),
                      (graph_x + graph_w, graph_y + graph_h),
                      self.colors['graph_bg'], -1)
        cv2.rectangle(frame, (graph_x, graph_y),
                      (graph_x + graph_w, graph_y + graph_h),
                      self.colors['graph_line'], 2)

        # Grid lines
        for i in range(0, 101, 25):
            y = graph_y + graph_h - int(i * graph_h / 100)
            cv2.line(frame, (graph_x, y), (graph_x + graph_w, y),
                     (70, 70, 70), 1)
            cv2.putText(frame, f"{i}", (graph_x - 25, y + 5),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.35, (180, 180, 180), 1)

        # Title
        cv2.putText(frame, "Focus Timeline", (graph_x + 10, graph_y - 8),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)

        # Plot line
        if len(history) > 1:
            points = []
            for i, pct in enumerate(history):
                x = graph_x + int(i * graph_w / (len(history) - 1))
                y = graph_y + graph_h - int(pct * graph_h / 100)
                points.append([x, y])

            # Draw gradient effect
            pts = np.array(points, np.int32)
            cv2.polylines(frame, [pts], False, (0, 255, 100), 2, cv2.LINE_AA)

            # Fill area under curve
            if len(points) > 0:
                fill_pts = points + [[graph_x + graph_w, graph_y + graph_h],
                                     [graph_x, graph_y + graph_h]]
                cv2.fillPoly(frame, [np.array(fill_pts, np.int32)],
                             (0, 100, 50), cv2.LINE_AA)

    def _draw_quality_bar(self, frame, score, w, h):
        """Draw focus quality bar indicator"""
        bar_x, bar_y = 50, h - 50
        bar_w, bar_h = 300, 25

        # Background
        cv2.rectangle(frame, (bar_x, bar_y), (bar_x + bar_w, bar_y + bar_h),
                      (60, 60, 60), -1)

        # Fill based on score
        fill_w = int((score / 100) * bar_w)
        color = self._get_quality_color(score)
        cv2.rectangle(frame, (bar_x, bar_y), (bar_x + fill_w, bar_y + bar_h),
                      color, -1)

        # Border
        cv2.rectangle(frame, (bar_x, bar_y), (bar_x + bar_w, bar_y + bar_h),
                      (200, 200, 200), 2)

        # Label
        cv2.putText(frame, "Quality", (bar_x, bar_y - 8),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)

    def _get_quality_color(self, score):
        """Get color based on quality score"""
        if score >= 80:
            return (0, 255, 0)  # Green
        elif score >= 60:
            return (0, 255, 255)  # Yellow
        elif score >= 40:
            return (0, 165, 255)  # Orange
        else:
            return (0, 0, 255)  # Red

    def _format_duration(self, seconds):
        """Format seconds into readable duration"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        if hours > 0:
            return f"{hours}h {minutes}m"
        return f"{minutes}m {secs}s"

    def draw_movement_trail(self, frame, position):
        """Draw trail of head movement"""
        if self.config.show_movement_trail:
            self.movement_trail.append(position)
            for i in range(1, len(self.movement_trail)):
                alpha = i / len(self.movement_trail)
                color = tuple(int(c * alpha) for c in (0, 255, 255))
                cv2.line(frame,
                         tuple(map(int, self.movement_trail[i-1])),
                         tuple(map(int, self.movement_trail[i])),
                         color, 2)


# REPORT GENERATOR
class ReportGenerator:
    """Generate comprehensive reports with visualizations"""

    def __init__(self, output_dir: str = "reports"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)

    def generate_report(self, metrics: SessionMetrics, analyzer: FocusAnalyzer):
        """Generate comprehensive PDF report with charts"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        # Save CSV logs
        csv_path = self.output_dir / \
            f"focus_log_{metrics.user_name}_{timestamp}.csv"
        df = pd.DataFrame([asdict(e) for e in analyzer.events])
        if not df.empty:
            df.to_csv(csv_path, index=False)

        # Save summary
        summary_path = self.output_dir / \
            f"summary_{metrics.user_name}_{timestamp}.csv"
        pd.DataFrame([asdict(metrics)]).to_csv(summary_path, index=False)

        # Generate visualizations
        self._generate_charts(metrics, analyzer, timestamp)

        return csv_path, summary_path

    def _generate_charts(self, metrics: SessionMetrics, analyzer: FocusAnalyzer, timestamp: str):
        """Generate visualization charts"""
        fig, axes = plt.subplots(2, 2, figsize=(15, 10))
        fig.suptitle(
            f'Focus Analysis Report - {metrics.user_name}', fontsize=16, fontweight='bold')

        # 1. Focus vs Unfocused Time
        ax1 = axes[0, 0]
        sizes = [metrics.focused_time, metrics.unfocused_time]
        colors = ['#2ecc71', '#e74c3c']
        ax1.pie(sizes, labels=['Focused', 'Unfocused'],
                colors=colors, autopct='%1.1f%%', startangle=90)
        ax1.set_title('Time Distribution')

        # 2. Focus Timeline
        ax2 = axes[0, 1]
        if analyzer.focus_scores:
            smooth_scores = gaussian_filter1d(
                list(analyzer.focus_scores), sigma=2)
            ax2.plot(smooth_scores, color='#3498db', linewidth=2)
            ax2.fill_between(range(len(smooth_scores)),
                             smooth_scores, alpha=0.3, color='#3498db')
            ax2.set_title('Focus Quality Over Time')
            ax2.set_xlabel('Time (frames)')
            ax2.set_ylabel('Focus Score')
            ax2.grid(True, alpha=0.3)

        # 3. Hourly Performance
        ax3 = axes[1, 0]
        hourly = analyzer.get_hourly_breakdown()
        if hourly:
            hours = sorted(hourly.keys())
            percentages = [hourly[h] for h in hours]
            ax3.bar(hours, percentages, color='#9b59b6', alpha=0.7)
            ax3.set_title('Focus by Hour')
            ax3.set_xlabel('Hour of Day')
            ax3.set_ylabel('Focus %')
            ax3.grid(True, alpha=0.3)

        # 4. Key Metrics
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
        ax4.text(0.1, 0.9, metrics_text, transform=ax4.transAxes,
                 fontsize=11, verticalalignment='top', family='monospace',
                 bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.3))

        plt.tight_layout()
        chart_path = self.output_dir / \
            f"analysis_{metrics.user_name}_{timestamp}.png"
        plt.savefig(chart_path, dpi=300, bbox_inches='tight')
        plt.close()

        print(f"\n📊 Charts saved: {chart_path}")


# MAIN FOCUS TRACKER
class FocusTracker:
    """Main focus tracking application"""

    def __init__(self):
        self.config = Config.load("focus_config.json")
        self.analyzer = FocusAnalyzer()
        self.visualizer = Visualizer(self.config)
        self.report_gen = ReportGenerator()

        # Initialize components
        self._init_gui()
        self._init_audio()
        self._init_detection()
        self._init_state()

    def _init_gui(self):
        """Initialize GUI for user input"""
        app = QtWidgets.QApplication(sys.argv)

        self.user_name, ok = QtWidgets.QInputDialog.getText(
            None, "Focus Tracker Pro", "Enter your name:",
            QLineEdit.EchoMode.Normal
        )

        if not ok or not self.user_name.strip():
            self.user_name = "User"
        self.user_name = self.user_name.strip()

    def _init_audio(self):
        """Initialize audio alerts"""
        if self.config.sound_enabled:
            pygame.mixer.init(frequency=22050, size=-
                              16, channels=1, buffer=512)
            t = np.linspace(0, self.config.alert_duration,
                            int(22050 * self.config.alert_duration), False)
            wave = np.sin(2 * np.pi * self.config.alert_frequency * t) * 0.3
            samples = (wave * 32767).astype(np.int16)
            self.alert_sound = pygame.mixer.Sound(
                buffer=bytearray(samples.tobytes()))
            self.alert_sound.set_volume(0.5)

    def _init_detection(self):
        """Initialize face detection"""
        self.face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        )
        if self.face_cascade.empty():
            raise IOError("Haar cascade not found!")

        self.eye_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + "haarcascade_eye.xml"
        )

    def _init_state(self):
        """Initialize tracking state"""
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

    def detect_focus(self, frame, gray):
        """Detect focus state from frame"""
        h, w = frame.shape[:2]
        focused = False
        movement = 0.0

        # Detect faces
        faces = self.face_cascade.detectMultiScale(
            gray, scaleFactor=1.2, minNeighbors=5,
            minSize=self.config.min_face_size
        )

        if len(faces) > 0:
            self.state['face_miss_counter'] = 0

            # Get largest face
            x, y, fw, fh = max(faces, key=lambda r: r[2] * r[3])
            cx, cy = x + fw / 2, y + fh / 2

            # Apply smoothing
            if self.state['prev_cx'] is not None:
                movement = np.sqrt((cx - self.state['prev_cx'])**2 +
                                   (cy - self.state['prev_cy'])**2)
                cx = self.config.smoothing_alpha * cx + \
                    (1 - self.config.smoothing_alpha) * self.state['prev_cx']
                cy = self.config.smoothing_alpha * cy + \
                    (1 - self.config.smoothing_alpha) * self.state['prev_cy']

            # Draw face rectangle
            color = (0, 255, 0) if movement < self.config.max_move_pixels else (
                0, 165, 255)
            cv2.rectangle(frame, (x, y), (x + fw, y + fh), color, 3)

            # Detect eyes for better accuracy
            roi_gray = gray[y:y+fh, x:x+fw]
            eyes = self.eye_cascade.detectMultiScale(
                roi_gray, scaleFactor=1.1, minNeighbors=5)

            for (ex, ey, ew, eh) in eyes:
                cv2.rectangle(frame, (x+ex, y+ey),
                              (x+ex+ew, y+ey+eh), (255, 255, 0), 2)

            # Draw movement trail
            self.visualizer.draw_movement_trail(frame, (cx, cy))

            # Determine focus state
            if self.state['prev_cx'] is None or movement <= self.config.max_move_pixels:
                focused = True

            self.state['prev_cx'], self.state['prev_cy'] = cx, cy
        else:
            self.state['face_miss_counter'] += 1
            focused = self.state['face_miss_counter'] <= self.config.face_miss_frames

        return focused, movement

    def update_state(self, focused, movement):
        """Update tracking state and metrics"""
        curr_time = time.time()
        time_in_state = curr_time - self.state['last_status_change']

        # Calculate focus score
        focus_score = self.analyzer.calculate_focus_score(
            movement,
            self.state['face_miss_counter'] == 0,
            self.state['focused_time']
        )

        # State change detection
        if focused != self.state['focus_state']:
            duration = time_in_state

            # Update time counters
            if self.state['focus_state']:
                self.state['focused_time'] += duration
            else:
                self.state['unfocused_time'] += duration

            # Log event
            event = FocusEvent(
                timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                status="FOCUSED" if focused else "DISTRACTED",
                duration=duration,
                focus_score=focus_score,
                head_position=(self.state['prev_cx'], self.state['prev_cy'])
            )
            self.analyzer.add_event(event)

            print(
                f"[{event.timestamp}] -> {event.status} (Score: {focus_score:.0f}/100)")

            # Update state
            self.state['last_status_change'] = curr_time
            self.state['focus_state'] = focused

            # Handle streaks
            if not focused:
                self.state['distracted_since'] = curr_time
                self.state['current_streak'] = 0
            else:
                self.state['distracted_since'] = None
                self.state['current_streak'] += 1
                self.state['max_streak'] = max(self.state['max_streak'],
                                               self.state['current_streak'])
        else:
            if focused:
                self.state['current_streak'] += 1
                self.state['max_streak'] = max(self.state['max_streak'],
                                               self.state['current_streak'])

        return focus_score

    def handle_alerts(self, frame, focused):
        """Handle distraction alerts"""
        curr_time = time.time()

        # Distraction alert
        if (not focused and self.state['distracted_since'] and
                (curr_time - self.state['distracted_since'] > self.config.distraction_alert_time)):

            if self.config.visual_alert_enabled:
                cv2.putText(frame, "⚠️ DISTRACTED! REFOCUS ⚠️", (150, 60),
                            cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 255), 3)

            if self.config.sound_enabled and not pygame.mixer.get_busy():
                self.alert_sound.play()

            if not self.state['was_distracted']:
                self.state['distraction_count'] += 1
                self.state['was_distracted'] = True
        else:
            self.state['was_distracted'] = False

        # Break reminder (Pomodoro)
        if (self.config.break_reminder_minutes > 0 and
            curr_time - self.state['last_break_reminder'] >
                self.config.break_reminder_minutes * 60):

            cv2.putText(frame, "💡 Time for a break!", (200, 100),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 165, 0), 2)
            self.state['last_break_reminder'] = curr_time

    def run(self):
        """Main tracking loop"""
        cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        cap.set(cv2.CAP_PROP_FPS, self.config.target_fps)

        if not cap.isOpened():
            raise IOError("Cannot access webcam!")

        print("\n" + "="*60)
        print("🎯 FOCUS TRACKER PRO - Advanced Study Monitor")
        print("="*60)
        print(f"User: {self.user_name}")
        print("Controls: Q/ESC to quit | P to pause | R to reset")
        print("="*60 + "\n")

        paused = False

        try:
            while True:
                if not paused:
                    ret, frame = cap.read()
                    if not ret:
                        break

                    # Resize and convert
                    frame = cv2.resize(frame, None,
                                       fx=self.config.frame_resize,
                                       fy=self.config.frame_resize)
                    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

                    # Detect focus
                    focused, movement = self.detect_focus(frame, gray)

                    # Update state
                    focus_score = self.update_state(focused, movement)

                    # Handle alerts
                    self.handle_alerts(frame, focused)

                    # Calculate metrics
                    curr_time = time.time()
                    total_time = curr_time - self.state['start_time']
                    focus_percent = (self.state['focused_time'] / total_time * 100
                                     if total_time > 0 else 0)

                    # Update FPS
                    self.state['fps'] = 1 / \
                        (curr_time - self.state['fps_time'] + 1e-6)
                    self.state['fps_time'] = curr_time
                    self.state['focus_history'].append(focus_percent)

                    # Prepare metrics for display
                    display_metrics = {
                        'name': self.user_name,
                        'status': 'FOCUSED' if focused else 'DISTRACTED',
                        'focused': focused,
                        'focus_percent': focus_percent,
                        'focus_score': focus_score,
                        'total_time': total_time,
                        'distraction_count': self.state['distraction_count'],
                        'current_streak': self.state['current_streak'],
                        'max_streak': self.state['max_streak']
                    }

                    # Draw dashboard
                    frame = self.visualizer.draw_dashboard(
                        frame, display_metrics, self.state['focus_history']
                    )

                    # Show FPS
                    cv2.putText(frame, f"FPS: {self.state['fps']:.1f}",
                                (10, 30), cv2.FONT_HERSHEY_SIMPLEX,
                                0.6, (200, 200, 200), 1)

                # Display frame
                cv2.imshow("Focus Tracker Pro - Advanced Edition", frame)

                # Handle keyboard input
                key = cv2.waitKey(1) & 0xFF
                if key in [27, ord('q'), ord('Q')]:  # ESC or Q
                    break
                elif key in [ord('p'), ord('P')]:  # Pause
                    paused = not paused
                    print(f"{'⏸️  Paused' if paused else '▶️  Resumed'}")
                elif key in [ord('r'), ord('R')]:  # Reset
                    self._reset_session()
                    print("🔄 Session reset")

        finally:
            cap.release()
            cv2.destroyAllWindows()
            self._generate_final_report()

    def _reset_session(self):
        """Reset session statistics"""
        self.state['focused_time'] = 0.0
        self.state['unfocused_time'] = 0.0
        self.state['distraction_count'] = 0
        self.state['current_streak'] = 0
        self.state['max_streak'] = 0
        self.state['start_time'] = time.time()
        self.state['last_status_change'] = time.time()
        self.analyzer.events.clear()
        self.analyzer.focus_scores.clear()

    def _generate_final_report(self):
        """Generate comprehensive final report"""
        print("\n" + "="*60)
        print("📊 GENERATING SESSION REPORT...")
        print("="*60)

        # Finalize timing
        end_time = time.time()
        duration = end_time - self.state['last_status_change']

        if self.state['focus_state']:
            self.state['focused_time'] += duration
        else:
            self.state['unfocused_time'] += duration

        total_time = end_time - self.state['start_time']
        focus_percent = (self.state['focused_time'] / total_time * 100
                         if total_time > 0 else 0)

        # Calculate advanced metrics
        focus_events = [
            e for e in self.analyzer.events if e.status == "FOCUSED"]
        distract_events = [
            e for e in self.analyzer.events if e.status == "DISTRACTED"]

        avg_focus_duration = (np.mean([e.duration for e in focus_events])
                              if focus_events else 0)
        avg_distract_duration = (np.mean([e.duration for e in distract_events])
                                 if distract_events else 0)

        # Find peak and worst periods
        hourly = self.analyzer.get_hourly_breakdown()
        if hourly:
            peak_hour = max(hourly.items(), key=lambda x: x[1])
            worst_hour = min(hourly.items(), key=lambda x: x[1])
            peak_period = f"{peak_hour[0]}:00 ({peak_hour[1]:.1f}%)"
            worst_period = f"{worst_hour[0]}:00 ({worst_hour[1]:.1f}%)"
        else:
            peak_period = "N/A"
            worst_period = "N/A"

        # Calculate overall focus score
        overall_score = (
            focus_percent * 0.4 +  # 40% weight on focus percentage
            min(100, self.state['max_streak'] * 5) * 0.3 +  # 30% on streak
            max(0, 100 - self.state['distraction_count']
                * 5) * 0.3  # 30% on low distractions
        )

        # Create metrics object
        metrics = SessionMetrics(
            user_name=self.user_name,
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

        # Generate recommendations
        metrics.recommendations = self.analyzer.generate_recommendations(
            metrics)

        # Save reports
        if self.analyzer.events:
            csv_path, summary_path = self.report_gen.generate_report(
                metrics, self.analyzer)

            # Print summary
            print("\n SESSION COMPLETE")
            print("─" * 60)
            print(f"👤 User: {self.user_name}")
            print(f"⏱️  Duration: {timedelta(seconds=int(total_time))}")
            print(f"🎯 Focus: {focus_percent:.1f}%")
            print(f"⭐ Score: {overall_score:.0f}/100")
            print(f"🔥 Best Streak: {self.state['max_streak']}")
            print(f"⚠️  Distractions: {self.state['distraction_count']}")
            print("─" * 60)
            print("\n💡 RECOMMENDATIONS:")
            for i, rec in enumerate(metrics.recommendations, 1):
                print(f"  {i}. {rec}")
            print("\n Reports saved:")
            print(f"  • Detailed log: {csv_path}")
            print(f"  • Summary: {summary_path}")
            print("="*60 + "\n")
        else:
            print("\n  No data recorded in this session.")


# ENTRY POINT
def main():
    """Application entry point"""
    try:
        # Load or create config
        config_path = "focus_config.json"
        if not Path(config_path).exists():
            config = Config()
            config.save(config_path)
            print(f" Created default configuration: {config_path}")

        # Run tracker
        tracker = FocusTracker()
        tracker.run()

    except KeyboardInterrupt:
        print("\n\n Interrupted by user")
    except Exception as e:
        print(f"\n Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        pygame.mixer.quit()


if __name__ == "__main__":
    main()
