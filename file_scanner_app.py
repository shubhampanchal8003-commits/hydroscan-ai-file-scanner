"""
HYDROSCAN AI - Production-Ready Desktop File Scanner & Duplicate Finder
Built with CustomTkinter, Pillow, and Threading for smooth, responsive performance.

Color Palette:
- Deep Black (#0B0F19 / #121824)
- Crisp White (#FFFFFF / #E2E8F0)
- Vibrant Red (#EF4444 / #DC2626)
- Emerald Green (#10B981 / #059669)
- Electric Yellow (#FACC15 / #EAB308)
- Neon Cyan Water Accent (#00E5FF / #06B6D4)
"""

import os
import sys
import time
import math
import hashlib
import threading
import queue
import csv
from datetime import datetime
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import customtkinter as ctk
from PIL import Image, ImageDraw, ImageFilter

# Configure CustomTkinter Appearance
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

# Color Constants
COLOR_BG_DARK = "#0B0F19"
COLOR_CARD_BG = "#131C2E"
COLOR_CARD_BORDER = "#222F47"
COLOR_TEXT_PRIMARY = "#FFFFFF"
COLOR_TEXT_SECONDARY = "#94A3B8"
COLOR_EMERALD = "#10B981"
COLOR_EMERALD_HOVER = "#059669"
COLOR_RED = "#EF4444"
COLOR_RED_HOVER = "#DC2626"
COLOR_YELLOW = "#FACC15"
COLOR_YELLOW_CARD = "#1C2417"
COLOR_CYAN = "#00E5FF"
COLOR_CYAN_DARK = "#0284C7"


