import sys
import os
import vlc
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QHBoxLayout, 
                             QVBoxLayout, QPushButton, QScrollArea, QLabel, 
                             QFrame, QLineEdit, QFileDialog)
from PyQt6.QtCore import Qt
from dotenv import load_dotenv

from utils.audio import extract_audio
from services.azure_srt import get_word_level_data
from services.otter_parser import parse_otter_srt
from utils.alignment import align_to_otter_blocks

# Mac VLC Path Fix
if sys.platform == 'darwin':
    vlc_path = '/Applications/VLC.app/Contents/MacOS/lib/libvlc.dylib'
    if os.path.exists(vlc_path):
        os.environ['PYTHON_VLC_LIB_PATH'] = vlc_path

load_dotenv()

def ms_to_srt_time(ms):
    seconds, milliseconds = divmod(int(ms), 1000)
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:02}:{minutes:02}:{seconds:02},{milliseconds:03}"

class TranscriptBlock(QFrame):
    def __init__(self, data, main_window):
        super().__init__()
        self.data = data
        self.main_window = main_window
        self.is_resolved = False
        
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.layout = QVBoxLayout(self)
        
        # Header Row
        header = QHBoxLayout()
        time_str = f"{ms_to_srt_time(data['start_ms'])} --> {ms_to_srt_time(data['end_ms'])}"
        self.time_label = QLabel(f"<b>{time_str}</b>")
        self.time_label.setCursor(Qt.CursorShape.PointingHandCursor)
        self.time_label.mousePressEvent = lambda e: self.seek_here()
        
        self.btn_resolve = QPushButton("Resolve")
        self.btn_resolve.setFixedWidth(100)
        self.btn_resolve.clicked.connect(self.toggle_resolve)
        
        header.addWidget(self.time_label)
        header.addStretch()
        header.addWidget(self.btn_resolve)
        self.layout.addLayout(header)
        
        # Text Editor
        self.editor = QLineEdit(data['text'])
        self.editor.setStyleSheet("padding: 8px; font-size: 15px;")
        self.layout.addWidget(self.editor)

        if not data['has_issue']:
            self.btn_resolve.hide()
            
        self.refresh_style()

    def refresh_style(self):
        if self.is_resolved:
            self.setStyleSheet("background-color: #e8f5e9; border-left: 8px solid #4caf50; margin-bottom: 5px;")
            self.btn_resolve.setText("Resolved ✓")
        elif self.data['has_issue']:
            self.setStyleSheet("background-color: #fff5f5; border-left: 8px solid #ff4d4d; margin-bottom: 5px;")
            self.btn_resolve.setText("Resolve")
        else:
            self.setStyleSheet("background-color: #ffffff; border-left: 8px solid #ddd; margin-bottom: 5px;")

    def toggle_resolve(self):
        self.is_resolved = not self.is_resolved
        self.refresh_style()
        self.main_window.update_status()

    def seek_here(self):
        if self.main_window.vlc_player:
            self.main_window.vlc_player.set_time(int(self.data['start_ms']))
            self.main_window.vlc_player.play()

class MainWindow(QMainWindow):
    def __init__(self, video_path, srt_path):
        super().__init__()
        self.setWindowTitle("SRTimeSaver Editor")
        self.resize(1400, 900)
        
        # Init VLC
        self.vlc_instance = vlc.Instance()
        self.vlc_player = self.vlc_instance.media_player_new()

        # Run Pipeline
        audio_path = extract_audio(video_path)
        azure_data = get_word_level_data(audio_path, os.getenv("AZURE_SPEECH_KEY"), os.getenv("AZURE_SPEECH_REGION"))
        otter_raw = parse_otter_srt(srt_path)
        self.aligned_blocks = align_to_otter_blocks(otter_raw, azure_data)

        self.init_ui()
        
        # Load Video
        self.vlc_player.set_nsobject(int(self.video_frame.winId()))
        self.vlc_player.set_media(self.vlc_instance.media_new(video_path))
        self.update_status()

    def init_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        # Header Toolbar
        toolbar = QHBoxLayout()
        self.status_label = QLabel("Unresolved: 0")
        self.status_label.setStyleSheet("font-weight: bold; font-size: 16px;")
        self.btn_next = QPushButton("Next Issue →")
        self.btn_save = QPushButton("💾 Export Final SRT")
        self.btn_save.setStyleSheet("background-color: #28a745; color: white; font-weight: bold; padding: 10px;")
        
        toolbar.addWidget(self.status_label)
        toolbar.addWidget(self.btn_next)
        toolbar.addStretch()
        toolbar.addWidget(self.btn_save)
        layout.addLayout(toolbar)

        # Content Area
        content = QHBoxLayout()
        self.video_frame = QFrame()
        self.video_frame.setStyleSheet("background-color: black;")
        content.addWidget(self.video_frame, stretch=2)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        container = QWidget()
        self.transcript_layout = QVBoxLayout(container)
        
        self.blocks = []
        for d in self.aligned_blocks:
            block = TranscriptBlock(d, self)
            self.transcript_layout.addWidget(block)
            self.blocks.append(block)

        scroll.setWidget(container)
        content.addWidget(scroll, stretch=1)
        layout.addLayout(content)

        # Signal Connections
        self.btn_next.clicked.connect(self.go_to_next_unresolved)
        self.btn_save.clicked.connect(self.export_srt)

    def update_status(self):
        count = len([b for b in self.blocks if b.data['has_issue'] and not b.is_resolved])
        self.status_label.setText(f"Unresolved Issues: {count}")

    def go_to_next_unresolved(self):
        for block in self.blocks:
            if block.data['has_issue'] and not block.is_resolved:
                block.seek_here()
                block.editor.setFocus()
                block.editor.selectAll()
                # Scroll the area to the block
                # (Simple focus usually handles this, but you can add explicit scrolling here)
                break

    def export_srt(self):
        path, _ = QFileDialog.getSaveFileName(self, "Save SRT", "", "SRT Files (*.srt)")
        if path:
            with open(path, "w", encoding="utf-8") as f:
                for i, b in enumerate(self.blocks):
                    f.write(f"{i+1}\n")
                    f.write(f"{ms_to_srt_time(b.data['start_ms'])} --> {ms_to_srt_time(b.data['end_ms'])}\n")
                    f.write(f"{b.editor.text()}\n\n")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    # Ensure sample.srt matches your file name in data/input/
    window = MainWindow("data/input/sample.mp4", "data/input/sample.srt")
    window.show()
    sys.exit(app.exec())