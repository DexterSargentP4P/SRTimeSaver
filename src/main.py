import sys
import os
import vlc
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QHBoxLayout, 
                             QVBoxLayout, QPushButton, QScrollArea, QLabel, 
                             QFrame, QLineEdit, QFileDialog)
from PyQt6.QtCore import Qt
from dotenv import load_dotenv

# Import the services we built earlier
from utils.audio import extract_audio
from services.azure_srt import get_word_level_data
from services.otter_srt import parse_otter_srt
from utils.alignment import align_transcripts

# --- 1. MAC VLC COMPATIBILITY FIX ---
if sys.platform == 'darwin':
    vlc_path = '/Applications/VLC.app/Contents/MacOS/lib/libvlc.dylib'
    if os.path.exists(vlc_path):
        os.environ['PYTHON_VLC_LIB_PATH'] = vlc_path

load_dotenv()

# --- 2. HELPERS ---
def ms_to_srt_time(ms):
    seconds, milliseconds = divmod(int(ms), 1000)
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:02}:{minutes:02}:{seconds:02},{milliseconds:03}"

# --- 3. UI COMPONENTS ---

class TranscriptBlock(QFrame):
    def __init__(self, start_ms, end_ms, text, has_issue, main_window):
        super().__init__()
        self.start_ms = start_ms
        self.end_ms = end_ms
        self.main_window = main_window # Reference to the whole window
        self.has_issue = has_issue
        
        self.setFrameShape(QFrame.Shape.StyledPanel)
        layout = QVBoxLayout(self)
        
        time_str = f"{ms_to_srt_time(start_ms)} --> {ms_to_srt_time(end_ms)}"
        self.time_label = QLabel(f"<b>{time_str}</b>")
        self.time_label.setCursor(Qt.CursorShape.PointingHandCursor)
        self.time_label.mousePressEvent = lambda e: self.seek_here()
        layout.addWidget(self.time_label)
        
        self.editor = QLineEdit(text)
        self.editor.setStyleSheet("padding: 8px; font-size: 15px;")
        
        if self.has_issue:
            self.setStyleSheet("background-color: #fff5f5; border-left: 5px solid #ff4d4d;")
            self.editor.setStyleSheet("background-color: #ffe6e6; font-weight: bold;")
        else:
            self.setStyleSheet("background-color: #ffffff; border-left: 5px solid #28a745;")

        layout.addWidget(self.editor)

    def seek_here(self):
        # Access the VLC player attribute from the MainWindow
        if self.main_window.vlc_player:
            self.main_window.vlc_player.set_time(int(self.start_ms))
            self.main_window.vlc_player.play()

class MainWindow(QMainWindow):
    def __init__(self, video_path, srt_path):
        super().__init__()
        self.setWindowTitle("SRTimeSaver - Human-in-the-Loop Editor")
        self.resize(1400, 900)
        
        self.video_path = video_path
        self.blocks = []
        self.issue_indices = []
        self.current_issue_pointer = -1
        
        # 1. Initialize VLC Engine First
        self.vlc_instance = vlc.Instance()
        self.vlc_player = self.vlc_instance.media_player_new()

        # 2. Run Backend Pipeline
        self.run_backend_pipeline(video_path, srt_path)

        # 3. Setup UI
        self.init_ui()
        
        # 4. Finalize Video Load
        self.load_video_into_frame(video_path)
        self.update_issue_status()

    def run_backend_pipeline(self, video_path, srt_path):
        print("Starting Backend Pipeline...")
        audio_path = extract_audio(video_path)
        azure_data = get_word_level_data(audio_path, os.getenv("AZURE_SPEECH_KEY"), os.getenv("AZURE_SPEECH_REGION"))
        otter_words = parse_otter_srt(srt_path)
        self.aligned_data = align_transcripts(otter_words, azure_data)

    def init_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)

        # Toolbar
        toolbar = QHBoxLayout()
        self.issue_label = QLabel("Issues Found: 0")
        self.btn_prev = QPushButton("← Previous")
        self.btn_next = QPushButton("Next →")
        self.btn_save = QPushButton("💾 Export SRT")
        toolbar.addWidget(self.issue_label)
        toolbar.addWidget(self.btn_prev)
        toolbar.addWidget(self.btn_next)
        toolbar.addStretch()
        toolbar.addWidget(self.btn_save)
        main_layout.addLayout(toolbar)

        # Content
        content = QHBoxLayout()
        self.video_frame = QFrame()
        self.video_frame.setStyleSheet("background-color: black;")
        self.video_frame.setMinimumWidth(800)
        content.addWidget(self.video_frame, stretch=2)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        transcript_container = QWidget()
        self.transcript_layout = QVBoxLayout(transcript_container)
        self.transcript_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        
        # Group data into rows
        for i in range(0, len(self.aligned_data), 6):
            chunk = self.aligned_data[i:i+6]
            text = " ".join([w['word'] for w in chunk])
            has_issue = any(w['confidence'] < 0.7 for w in chunk)
            
            # Pass 'self' (MainWindow) so the block can find self.vlc_player later
            block = TranscriptBlock(chunk[0]['start_ms'], chunk[-1]['start_ms'], text, has_issue, self)
            self.transcript_layout.addWidget(block)
            self.blocks.append(block)
            if has_issue:
                self.issue_indices.append(len(self.blocks) - 1)

        scroll.setWidget(transcript_container)
        content.addWidget(scroll, stretch=1)
        main_layout.addLayout(content)

        # Signals
        self.btn_next.clicked.connect(self.go_next_issue)
        self.btn_prev.clicked.connect(self.go_prev_issue)
        self.btn_save.clicked.connect(self.export_srt)

    def load_video_into_frame(self, path):
        # Attach VLC to the UI frame we created in init_ui
        self.vlc_player.set_nsobject(int(self.video_frame.winId()))
        media = self.vlc_instance.media_new(path)
        self.vlc_player.set_media(media)

    def update_issue_status(self):
        self.issue_label.setText(f"Low Confidence Issues: {len(self.issue_indices)}")

    def go_next_issue(self):
        if self.issue_indices:
            self.current_issue_pointer = (self.current_issue_pointer + 1) % len(self.issue_indices)
            self.jump_to_issue()

    def go_prev_issue(self):
        if self.issue_indices:
            self.current_issue_pointer = (self.current_issue_pointer - 1) % len(self.issue_indices)
            self.jump_to_issue()

    def jump_to_issue(self):
        idx = self.issue_indices[self.current_issue_pointer]
        block = self.blocks[idx]
        block.seek_here()
        block.editor.setFocus()
        block.editor.selectAll()

    def export_srt(self):
        path, _ = QFileDialog.getSaveFileName(self, "Save Corrected SRT", "", "SRT Files (*.srt)")
        if path:
            with open(path, "w", encoding="utf-8") as f:
                for i, block in enumerate(self.blocks):
                    f.write(f"{i+1}\n")
                    f.write(f"{ms_to_srt_time(block.start_ms)} --> {ms_to_srt_time(block.end_ms)}\n")
                    f.write(f"{block.editor.text()}\n\n")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    # Check these paths one last time!
    video_file = "data/input/sample.mp4"
    srt_file = "data/input/sample.srt"
    
    window = MainWindow(video_file, srt_file)
    window.show()
    sys.exit(app.exec())