def generate_water_drop_icon(size=256):
    """
    Programmatically generates a glossy, high-tech 'Water Drop' icon 
    and returns a PIL Image object.
    """
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    # Outer dark glowing rounded square background
    padding = size // 16
    rect = [padding, padding, size - padding, size - padding]
    draw.rounded_rectangle(rect, radius=size//5, fill=(19, 28, 46, 255), outline=(34, 47, 71, 255), width=4)
    
    # Draw Water Drop path
    # Teardrop shape coordinates
    cx, cy = size // 2, size // 2 + 10
    r = size // 3.2
    
    # Bottom circle of drop
    drop_points = []
    tip_y = cy - r * 1.35
    
    # Left curve to tip
    for t in range(0, 101):
        angle = math.pi * 0.5 + (t / 100.0) * math.pi
        x = cx + r * math.cos(angle)
        y = cy + r * math.sin(angle)
        drop_points.append((x, y))
        
    # Top tip vertex
    drop_points.append((cx, tip_y))
    
    # Draw main water drop body (Cyan gradient simulation)
    draw.polygon(drop_points, fill=(0, 229, 255, 230))
    
    # Inner drop highlight for 3D glass effect
    inner_points = []
    r_inner = r * 0.65
    cy_inner = cy - 5
    tip_y_inner = tip_y + 15
    for t in range(0, 101):
        angle = math.pi * 0.5 + (t / 100.0) * math.pi
        x = cx + r_inner * math.cos(angle) - 5
        y = cy_inner + r_inner * math.sin(angle)
        inner_points.append((x, y))
    inner_points.append((cx - 3, tip_y_inner))
    
    draw.polygon(inner_points, fill=(255, 255, 255, 90))
    
    # Highlight gloss dot
    draw.ellipse([cx - r//3, cy - r//2, cx - r//6, cy - r//3], fill=(255, 255, 255, 200))
    
    return img


def format_bytes(bytes_num):
    """Formats bytes into human-readable size string (KB, MB, GB, TB)."""
    if bytes_num <= 0:
        return "0 B"
    units = ["B", "KB", "MB", "GB", "TB"]
    i = int(math.floor(math.log(bytes_num, 1024)))
    p = math.pow(1024, i)
    s = round(bytes_num / p, 2)
    return f"{s} {units[i]}"


def get_file_category(extension):
    """Classifies file extensions into broad functional categories."""
    ext = extension.lower().strip(".")
    categories = {
        "Images": ["jpg", "jpeg", "png", "gif", "bmp", "svg", "webp", "tiff", "ico", "raw", "heic"],
        "Videos": ["mp4", "mkv", "avi", "mov", "wmv", "flv", "webm", "m4v", "3gp"],
        "Documents": ["pdf", "docx", "doc", "txt", "xlsx", "xls", "pptx", "ppt", "csv", "epub", "odt"],
        "Audio": ["mp3", "wav", "flac", "aac", "ogg", "m4a", "wma"],
        "Archives": ["zip", "rar", "7z", "tar", "gz", "bz2", "iso"],
        "Code": ["py", "js", "html", "css", "cpp", "c", "java", "json", "xml", "php", "sh", "sql", "ts", "md"],
        "Executables": ["exe", "msi", "bat", "cmd", "ps1", "sh", "app", "dmg", "apk"]
    }
    for category, ext_list in categories.items():
        if ext in ext_list:
            return category
    return "Others"


class ScannerEngine:
    """Multithreaded background engine for directory scanning and duplicate detection."""
    
    def __init__(self, msg_queue):
        self.msg_queue = msg_queue
        self.stop_requested = False

    def scan_directory(self, target_dir, min_size_bytes=0, skip_hidden=True, use_sha256=True):
        """Main scanning worker task."""
        self.stop_requested = False
        start_time = time.time()
        
        self.msg_queue.put({"type": "status", "text": "Traversing directory files..."})
        
        total_files = 0
        total_size = 0
        total_dirs = 0
        category_stats = {
            "Images": {"count": 0, "size": 0},
            "Videos": {"count": 0, "size": 0},
            "Documents": {"count": 0, "size": 0},
            "Audio": {"count": 0, "size": 0},
            "Archives": {"count": 0, "size": 0},
            "Code": {"count": 0, "size": 0},
            "Executables": {"count": 0, "size": 0},
            "Others": {"count": 0, "size": 0}
        }
        ext_stats = {}
        file_entries = [] # List of tuples: (path, size, mtime)
        size_groups = {} # Map size -> list of paths
        
        try:
            for root_path, dirs, files in os.walk(target_dir):
                if self.stop_requested:
                    self.msg_queue.put({"type": "cancelled"})
                    return

                if skip_hidden:
                    dirs[:] = [d for d in dirs if not d.startswith('.')]
                    files = [f for f in files if not f.startswith('.')]

                total_dirs += len(dirs)

                for f in files:
                    if self.stop_requested:
                        self.msg_queue.put({"type": "cancelled"})
                        return
                    
                    full_path = os.path.join(root_path, f)
                    try:
                        stat = os.stat(full_path)
                        f_size = stat.st_size
                        mtime = stat.st_mtime
                    except (PermissionError, FileNotFoundError, OSError):
                        continue

                    if f_size < min_size_bytes:
                        continue

                    total_files += 1
                    total_size += f_size
                    
                    ext = os.path.splitext(f)[1].lower()
                    if ext not in ext_stats:
                        ext_stats[ext] = {"count": 0, "size": 0}
                    ext_stats[ext]["count"] += 1
                    ext_stats[ext]["size"] += f_size

                    cat = get_file_category(ext)
                    category_stats[cat]["count"] += 1
                    category_stats[cat]["size"] += f_size

                    file_entries.append((full_path, f_size, mtime))
                    
                    if f_size not in size_groups:
                        size_groups[f_size] = []
                    size_groups[f_size].append(full_path)

                    if total_files % 150 == 0:
                        self.msg_queue.put({
                            "type": "progress_scan",
                            "files": total_files,
                            "size": total_size,
                            "current_path": full_path
                        })

            # Phase 2: Duplicate detection via hashing (only for size collisions)
            candidate_paths = []
            for sz, paths in size_groups.items():
                if len(paths) > 1 and sz > 0:
                    candidate_paths.extend([(p, sz) for p in paths])

            self.msg_queue.put({"type": "status", "text": f"Hashing potential duplicate candidates ({len(candidate_paths)} files)..."})

            hash_groups = {} # hash -> list of dicts
            hashed_count = 0
            total_candidates = len(candidate_paths)

            for path, sz in candidate_paths:
                if self.stop_requested:
                    self.msg_queue.put({"type": "cancelled"})
                    return
                
                f_hash = self._compute_hash(path, use_sha256=use_sha256)
                if f_hash:
                    if f_hash not in hash_groups:
                        hash_groups[f_hash] = []
                    
                    try:
                        mtime = os.path.getmtime(path)
                    except OSError:
                        mtime = 0

                    hash_groups[f_hash].append({
                        "path": path,
                        "size": sz,
                        "mtime": mtime
                    })

                hashed_count += 1
                if hashed_count % 20 == 0 or hashed_count == total_candidates:
                    self.msg_queue.put({
                        "type": "progress_hash",
                        "current": hashed_count,
                        "total": total_candidates
                    })

            # Filter duplicates (hash groups with > 1 file)
            duplicate_groups = {h: files for h, files in hash_groups.items() if len(files) > 1}
            
            dup_files_count = sum(len(files) - 1 for files in duplicate_groups.values())
            dup_wasted_bytes = sum((len(files) - 1) * files[0]["size"] for files in duplicate_groups.values())

            elapsed = time.time() - start_time

            scan_results = {
                "total_files": total_files,
                "total_size": total_size,
                "total_dirs": total_dirs,
                "category_stats": category_stats,
                "ext_stats": ext_stats,
                "file_entries": file_entries,
                "duplicate_groups": duplicate_groups,
                "dup_files_count": dup_files_count,
                "dup_wasted_bytes": dup_wasted_bytes,
                "elapsed": elapsed,
                "target_dir": target_dir
            }

            self.msg_queue.put({"type": "complete", "results": scan_results})

        except Exception as e:
            self.msg_queue.put({"type": "error", "error": str(e)})

    def _compute_hash(self, filepath, use_sha256=True, chunk_size=65536):
        """Computes SHA-256 or MD5 hash of a file in chunks."""
        hasher = hashlib.sha256() if use_sha256 else hashlib.md5()
        try:
            with open(filepath, "rb") as f:
                while chunk := f.read(chunk_size):
                    if self.stop_requested:
                        return None
                    hasher.update(chunk)
            return hasher.hexdigest()
        except (PermissionError, OSError):
            return None


class HydroScanApp(ctk.CTk):
    """Main Application Window for HydroScan AI File Scanner."""
    
    def __init__(self):
        super().__init__()
        
        self.title("HydroScan AI - File Scanner & Storage Intelligence")
        self.geometry("1180x780")
        self.minsize(980, 680)
        self.configure(fg_color=COLOR_BG_DARK)
        
        # State variables
        self.msg_queue = queue.Queue()
        self.engine = ScannerEngine(self.msg_queue)
        self.is_scanning = False
        self.scan_thread = None
        self.last_results = None
        self.duplicate_checkbox_vars = {} # (hash, path) -> BooleanVar
        
        # Set App Icon
        self._setup_icon()
        
        # Build UI Components
        self._create_header()
        self._create_controls_bar()
        self._create_progress_bar()
        self._create_tabs()
        
        # Start queue listener loop
        self.after(100, self._process_queue)

    def _setup_icon(self):
        """Generates and sets window icon."""
        try:
            self.icon_image = generate_water_drop_icon(256)
            self.ctk_icon = ctk.CTkImage(light_image=self.icon_image, dark_image=self.icon_image, size=(38, 38))
            
            # Save temporary icon file for window titlebar
            icon_path = os.path.join(os.path.expanduser("~"), ".hydroscan_icon.png")
            self.icon_image.save(icon_path)
            
            # Set window icon photo
            photo = tk.PhotoImage(file=icon_path)
            self.wm_iconphoto(True, photo)
        except Exception:
            self.ctk_icon = None

    def _create_header(self):
        """Creates header banner with water drop branding."""
        header_frame = ctk.CTkFrame(self, fg_color=COLOR_CARD_BG, corner_radius=12, border_width=1, border_color=COLOR_CARD_BORDER)
        header_frame.pack(fill="x", padx=16, pady=(14, 8))
        
        # Icon + Title Container
        title_box = ctk.CTkFrame(header_frame, fg_color="transparent")
        title_box.pack(side="left", padx=16, pady=12)
        
        if self.ctk_icon:
            icon_label = ctk.CTkLabel(title_box, image=self.ctk_icon, text="")
            icon_label.pack(side="left", padx=(0, 12))
            
        text_box = ctk.CTkFrame(title_box, fg_color="transparent")
        text_box.pack(side="left")
        
        app_title = ctk.CTkLabel(
            text_box,
            text="HYDROSCAN AI",
            font=ctk.CTkFont(family="Segoe UI", size=22, weight="bold"),
            text_color=COLOR_TEXT_PRIMARY
        )
        app_title.pack(anchor="w")
        
        app_sub = ctk.CTkLabel(
            text_box,
            text="Storage Intelligence & Hash-Based Duplicate Finder",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color=COLOR_TEXT_SECONDARY
        )
        app_sub.pack(anchor="w")

        # Right Status Badge
        self.status_badge = ctk.CTkLabel(
            header_frame,
            text="Ready to Scan",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            text_color=COLOR_EMERALD,
            fg_color="#0F291E",
            corner_radius=20,
            padx=14,
            pady=6
        )
        self.status_badge.pack(side="right", padx=16, pady=12)

    def _create_controls_bar(self):
        """Creates target directory selection and filter controls."""
        controls_frame = ctk.CTkFrame(self, fg_color=COLOR_CARD_BG, corner_radius=12, border_width=1, border_color=COLOR_CARD_BORDER)
        controls_frame.pack(fill="x", padx=16, pady=6)

        # Folder Path Entry Row
        row1 = ctk.CTkFrame(controls_frame, fg_color="transparent")
        row1.pack(fill="x", padx=14, pady=(10, 6))

        path_label = ctk.CTkLabel(row1, text="Target Folder:", font=ctk.CTkFont(weight="bold"), text_color=COLOR_TEXT_PRIMARY)
        path_label.pack(side="left", padx=(0, 8))

        default_dir = os.path.expanduser("~")
        self.path_entry = ctk.CTkEntry(
            row1,
            placeholder_text="Select a folder to analyze...",
            fg_color="#0B111E",
            border_color=COLOR_CARD_BORDER,
            text_color=COLOR_TEXT_PRIMARY,
            height=36
        )
        self.path_entry.insert(0, default_dir)
        self.path_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))

        browse_btn = ctk.CTkButton(
            row1,
            text="📁 Browse...",
            command=self._on_browse_folder,
            fg_color=COLOR_CARD_BORDER,
            hover_color="#314363",
            width=100,
            height=36
        )
        browse_btn.pack(side="left", padx=(0, 8))

        self.scan_btn = ctk.CTkButton(
            row1,
            text="⚡ START SCAN",
            command=self._toggle_scan,
            fg_color=COLOR_EMERALD,
            hover_color=COLOR_EMERALD_HOVER,
            text_color="#000000",
            font=ctk.CTkFont(weight="bold", size=13),
            width=130,
            height=36
        )
        self.scan_btn.pack(side="left")

        # Filters Row
        row2 = ctk.CTkFrame(controls_frame, fg_color="transparent")
        row2.pack(fill="x", padx=14, pady=(0, 10))

        filter_label = ctk.CTkLabel(row2, text="Options:", text_color=COLOR_TEXT_SECONDARY, font=ctk.CTkFont(size=12))
        filter_label.pack(side="left", padx=(0, 8))

        # Size Filter
        self.size_filter_var = ctk.StringVar(value="All Sizes")
        size_combo = ctk.CTkOptionMenu(
            row2,
            values=["All Sizes", "> 1 MB", "> 10 MB", "> 100 MB"],
            variable=self.size_filter_var,
            fg_color="#0B111E",
            button_color=COLOR_CARD_BORDER,
            button_hover_color="#314363",
            dropdown_fg_color=COLOR_CARD_BG,
            width=110,
            height=28
        )
        size_combo.pack(side="left", padx=(0, 16))

        # Skip Hidden Checkbox
        self.skip_hidden_var = ctk.BooleanVar(value=True)
        skip_chk = ctk.CTkCheckBox(
            row2,
            text="Skip Hidden Items",
            variable=self.skip_hidden_var,
            text_color=COLOR_TEXT_SECONDARY,
            fg_color=COLOR_EMERALD,
            hover_color=COLOR_EMERALD_HOVER,
            font=ctk.CTkFont(size=12)
        )
        skip_chk.pack(side="left", padx=(0, 16))

        # Fast SHA-256 vs MD5
        self.hash_algo_var = ctk.StringVar(value="SHA-256 (Exact)")
        hash_combo = ctk.CTkOptionMenu(
            row2,
            values=["SHA-256 (Exact)", "MD5 (Fast)"],
            variable=self.hash_algo_var,
            fg_color="#0B111E",
            button_color=COLOR_CARD_BORDER,
            button_hover_color="#314363",
            dropdown_fg_color=COLOR_CARD_BG,
            width=135,
            height=28
        )
        hash_combo.pack(side="left")

    def _create_progress_bar(self):
        """Creates scanning progress bar and status indicator."""
        self.progress_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.progress_frame.pack(fill="x", padx=16, pady=4)

        self.progress_bar = ctk.CTkProgressBar(
            self.progress_frame,
            fg_color="#101929",
            progress_color=COLOR_EMERALD,
            height=8
        )
        self.progress_bar.pack(fill="x", pady=(0, 4))
        self.progress_bar.set(0)

        self.progress_label = ctk.CTkLabel(
            self.progress_frame,
            text="Select a folder above and click 'START SCAN' to begin analysis.",
            font=ctk.CTkFont(size=12),
            text_color=COLOR_TEXT_SECONDARY,
            anchor="w"
        )
        self.progress_label.pack(fill="x")

    def _create_tabs(self):
        """Creates the tabbed view for Dashboard, Duplicates, Heavyweights, and Info."""
        self.tabview = ctk.CTkTabview(
            self,
            fg_color=COLOR_CARD_BG,
            segmented_button_fg_color="#0B111E",
            segmented_button_selected_color=COLOR_EMERALD,
            segmented_button_selected_hover_color=COLOR_EMERALD_HOVER,
            segmented_button_unselected_color="#131C2E",
            segmented_button_unselected_hover_color="#1D2A42",
            text_color=COLOR_TEXT_PRIMARY,
            corner_radius=12
        )
        self.tabview.pack(fill="both", expand=True, padx=16, pady=(4, 14))

        self.tab_dash = self.tabview.add("🤖 AI & Storage Dashboard")
        self.tab_dups = self.tabview.add("🔍 Duplicate Finder")
        self.tab_heavy = self.tabview.add("🐘 Top Heavyweights")
        self.tab_info = self.tabview.add("ℹ️ How It Works")

        self._build_dashboard_tab()
        self._build_duplicates_tab()
        self._build_heavyweights_tab()
        self._build_info_tab()

    def _build_dashboard_tab(self):
        """Tab 1: High-level metric summary grid and AI Storage Intelligence panel."""
        # Top 4 Metric Cards Grid
        grid_frame = ctk.CTkFrame(self.tab_dash, fg_color="transparent")
        grid_frame.pack(fill="x", pady=(8, 12))
        grid_frame.grid_columnconfigure((0, 1, 2, 3), weight=1, uniform="card")

        # Metric 1: Total Size
        self.card_size_val = self._create_metric_card(grid_frame, 0, "TOTAL STORAGE", "0.0 B", COLOR_CYAN, "💾")
        # Metric 2: Total Files
        self.card_files_val = self._create_metric_card(grid_frame, 1, "TOTAL FILES", "0", COLOR_TEXT_PRIMARY, "📄")
        # Metric 3: Duplicates Wasted
        self.card_dup_val = self._create_metric_card(grid_frame, 2, "DUPLICATE WASTE", "0.0 B", COLOR_RED, "⚠️")
        # Metric 4: Savings Potential
        self.card_savings_val = self._create_metric_card(grid_frame, 3, "RECOVERABLE %", "0%", COLOR_EMERALD, "✨")

        # Main Split Section: AI Box (Left) & Extension Breakdown (Right)
        split_frame = ctk.CTkFrame(self.tab_dash, fg_color="transparent")
        split_frame.pack(fill="both", expand=True)
        split_frame.grid_columnconfigure(0, weight=6)
        split_frame.grid_columnconfigure(1, weight=5)
        split_frame.grid_rowconfigure(0, weight=1)

        # AI Intelligence Box (Left)
        ai_card = ctk.CTkFrame(
            split_frame,
            fg_color=COLOR_YELLOW_CARD,
            border_width=2,
            border_color=COLOR_YELLOW,
            corner_radius=12
        )
        ai_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8), pady=4)

        ai_header = ctk.CTkFrame(ai_card, fg_color="transparent")
        ai_header.pack(fill="x", padx=14, pady=(12, 6))

        ai_title = ctk.CTkLabel(
            ai_header,
            text="🤖 AI Storage Intelligence Report",
            font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold"),
            text_color=COLOR_YELLOW
        )
        ai_title.pack(side="left")

        self.ai_textbox = ctk.CTkTextbox(
            ai_card,
            fg_color="#0D130B",
            text_color=COLOR_TEXT_PRIMARY,
            font=ctk.CTkFont(family="Consolas", size=12),
            border_color="#2A381E",
            border_width=1,
            wrap="word",
            corner_radius=8
        )
        self.ai_textbox.pack(fill="both", expand=True, padx=14, pady=(0, 12))
        self.ai_textbox.insert("1.0", "Ready to analyze directory.\n\nClick 'START SCAN' to generate an intelligent AI breakdown of folder distribution, space savings, and file risks.")
        self.ai_textbox.configure(state="disabled")

        # Storage Category Breakdown (Right)
        cat_card = ctk.CTkFrame(split_frame, fg_color="#0B111E", border_width=1, border_color=COLOR_CARD_BORDER, corner_radius=12)
        cat_card.grid(row=0, column=1, sticky="nsew", padx=(8, 0), pady=4)

        cat_title = ctk.CTkLabel(
            cat_card,
            text="📊 Storage Composition by Type",
            font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"),
            text_color=COLOR_TEXT_PRIMARY
        )
        cat_title.pack(anchor="w", padx=14, pady=(12, 8))

        self.cat_scroll = ctk.CTkScrollableFrame(cat_card, fg_color="transparent")
        self.cat_scroll.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        # Initial Empty Bars for Categories
        self.cat_bars = {}
        self.cat_labels = {}
        categories = ["Images", "Videos", "Documents", "Audio", "Archives", "Code", "Executables", "Others"]
        cat_colors = {
            "Images": "#38BDF8", "Videos": "#A855F7", "Documents": "#F59E0B",
            "Audio": "#EC4899", "Archives": "#10B981", "Code": "#6366F1",
            "Executables": "#EF4444", "Others": "#64748B"
        }

        for cat in categories:
            row = ctk.CTkFrame(self.cat_scroll, fg_color="transparent")
            row.pack(fill="x", pady=4)

            lbl_frame = ctk.CTkFrame(row, fg_color="transparent")
            lbl_frame.pack(fill="x")

            c_lbl = ctk.CTkLabel(lbl_frame, text=cat, font=ctk.CTkFont(size=12, weight="bold"), text_color=COLOR_TEXT_PRIMARY)
            c_lbl.pack(side="left")

            val_lbl = ctk.CTkLabel(lbl_frame, text="0 B (0%)", font=ctk.CTkFont(size=11), text_color=COLOR_TEXT_SECONDARY)
            val_lbl.pack(side="right")
            self.cat_labels[cat] = val_lbl

            pbar = ctk.CTkProgressBar(row, fg_color="#1E293B", progress_color=cat_colors[cat], height=7)
            pbar.pack(fill="x", pady=(2, 0))
            pbar.set(0)
            self.cat_bars[cat] = pbar

    def _create_metric_card(self, parent, col, title, initial_val, color, icon_str):
        """Helper to construct top metric cards."""
        card = ctk.CTkFrame(parent, fg_color="#0B111E", border_width=1, border_color=COLOR_CARD_BORDER, corner_radius=10)
        card.grid(row=0, column=col, sticky="nsew", padx=4)

        top_row = ctk.CTkFrame(card, fg_color="transparent")
        top_row.pack(fill="x", padx=10, pady=(8, 2))

        lbl = ctk.CTkLabel(top_row, text=f"{icon_str} {title}", font=ctk.CTkFont(size=11, weight="bold"), text_color=COLOR_TEXT_SECONDARY)
        lbl.pack(side="left")

        val_lbl = ctk.CTkLabel(card, text=initial_val, font=ctk.CTkFont(size=18, weight="bold"), text_color=color)
        val_lbl.pack(anchor="w", padx=10, pady=(0, 8))
        return val_lbl

    def _build_duplicates_tab(self):
        """Tab 2: Interactive exact duplicate finder table and batch action buttons."""
        # Top Action Bar
        action_bar = ctk.CTkFrame(self.tab_dups, fg_color="transparent")
        action_bar.pack(fill="x", pady=(6, 8))

        select_oldest_btn = ctk.CTkButton(
            action_bar,
            text="Select Duplicates (Keep Oldest)",
            command=lambda: self._auto_select_duplicates(keep="oldest"),
            fg_color=COLOR_CARD_BORDER,
            hover_color="#314363",
            width=190,
            height=32
        )
        select_oldest_btn.pack(side="left", padx=(0, 8))

        select_newest_btn = ctk.CTkButton(
            action_bar,
            text="Select Duplicates (Keep Newest)",
            command=lambda: self._auto_select_duplicates(keep="newest"),
            fg_color=COLOR_CARD_BORDER,
            hover_color="#314363",
            width=190,
            height=32
        )
        select_newest_btn.pack(side="left", padx=(0, 8))

        deselect_btn = ctk.CTkButton(
            action_bar,
            text="Deselect All",
            command=self._deselect_all_duplicates,
            fg_color=COLOR_CARD_BORDER,
            hover_color="#314363",
            width=100,
            height=32
        )
        deselect_btn.pack(side="left", padx=(0, 8))

        self.delete_dups_btn = ctk.CTkButton(
            action_bar,
            text="🗑️ Delete Selected Duplicates",
            command=self._delete_selected_duplicates,
            fg_color=COLOR_RED,
            hover_color=COLOR_RED_HOVER,
            text_color="#FFFFFF",
            font=ctk.CTkFont(weight="bold"),
            height=32
        )
        self.delete_dups_btn.pack(side="right", padx=(8, 0))

        export_btn = ctk.CTkButton(
            action_bar,
            text="📥 Export CSV",
            command=self._export_duplicates_csv,
            fg_color=COLOR_CARD_BORDER,
            hover_color="#314363",
            width=110,
            height=32
        )
        export_btn.pack(side="right")

        # Scrollable Duplicate Groups Container
        self.dup_scroll = ctk.CTkScrollableFrame(self.tab_dups, fg_color="#0B111E", border_width=1, border_color=COLOR_CARD_BORDER, corner_radius=10)
        self.dup_scroll.pack(fill="both", expand=True, pady=4)

        self.dup_empty_label = ctk.CTkLabel(
            self.dup_scroll,
            text="No duplicates scanned yet. Run a directory scan to view exact duplicates.",
            font=ctk.CTkFont(size=13),
            text_color=COLOR_TEXT_SECONDARY
        )
        self.dup_empty_label.pack(pady=40)

    def _build_heavyweights_tab(self):
        """Tab 3: Lists top largest files for storage optimization."""
        heavy_header = ctk.CTkFrame(self.tab_heavy, fg_color="transparent")
        heavy_header.pack(fill="x", pady=(6, 8))

        lbl = ctk.CTkLabel(
            heavy_header,
            text="🐘 Top 50 Largest Files in Scanned Directory",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=COLOR_TEXT_PRIMARY
        )
        lbl.pack(side="left")

        self.heavy_scroll = ctk.CTkScrollableFrame(self.tab_heavy, fg_color="#0B111E", border_width=1, border_color=COLOR_CARD_BORDER, corner_radius=10)
        self.heavy_scroll.pack(fill="both", expand=True, pady=4)

        self.heavy_empty_lbl = ctk.CTkLabel(
            self.heavy_scroll,
            text="Run a scan to view largest file heavyweights.",
            font=ctk.CTkFont(size=13),
            text_color=COLOR_TEXT_SECONDARY
        )
        self.heavy_empty_lbl.pack(pady=40)

    def _build_info_tab(self):
        """Tab 4: Explaining features, themes, and hash security."""
        info_scroll = ctk.CTkScrollableFrame(self.tab_info, fg_color="transparent")
        info_scroll.pack(fill="both", expand=True, padx=10, pady=10)

        info_text = (
            "🌊 HYDROSCAN AI - Technical Overview & Instructions\n\n"
            "1. Exact Hash Matching:\n"
            "   - Duplicate detection uses SHA-256 or MD5 cryptographic hashing.\n"
            "   - Files are first grouped by exact byte size to eliminate unique files instantly.\n"
            "   - Only size-colliding files are hashed in chunks, ensuring maximum speed with zero false positives.\n\n"
            "2. AI Storage Intelligence:\n"
            "   - The AI Summary automatically analyzes file distribution, duplicate redundancy ratio, and heavy space consumers.\n"
            "   - Gives natural recommendations to help optimize drive health.\n\n"
            "3. Theme & Aesthetics:\n"
            "   - Deep Black Background (#0B0F19)\n"
            "   - Emerald Green (#10B981) - Action & Success Indicator\n"
            "   - Vibrant Red (#EF4444) - Duplicate Warnings & Deletion Controls\n"
            "   - Electric Yellow (#FACC15) - AI Insights & Highlights\n"
            "   - Neon Water Drop Icon - Water-inspired glowing brand aesthetics\n\n"
            "4. Safe Operations:\n"
            "   - Auto-Select options allow keeping either the oldest or newest duplicate version.\n"
            "   - Always verify selected files before performing mass deletion."
        )
        lbl = ctk.CTkLabel(
            info_scroll,
            text=info_text,
            justify="left",
            font=ctk.CTkFont(family="Consolas", size=13),
            text_color=COLOR_TEXT_PRIMARY
        )
        lbl.pack(anchor="w", padx=10, pady=10)

    def _on_browse_folder(self):
        """Opens folder dialog to pick target scanning directory."""
        selected = filedialog.askdirectory(initialdir=self.path_entry.get())
        if selected:
            self.path_entry.delete(0, "end")
            self.path_entry.insert(0, selected)

    def _toggle_scan(self):
        """Starts or stops the directory scanning background thread."""
        if self.is_scanning:
            # Request scan stop
            self.engine.stop_requested = True
            self.progress_label.configure(text="Cancelling scan... Please wait.")
            self.scan_btn.configure(state="disabled")
            return

        target_dir = self.path_entry.get().strip()
        if not target_dir or not os.path.exists(target_dir):
            messagebox.showerror("Invalid Directory", "Please select a valid existing directory to scan.")
            return

        # Parse size filter option
        size_opt = self.size_filter_var.get()
        min_bytes = 0
        if "> 1 MB" in size_opt:
            min_bytes = 1024 * 1024
        elif "> 10 MB" in size_opt:
            min_bytes = 10 * 1024 * 1024
        elif "> 100 MB" in size_opt:
            min_bytes = 100 * 1024 * 1024

        use_sha = "SHA-256" in self.hash_algo_var.get()
        skip_hidden = self.skip_hidden_var.get()

        # Update UI State to Scanning
        self.is_scanning = True
        self.scan_btn.configure(text="🛑 STOP SCAN", fg_color=COLOR_RED, hover_color=COLOR_RED_HOVER, state="normal")
        self.status_badge.configure(text="Scanning...", text_color=COLOR_YELLOW, fg_color="#2A240A")
        self.progress_bar.set(0)
        self.progress_label.configure(text="Initializing directory scanner...")

        # Start Background Thread
        self.scan_thread = threading.Thread(
            target=self.engine.scan_directory,
            args=(target_dir, min_bytes, skip_hidden, use_sha),
            daemon=True
        )
        self.scan_thread.start()

    def _process_queue(self):
        """Listens for background scanner thread messages via thread-safe queue."""
        try:
            while True:
                msg = self.msg_queue.get_nowait()
                msg_type = msg.get("type")

                if msg_type == "status":
                    self.progress_label.configure(text=msg.get("text"))

                elif msg_type == "progress_scan":
                    cnt = msg.get("files")
                    sz = msg.get("size")
                    p = msg.get("current_path")
                    self.progress_label.configure(text=f"Scanned {cnt:,} files ({format_bytes(sz)}) | ...{p[-45:]}")
                    self.progress_bar.step()

                elif msg_type == "progress_hash":
                    curr = msg.get("current")
                    tot = msg.get("total")
                    pct = curr / max(tot, 1)
                    self.progress_bar.set(pct)
                    self.progress_label.configure(text=f"Hashing candidate duplicate files: {curr} / {tot} ({int(pct*100)}%)")

                elif msg_type == "cancelled":
                    self._reset_scan_ui("Scan Cancelled", is_error=True)
                    self.progress_label.configure(text="Scan was cancelled by user.")

                elif msg_type == "error":
                    self._reset_scan_ui("Scan Error", is_error=True)
                    messagebox.showerror("Scan Error", f"An error occurred during scan:\n{msg.get('error')}")

                elif msg_type == "complete":
                    self.last_results = msg.get("results")
                    self._reset_scan_ui("Completed", is_error=False)
                    self._populate_results(self.last_results)

        except queue.Empty:
            pass
        finally:
            self.after(100, self._process_queue)

    def _reset_scan_ui(self, status_text, is_error=False):
        """Resets buttons and status badge after scan completes or fails."""
        self.is_scanning = False
        self.scan_btn.configure(text="⚡ START SCAN", fg_color=COLOR_EMERALD, hover_color=COLOR_EMERALD_HOVER, state="normal")
        if is_error:
            self.status_badge.configure(text=status_text, text_color=COLOR_RED, fg_color="#2A0F0F")
        else:
            self.status_badge.configure(text=f"Scan {status_text}", text_color=COLOR_EMERALD, fg_color="#0F291E")
        self.progress_bar.set(1.0 if not is_error else 0)

    def _populate_results(self, res):
        """Populates metrics, AI insights, category bars, duplicate tables, and heavyweight lists."""
        total_files = res["total_files"]
        total_size = res["total_size"]
        dup_count = res["dup_files_count"]
        dup_bytes = res["dup_wasted_bytes"]
        elapsed = res["elapsed"]
        cat_stats = res["category_stats"]
        dup_groups = res["duplicate_groups"]
        file_entries = res["file_entries"]

        # 1. Update Metric Cards
        self.card_size_val.configure(text=format_bytes(total_size))
        self.card_files_val.configure(text=f"{total_files:,}")
        self.card_dup_val.configure(text=format_bytes(dup_bytes))
        
        savings_pct = (dup_bytes / total_size * 100) if total_size > 0 else 0
        self.card_savings_val.configure(text=f"{savings_pct:.1f}%")

        self.progress_label.configure(
            text=f"✓ Scan completed in {elapsed:.2f}s! Scanned {total_files:,} files ({format_bytes(total_size)}). Found {dup_count} duplicates ({format_bytes(dup_bytes)})."
        )

        # 2. Update Category Bars
        for cat, stats in cat_stats.items():
            c_size = stats["size"]
            c_pct = (c_size / total_size * 100) if total_size > 0 else 0
            if cat in self.cat_labels:
                self.cat_labels[cat].configure(text=f"{format_bytes(c_size)} ({c_pct:.1f}%)")
                self.cat_bars[cat].set(c_pct / 100.0)

        # 3. Generate AI Storage Intelligence Report
        self._generate_ai_summary(res)

        # 4. Populate Duplicate Finder Tab
        self._render_duplicates_list(dup_groups)

        # 5. Populate Top Heavyweights Tab
        self._render_heavyweights_list(file_entries)

    def _generate_ai_summary(self, res):
        """Generates a human-readable AI storage recommendation breakdown."""
        target_dir = res["target_dir"]
        total_size = res["total_size"]
        total_files = res["total_files"]
        dup_count = res["dup_files_count"]
        dup_bytes = res["dup_wasted_bytes"]
        cat_stats = res["category_stats"]
        file_entries = res["file_entries"]

        # Determine dominant category
        dominant_cat = max(cat_stats.items(), key=lambda x: x[1]["size"])[0] if cat_stats else "None"
        dom_size = cat_stats[dominant_cat]["size"] if dominant_cat in cat_stats else 0
        dom_pct = (dom_size / total_size * 100) if total_size > 0 else 0

        # Count large files (> 100MB)
        large_files = [f for f in file_entries if f[1] > 100 * 1024 * 1024]
        large_count = len(large_files)
        large_bytes = sum(f[1] for f in large_files)

        ai_report = []
        ai_report.append(f"🤖 AI STORAGE SUMMARY FOR:\n'{target_dir}'\n")
        ai_report.append(f"• Total Analyzed: {total_files:,} files occupying {format_bytes(total_size)}.")
        
        if dup_count > 0:
            savings_pct = (dup_bytes / total_size * 100) if total_size > 0 else 0
            ai_report.append(f"\n⚠️ DUPLICATE REDUNDANCY DETECTED:")
            ai_report.append(f"  - Found {dup_count} exact duplicate files consuming {format_bytes(dup_bytes)} of wasted storage.")
            ai_report.append(f"  - Clean Opportunity: You can instantly recover {savings_pct:.1f}% of your disk space by removing duplicates!")
        else:
            ai_report.append("\n✅ CLEAN DRIVE NOTICE: Zero duplicate files were found in this directory.")

        ai_report.append(f"\n📊 STORAGE COMPOSITION INSIGHT:")
        ai_report.append(f"  - Dominant Category: '{dominant_cat}' files make up {dom_pct:.1f}% ({format_bytes(dom_size)}) of total space.")
        
        if large_count > 0:
            ai_report.append(f"\n🐘 HEAVYWEIGHT FILE ALERT:")
            ai_report.append(f"  - Found {large_count} files larger than 100 MB, consuming a combined {format_bytes(large_bytes)}.")
            ai_report.append("  - Recommendation: Review the 'Top Heavyweights' tab to archive unneeded large video or backup files.")

        ai_report.append("\n💡 RECOMMENDATION ACTION PLAN:")
        if dup_count > 0:
            ai_report.append("  1. Navigate to the '🔍 Duplicate Finder' tab.")
            ai_report.append("  2. Click 'Select Duplicates (Keep Oldest)' to select redudant copies safely.")
            ai_report.append("  3. Click 'Delete Selected Duplicates' to free up disk space.")
        else:
            ai_report.append("  1. Your directory is well optimized for duplicates!")
            ai_report.append("  2. Check 'Top Heavyweights' to prune extra large single files.")

        self.ai_textbox.configure(state="normal")
        self.ai_textbox.delete("1.0", "end")
        self.ai_textbox.insert("1.0", "\n".join(ai_report))
        self.ai_textbox.configure(state="disabled")

    def _render_duplicates_list(self, dup_groups):
        """Renders duplicate groups with checkboxes in the Duplicate Finder tab."""
        # Clear existing widgets
        for widget in self.dup_scroll.winfo_children():
            widget.destroy()

        self.duplicate_checkbox_vars.clear()

        if not dup_groups:
            self.dup_empty_label = ctk.CTkLabel(
                self.dup_scroll,
                text="🎉 Great news! No duplicate files found in the scanned folder.",
                font=ctk.CTkFont(size=14, weight="bold"),
                text_color=COLOR_EMERALD
            )
            self.dup_empty_label.pack(pady=40)
            return

        group_idx = 1
        for f_hash, files in dup_groups.items():
            # Group Box
            group_card = ctk.CTkFrame(
                self.dup_scroll,
                fg_color="#0D1524",
                border_width=1,
                border_color="#1E2B42",
                corner_radius=8
            )
            group_card.pack(fill="x", pady=6, padx=4)

            # Group Header
            g_header = ctk.CTkFrame(group_card, fg_color="#142036", corner_radius=6)
            g_header.pack(fill="x", padx=6, pady=6)

            g_title = ctk.CTkLabel(
                g_header,
                text=f"Group #{group_idx} | Hash: {f_hash[:16]}... | Size per file: {format_bytes(files[0]['size'])}",
                font=ctk.CTkFont(size=12, weight="bold"),
                text_color=COLOR_YELLOW
            )
            g_title.pack(side="left", padx=10, pady=4)

            # Render individual duplicate files in group
            for f_info in files:
                f_path = f_info["path"]
                f_mtime = f_info["mtime"]
                mtime_str = datetime.fromtimestamp(f_mtime).strftime("%Y-%m-%d %H:%M:%S") if f_mtime > 0 else "Unknown"

                f_row = ctk.CTkFrame(group_card, fg_color="transparent")
                f_row.pack(fill="x", padx=10, pady=3)

                var = ctk.BooleanVar(value=False)
                self.duplicate_checkbox_vars[(f_hash, f_path)] = (var, f_info)

                chk = ctk.CTkCheckBox(
                    f_row,
                    text="",
                    variable=var,
                    width=24,
                    fg_color=COLOR_RED,
                    hover_color=COLOR_RED_HOVER
                )
                chk.pack(side="left")

                fname_lbl = ctk.CTkLabel(
                    f_row,
                    text=os.path.basename(f_path),
                    font=ctk.CTkFont(size=12, weight="bold"),
                    text_color=COLOR_TEXT_PRIMARY,
                    width=220,
                    anchor="w"
                )
                fname_lbl.pack(side="left", padx=(4, 8))

                path_lbl = ctk.CTkLabel(
                    f_row,
                    text=f_path,
                    font=ctk.CTkFont(size=11),
                    text_color=COLOR_TEXT_SECONDARY,
                    anchor="w"
                )
                path_lbl.pack(side="left", fill="x", expand=True, padx=8)

                mtime_lbl = ctk.CTkLabel(
                    f_row,
                    text=f"Modified: {mtime_str}",
                    font=ctk.CTkFont(size=11),
                    text_color=COLOR_TEXT_SECONDARY
                )
                mtime_lbl.pack(side="right", padx=8)

            group_idx += 1

    def _render_heavyweights_list(self, file_entries):
        """Renders top 50 largest files in Heavyweights tab."""
        for widget in self.heavy_scroll.winfo_children():
            widget.destroy()

        if not file_entries:
            return

        sorted_files = sorted(file_entries, key=lambda x: x[1], reverse=True)[:50]

        for rank, (f_path, f_size, mtime) in enumerate(sorted_files, start=1):
            row = ctk.CTkFrame(self.heavy_scroll, fg_color="#0D1524", corner_radius=6, border_width=1, border_color="#1B263B")
            row.pack(fill="x", pady=3, padx=4)

            rank_lbl = ctk.CTkLabel(
                row,
                text=f"#{rank}",
                font=ctk.CTkFont(size=12, weight="bold"),
                text_color=COLOR_YELLOW,
                width=35
            )
            rank_lbl.pack(side="left", padx=8)

            size_lbl = ctk.CTkLabel(
                row,
                text=format_bytes(f_size),
                font=ctk.CTkFont(size=12, weight="bold"),
                text_color=COLOR_EMERALD,
                width=90,
                anchor="w"
            )
            size_lbl.pack(side="left", padx=8)

            path_lbl = ctk.CTkLabel(
                row,
                text=f_path,
                font=ctk.CTkFont(size=11),
                text_color=COLOR_TEXT_PRIMARY,
                anchor="w"
            )
            path_lbl.pack(side="left", fill="x", expand=True, padx=8)

            open_btn = ctk.CTkButton(
                row,
                text="📂 Open Folder",
                command=lambda p=f_path: self._open_file_folder(p),
                fg_color=COLOR_CARD_BORDER,
                hover_color="#314363",
                width=90,
                height=26
            )
            open_btn.pack(side="right", padx=8, pady=4)

    def _open_file_folder(self, filepath):
        """Opens parent folder of file in file explorer."""
        folder = os.path.dirname(filepath)
        if os.path.exists(folder):
            if sys.platform == "win32":
                os.startfile(folder)
            elif sys.platform == "darwin":
                import subprocess
                subprocess.Popen(["open", folder])
            else:
                import subprocess
                subprocess.Popen(["xdg-open", folder])

    def _auto_select_duplicates(self, keep="oldest"):
        """Auto-selects duplicates while keeping either the oldest or newest file unchecked."""
        if not self.last_results or not self.last_results["duplicate_groups"]:
            return

        dup_groups = self.last_results["duplicate_groups"]

        for f_hash, files in dup_groups.items():
            if keep == "oldest":
                sorted_files = sorted(files, key=lambda x: x["mtime"])
            else:
                sorted_files = sorted(files, key=lambda x: x["mtime"], reverse=True)

            # Uncheck kept file
            kept_path = sorted_files[0]["path"]
            if (f_hash, kept_path) in self.duplicate_checkbox_vars:
                self.duplicate_checkbox_vars[(f_hash, kept_path)][0].set(False)

            # Check redundant files for deletion
            for f_info in sorted_files[1:]:
                p = f_info["path"]
                if (f_hash, p) in self.duplicate_checkbox_vars:
                    self.duplicate_checkbox_vars[(f_hash, p)][0].set(True)

    def _deselect_all_duplicates(self):
        """Deselects all duplicate checkboxes."""
        for var, _ in self.duplicate_checkbox_vars.values():
            var.set(False)

    def _delete_selected_duplicates(self):
        """Deletes selected duplicate files after explicit user confirmation."""
        selected_to_delete = []
        total_freed_bytes = 0

        for (f_hash, f_path), (var, f_info) in self.duplicate_checkbox_vars.items():
            if var.get():
                selected_to_delete.append(f_path)
                total_freed_bytes += f_info["size"]

        if not selected_to_delete:
            messagebox.showinfo("No Files Selected", "Please select at least one duplicate file to delete.")
            return

        confirm = messagebox.askyesno(
            "Confirm Deletion",
            f"Are you sure you want to PERMANENTLY delete {len(selected_to_delete)} duplicate files?\n\n"
            f"Space to be freed: {format_bytes(total_freed_bytes)}\n"
            "This action cannot be undone!",
            icon="warning"
        )

        if not confirm:
            return

        deleted_count = 0
        error_count = 0

        for path in selected_to_delete:
            try:
                os.remove(path)
                deleted_count += 1
            except Exception as e:
                error_count += 1

        messagebox.showinfo(
            "Deletion Complete",
            f"Successfully deleted {deleted_count} files ({format_bytes(total_freed_bytes)} freed).\n"
            + (f"Failed to delete {error_count} files due to permission locks." if error_count > 0 else "")
        )

        # Refresh scan if results active
        if self.path_entry.get():
            self._toggle_scan()

    def _export_duplicates_csv(self):
        """Exports scanned duplicate list to a CSV audit file."""
        if not self.last_results or not self.last_results["duplicate_groups"]:
            messagebox.showinfo("No Data", "No scanned duplicates available to export.")
            return

        save_path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV File", "*.csv")],
            initialfile="HydroScan_Duplicates_Report.csv"
        )

        if not save_path:
            return

        try:
            with open(save_path, "w", newline="", encoding="utf-8") as csvfile:
                writer = csv.writer(csvfile)
                writer.writerow(["Group Hash", "File Name", "File Path", "Size Bytes", "Size Formatted", "Last Modified"])
                
                for f_hash, files in self.last_results["duplicate_groups"].items():
                    for f_info in files:
                        p = f_info["path"]
                        mtime_str = datetime.fromtimestamp(f_info["mtime"]).strftime("%Y-%m-%d %H:%M:%S")
                        writer.writerow([f_hash, os.path.basename(p), p, f_info["size"], format_bytes(f_info["size"]), mtime_str])

            messagebox.showinfo("Export Successful", f"Duplicate audit report saved to:\n{save_path}")
        except Exception as e:
            messagebox.showerror("Export Failed", f"Could not save CSV file:\n{str(e)}")


if __name__ == "__main__":
    app = HydroScanApp()
    app.mainloop()
