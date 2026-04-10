import os
from src.utils.audio import extract_audio
from src.services.azure_srt import get_word_level_data
from src.services.otter_parser import parse_otter_srt
from src.utils.alignment import align_to_otter_blocks

# 1. Inputs
video_file = "data/input/sample.mp4"
otter_srt = "data/input/sample_otter.srt"

# 2. Get the Data
audio_path = extract_audio(video_file)
azure_words = get_word_level_data(audio_path, os.getenv("AZURE_SPEECH_KEY"), os.getenv("AZURE_SPEECH_REGION"))
otter_words = parse_otter_srt(otter_srt)

# 3. Align them
final_data = align_transcripts(otter_words, azure_words)

# 4. Check the results
print("\n--- ALIGNED DATA FOR GUI ---")
for item in final_data[:15]:
    status = "⚠️ LOW" if item['confidence'] < 0.7 else "OK"
    print(f"[{status}] {item['word']} ({item['confidence']:.2f}) at {item['start_ms']}ms")