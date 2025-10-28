# 🎯 Focus Tracker Pro

<div align="center">

![Python Version](https://img.shields.io/badge/python-3.8%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)
![OpenCV](https://img.shields.io/badge/OpenCV-4.x-red)
![Status](https://img.shields.io/badge/status-active-success)

**An advanced AI-powered study monitoring system that tracks your focus in real-time using computer vision.**

[Features](#-features) • [Installation](#-installation) • [Usage](#-usage) • [Demo](#-demo) • [Documentation](#-documentation) • [Contributing](#-contributing)

</div>

---

## 📋 Table of Contents

- [Overview](#-overview)
- [Features](#-features)
- [Demo](#-demo)
- [Installation](#-installation)
- [Quick Start](#-quick-start)
- [Usage](#-usage)
- [Configuration](#-configuration)
- [Reports & Analytics](#-reports--analytics)
- [How It Works](#-how-it-works)
- [Troubleshooting](#-troubleshooting)
- [Contributing](#-contributing)
- [License](#-license)
- [Acknowledgments](#-acknowledgments)

---

## 🌟 Overview

**Focus Tracker Pro** is a professional-grade study monitoring application that uses your webcam and computer vision to track your concentration levels in real-time. Perfect for students, researchers, remote workers, and anyone looking to improve their focus and productivity.

### Why Focus Tracker Pro?

- 📊 **Real-time Analytics**: Get instant feedback on your focus levels
- 🎯 **AI-Powered Detection**: Advanced face and eye tracking algorithms
- 📈 **Detailed Reports**: Comprehensive visualizations and statistics
- 🔔 **Smart Alerts**: Customizable audio and visual notifications
- 🎨 **Beautiful UI**: Modern, intuitive dashboard with real-time graphs
- 🔒 **Privacy First**: All processing happens locally on your machine

---

## ✨ Features

### 🔍 Advanced Detection
- **Multi-face detection** with Haar Cascade classifiers
- **Eye tracking** for improved accuracy
- **Movement analysis** with smoothing algorithms
- **Head position tracking** with visual trails
- **Configurable sensitivity** and thresholds

### 📊 Real-Time Monitoring
- **Live focus percentage** display
- **Focus quality score** (0-100) based on multiple factors
- **Real-time timeline graph** with gradient visualization
- **FPS counter** for performance monitoring
- **Streak tracking** (current and maximum)
- **Distraction counter** with event logging

### 🎨 Professional Visualization
- **Interactive dashboard** with semi-transparent overlay
- **Quality bar indicator** with color coding
- **Movement trail visualization**
- **Eye detection markers**
- **Hourly performance breakdown**
- **Modern color scheme** and typography

### 📈 Comprehensive Analytics
- **Focus vs Unfocused time** distribution
- **Focus quality timeline** with trend analysis
- **Hourly performance breakdown**
- **Peak and worst performance periods**
- **Average focus/distraction duration**
- **Personalized recommendations**

### 🔔 Smart Alerts
- **Distraction alerts** (visual + audio)
- **Pomodoro break reminders** (25-minute intervals)
- **Configurable alert sounds** and frequencies
- **Visual warning overlays**
- **Non-intrusive notifications**

### 📁 Detailed Reporting
- **CSV logs** with timestamped events
- **Statistical summaries** in CSV format
- **Visual charts** (pie, line, bar graphs)
- **PDF-ready visualizations**
- **Exportable data** for further analysis

### ⚙️ Customization
- **JSON configuration** for all settings
- **Adjustable detection parameters**
- **Custom alert preferences**
- **Configurable graph lengths**
- **FPS and performance tuning**

---

## 🎬 Demo

### Main Dashboard
```
┌─────────────────────────────────────────────────────────┐
│  Focus Tracker Pro - Advanced Edition                   │
│                                                          │
│  ● FOCUSED                        Focus Timeline        │
│  User: John Doe                   ╭─────────────────╮  │
│  Status: FOCUSED                  │    ___          │  │
│  Focus: 87.3% | Score: 92/100     │   /   \___      │  │
│  Session: 45m 23s | Distractions: 3│  /        \__   │  │
│  Streak: 15 | Best: 23            │ /            \  │  │
│                                    ╰─────────────────╯  │
│  Quality: [████████████████░░░░] 92%                    │
└─────────────────────────────────────────────────────────┘
```

### Sample Report Output
<img width="1696" height="916" alt="image" src="https://github.com/user-attachments/assets/8e406bb4-55ce-4891-91a1-311fd916d670" />


<img width="4465" height="2955" alt="analysis_lovnish_20251029_014221" src="https://github.com/user-attachments/assets/73f81210-cad8-4546-a181-560eb872aa8f" />


*charts showing focus distribution, timeline, and hourly breakdown*

---

## 🚀 Installation

### Prerequisites

- **Python 3.8 or higher**
- **Webcam** (built-in or external)
- **Operating System**: Windows, macOS, or Linux

### Step 1: Clone the Repository

```bash
git clone https://github.com/yourusername/focus-tracker-pro.git
cd focus-tracker-pro
```

### Step 2: Create Virtual Environment (Recommended)

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS/Linux
python3 -m venv venv
source venv/bin/activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Requirements.txt
```text
opencv-python>=4.5.0
numpy>=1.19.0
pandas>=1.2.0
pygame>=2.0.0
PyQt6>=6.0.0
matplotlib>=3.3.0
scipy>=1.6.0
```

### Step 4: Verify Installation

```bash
python focus_tracker_pro.py --help
```

## 🎯 Quick Start

### Basic Usage

```bash
python focus_tracker_pro.py
```

1. **Enter your name** when prompted
2. **Position yourself** in front of the webcam
3. **Start studying** - the tracker will monitor your focus automatically
4. **Press Q** to quit and generate your report

### First Run

On first run, the application will:
1. Create a `focus_config.json` file with default settings
2. Create a `reports/` directory for storing reports
3. Prompt you to enter your name
4. Start tracking immediately

---

## 💻 Usage

### Keyboard Controls

| Key | Action |
|-----|--------|
| `Q` or `ESC` | Quit and generate report |
| `P` | Pause/Resume tracking |
| `R` | Reset current session |

### Understanding the Dashboard

#### Status Indicator
- **Green Circle (●)**: Currently focused
- **Red Circle (●)**: Currently distracted

#### Metrics Explained
- **Focus %**: Percentage of time spent focused
- **Score**: Real-time focus quality (0-100)
  - 80-100: Excellent focus
  - 60-79: Good focus
  - 40-59: Moderate focus
  - 0-39: Poor focus
- **Streak**: Consecutive focus state changes
- **Distractions**: Total number of distraction events (>3 seconds)

#### Timeline Graph
- Shows focus percentage over time
- Green line indicates high focus
- Area fill provides visual emphasis
- Updates in real-time

#### Quality Bar
- Color-coded indicator of current focus quality
- Green: Excellent (80-100)
- Yellow: Good (60-79)
- Orange: Moderate (40-59)
- Red: Poor (0-39)

---

## ⚙️ Configuration

### Config File: `focus_config.json`

The application creates a configuration file on first run. You can customize all parameters:

```json
{
  "face_miss_frames": 10,
  "frame_resize": 0.7,
  "max_move_pixels": 150,
  "min_face_size": [80, 80],
  "smoothing_alpha": 0.7,
  "distraction_alert_time": 3.0,
  "sound_enabled": true,
  "visual_alert_enabled": true,
  "alert_frequency": 1000,
  "alert_duration": 0.5,
  "graph_length": 150,
  "show_face_landmarks": true,
  "show_movement_trail": true,
  "trail_length": 30,
  "target_fps": 30,
  "skip_frames": 0,
  "auto_pause_minutes": 0,
  "break_reminder_minutes": 25
}
```

### Configuration Parameters

#### Detection Settings
- `face_miss_frames`: Frames before considering face lost (default: 10)
- `frame_resize`: Video frame scaling factor (default: 0.7)
- `max_move_pixels`: Maximum head movement for focus (default: 150)
- `min_face_size`: Minimum face detection size in pixels (default: [80, 80])
- `smoothing_alpha`: Movement smoothing factor 0-1 (default: 0.7)

#### Alert Settings
- `distraction_alert_time`: Seconds before alert triggers (default: 3.0)
- `sound_enabled`: Enable audio alerts (default: true)
- `visual_alert_enabled`: Enable visual warnings (default: true)
- `alert_frequency`: Alert tone frequency in Hz (default: 1000)
- `alert_duration`: Alert sound length in seconds (default: 0.5)

#### Visualization Settings
- `graph_length`: Data points in timeline graph (default: 150)
- `show_face_landmarks`: Show eye detection markers (default: true)
- `show_movement_trail`: Show head movement trail (default: true)
- `trail_length`: Number of trail points (default: 30)

#### Performance Settings
- `target_fps`: Target frame rate (default: 30)
- `skip_frames`: Frames to skip for performance (default: 0)

#### Session Settings
- `auto_pause_minutes`: Auto-pause after inactivity (0 = disabled)
- `break_reminder_minutes`: Minutes between break reminders (default: 25)

---

## 📊 Reports & Analytics

### Generated Files

After each session, the following files are created in the `reports/` directory:

1. **Detailed Log** (`focus_log_[name]_[timestamp].csv`)
   - Timestamped events
   - Status changes (FOCUSED/DISTRACTED)
   - Duration of each state
   - Focus scores
   - Head positions

2. **Session Summary** (`summary_[name]_[timestamp].csv`)
   - Total session duration
   - Focused/unfocused time
   - Focus percentage
   - Distraction count
   - Longest streak
   - Average durations
   - Peak/worst periods
   - Overall focus score
   - Personalized recommendations

3. **Visual Analytics** (`analysis_[name]_[timestamp].png`)
   - Focus vs Unfocused pie chart
   - Focus quality timeline
   - Hourly performance breakdown
   - Key metrics summary

### Sample Report

```
✅ SESSION COMPLETE
────────────────────────────────────────────────────────────
👤 User: John Doe
⏱️  Duration: 1:23:45
🎯 Focus: 87.3%
⭐ Score: 92/100
🔥 Best Streak: 23
⚠️  Distractions: 3
────────────────────────────────────────────────────────────

💡 RECOMMENDATIONS:
  1. Excellent focus session! Keep up the great work.
  2. Your peak focus time is 14:00-15:00. Schedule important tasks then.

📁 Reports saved:
  • Detailed log: reports/focus_log_John_20231029_143022.csv
  • Summary: reports/summary_John_20231029_143022.csv
  • Charts: reports/analysis_John_20231029_143022.png
═══════════════════════════════════════════════════════════
```

### Understanding Recommendations

The AI analyzes your session and provides personalized tips:

- **Low focus (<50%)**: Environment and tool suggestions
- **High distractions (>10)**: Distraction management tips
- **Short focus periods (<5min)**: Concentration building exercises
- **Low streaks (<10)**: Pomodoro technique recommendations
- **Excellent performance**: Positive reinforcement and optimal timing

---

## 🔬 How It Works

### Detection Pipeline

```
┌─────────────┐
│   Webcam    │
│   Input     │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│  Frame      │
│  Processing │
└──────┬──────┘
       │
       ▼
┌─────────────┐    ┌──────────────┐
│    Face     │───▶│     Eye      │
│  Detection  │    │   Detection  │
└──────┬──────┘    └──────┬───────┘
       │                  │
       └──────┬───────────┘
              │
              ▼
       ┌─────────────┐
       │  Movement   │
       │  Analysis   │
       └──────┬──────┘
              │
              ▼
       ┌─────────────┐
       │Focus Score  │
       │ Calculation │
       └──────┬──────┘
              │
              ▼
       ┌─────────────┐
       │ Visualization│
       │  & Alerts   │
       └─────────────┘
```

### Focus Score Algorithm

The focus quality score (0-100) is calculated based on:

1. **Face Detection (40 points)**
   - Face present and properly detected

2. **Movement Stability (30 points)**
   - <20 pixels: 30 points
   - 20-50 pixels: 20 points
   - 50-100 pixels: 10 points
   - >100 pixels: 0 points

3. **Time Consistency (30 points)**
   - >5 minutes focused: 30 points
   - 2-5 minutes: 20 points
   - 1-2 minutes: 10 points
   - <1 minute: 0 points

### Privacy & Security

- ✅ **All processing is local** - no data sent to external servers
- ✅ **No video recording** - only live processing
- ✅ **No cloud storage** - all reports saved locally
- ✅ **Open source** - inspect the code yourself
- ✅ **Webcam indicator** - you control when tracking is active

---

## 🐛 Troubleshooting

### Common Issues

#### Webcam Not Detected

```bash
IOError: Cannot access webcam!
```

**Solutions:**
- Check webcam permissions in system settings
- Close other applications using the webcam
- Try a different camera index: Change `cv2.VideoCapture(0)` to `cv2.VideoCapture(1)`
- On Windows, install DirectShow drivers

#### Haar Cascade Not Found

```bash
IOError: Haar cascade not found!
```

**Solutions:**
- Reinstall OpenCV: `pip install --upgrade opencv-python`
- Verify installation: `python -c "import cv2; print(cv2.__version__)"`

#### Low FPS / Performance Issues

**Solutions:**
- Reduce `frame_resize` in config (e.g., 0.5)
- Increase `skip_frames` to process fewer frames
- Lower `target_fps` setting
- Close other resource-intensive applications
- Disable `show_movement_trail` for better performance

#### PyQt6 Import Error

```bash
ModuleNotFoundError: No module named 'PyQt6'
```

**Solutions:**
- Install PyQt6: `pip install PyQt6`
- On Linux: `sudo apt-get install python3-pyqt6`

#### False Positives (Incorrect Focus Detection)

**Solutions:**
- Adjust `max_move_pixels` for your setup
- Increase `face_miss_frames` for less sensitivity
- Ensure good lighting conditions
- Position camera at eye level
- Remove distracting background movement

---

## 🤝 Contributing

We welcome contributions! Here's how you can help:

### Ways to Contribute

- 🐛 **Report bugs** via GitHub Issues
- 💡 **Suggest features** or improvements
- 📝 **Improve documentation**
- 🔧 **Submit pull requests**
- ⭐ **Star the repository** to show support

### Development Setup

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/amazing-feature`
3. Make your changes
4. Run tests (if available)
5. Commit: `git commit -m 'Add amazing feature'`
6. Push: `git push origin feature/amazing-feature`
7. Open a Pull Request

### Code Style

- Follow PEP 8 guidelines
- Use type hints where applicable
- Add docstrings to classes and functions
- Keep functions focused and modular
- Comment complex algorithms

---

## 📜 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

```
MIT License

Copyright (c) 2024 Focus Tracker Pro

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

[Full license text...]
```

---

## 🙏 Acknowledgments

- **OpenCV** - Computer vision library
- **Haar Cascades** - Face detection classifiers
- **PyQt6** - GUI framework
- **Matplotlib** - Visualization library
- **Pygame** - Audio playback
- **NumPy & Pandas** - Data processing

### Inspired By

- Pomodoro Technique
- Flow State Research
- Digital Wellness Movement

---

## 📞 Support

- **Issues**: [GitHub Issues](https://github.com/yourusername/focus-tracker-pro/issues)
- **Discussions**: [GitHub Discussions](https://github.com/yourusername/focus-tracker-pro/discussions)
- **Email**: support@focustrackerpro.com

---

## 🗺️ Roadmap

### Upcoming Features

- [ ] Web dashboard for long-term analytics
- [ ] Mobile app companion
- [ ] Multi-monitor support
- [ ] Custom alert sounds
- [ ] Integration with study apps (Notion, Todoist)
- [ ] Machine learning for personalized focus patterns
- [ ] Team/classroom mode
- [ ] Dark/Light theme toggle
- [ ] Export to PDF reports
- [ ] Cloud sync (optional)

---

## 📸 Screenshots

### Dashboard View
<img width="962" height="593" alt="image" src="https://github.com/user-attachments/assets/ab40fc83-21d6-4f69-8f51-fb20eec8e1b5" />


### Analytics Report
<img width="4470" height="2955" alt="analysis_Lovnish_20251029_014607" src="https://github.com/user-attachments/assets/d47b1c65-36ac-4d0d-8493-d0f4fae48beb" />


---

## 📊 Stats

![GitHub stars](https://img.shields.io/github/stars/lovnishverma/focus-tracker-pro?style=social)
![GitHub forks](https://img.shields.io/github/forks/lovnishverma/focus-tracker-pro?style=social)
![GitHub issues](https://img.shields.io/github/issues/lovnishverma/focus-tracker-pro)
![GitHub pull requests](https://img.shields.io/github/issues-pr/lovnishverma/focus-tracker-pro)

---

<div align="center">

**Made with ❤️ by lovnish verma for focused learners worldwide**

[⬆ Back to Top](#-focus-tracker-pro)


---

