# 🌊 HydroScan AI - File Scanner & Duplicate Finder

HydroScan AI is a modern, high-performance desktop application for directory scanning, storage breakdown analysis, and exact hash-based duplicate detection built with Python and CustomTkinter.

![Theme](https://img.shields.io/badge/Theme-Dark_Mode-0B0F19)
![License](https://img.shields.io/badge/License-MIT-10B981)

## 🎨 Key UI/UX Highlights

- **Dark Aesthetics**: Deep Black (`#0B0F19`) background paired with Crisp White text.
- **Bold Palette**:
  - **Emerald Green (`#10B981`)**: Primary actions, scanning metrics, and space recovery status.
  - **Vibrant Red (`#EF4444`)**: Duplicate alerts, warning banners, and delete controls.
  - **Electric Yellow (`#FACC15`)**: AI Storage Intelligence highlights and recommendations.
  - **Neon Cyan (`#00E5FF`)**: Water Drop branding badge and icon styling.
- **Water Drop Branding**: Custom programmatically generated glossy Water Drop window icon.
- **60 FPS Responsive UI**: Background multithreading with thread-safe queue updates prevents UI freezing during heavy IO traversal.

---

## ⚡ Core Features

1. **Directory Scanner**:
   - Traverses files recursively with optional min-size filters and hidden file filtering.
   - Calculates total size, total file count, and folder counts in real-time.
2. **Exact Hash Duplicate Detection**:
   - Uses cryptographic SHA-256 or MD5 hashing.
   - 2-Phase fast algorithm: Groups files by byte size first to skip unique files before performing chunked hashing.
   - Intelligent auto-selection rules: "Keep Oldest Version" or "Keep Newest Version".
3. **🤖 AI Storage Intelligence**:
   - Human-readable natural storage summary.
   - Identifies category dominance (e.g. Media vs Documents), duplicate redundancy percentages, and heavyweight files (>100MB).
4. **Category & Extension Breakdown**:
   - Visual progress bars for Images, Videos, Documents, Audio, Archives, Code, Executables, and Misc.
5. **Top Heavyweights Tab**:
   - Lists the 50 largest files in the scanned folder with quick "Open Location" actions.
6. **CSV Audit Report Export**:
   - Export detailed duplicate reports to CSV for audit and archival purposes.

---

## 🚀 Installation & Usage Instructions

### 1. Requirements
Ensure Python 3.9+ is installed on your system.

### 2. Install Required Packages
```bash
pip install customtkinter pillow matplotlib
```

### 3. Launch Application
```bash
python file_scanner_app.py
```

---

## 📁 File Structure

- `file_scanner_app.py`: Standalone single-file Python desktop application with built-in Water Drop icon generator.
- `README.md`: Setup and usage guide.
