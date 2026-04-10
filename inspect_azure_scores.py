import os
import csv
from dotenv import load_dotenv
from src.utils.audio import extract_audio
from src.services.azure_srt import get_word_level_data

load_dotenv()

def inspect_scores(video_path):
    # 1. Setup
    azure_key = os.getenv("AZURE_SPEECH_KEY")
    azure_region = os.getenv("AZURE_SPEECH_REGION")
    output_dir = "data/output"
    os.makedirs(output_dir, exist_ok=True)
    
    # 2. Extract and Transcribe
    audio_path = extract_audio(video_path)
    print("--- Transcribing with Azure (Detailed Mode) ---")
    word_data = get_word_level_data(audio_path, azure_key, azure_region)
    
    # 3. Save to CSV (Best for Excel/Sheets)
    csv_file = os.path.join(output_dir, "azure_confidence_report.csv")
    with open(csv_file, mode='w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(["Word", "Timestamp (ms)", "Confidence Score"])
        for item in word_data:
            writer.writerow([item['word'], item['offset'], round(item['confidence'], 4)])

    # 4. Save to Text File (Easy to read)
    txt_file = os.path.join(output_dir, "azure_confidence_report.txt")
    with open(txt_file, mode='w', encoding='utf-8') as f:
        f.write(f"Azure Confidence Report for: {video_path}\n")
        f.write("-" * 50 + "\n")
        for item in word_data:
            status = " [!] " if item['confidence'] < 0.7 else "     "
            line = f"{status}{item['word']:<15} | Score: {item['confidence']:.4f} | Time: {item['offset']:>8}ms\n"
            f.write(line)
            # Also print a preview to console
            print(line.strip())

    print("-" * 50)
    print(f"Inspection complete!")
    print(f"Spreadsheet: {csv_file}")
    print(f"Text report: {txt_file}")

if __name__ == "__main__":
    # Point this to your test video
    target_video = "data/input/sample.mp4"
    inspect_scores(target_video)