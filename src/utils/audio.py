import os
from moviepy import VideoFileClip

def extract_audio(video_path):
    """
    Extracts audio from a video file and converts it to a format 
    optimized for Azure Speech-to-Text (16kHz, Mono, PCM WAV).
    """
    # 1. Ensure the temp directory exists
    temp_dir = os.path.join("data", "temp")
    if not os.path.exists(temp_dir):
        os.makedirs(temp_dir)
        print(f"Created directory: {temp_dir}")

    # 2. Generate the output filename based on the input video name
    base_name = os.path.basename(video_path)
    file_name_without_ext = os.path.splitext(base_name)[0]
    output_path = os.path.join(temp_dir, f"{file_name_without_ext}.wav")

    print(f"--- Processing: {base_name} ---")

    try:
        # 3. Load the video clip
        video = VideoFileClip(video_path)
        
        # 4. Extract and write the audio
        # Azure performs best with 16000Hz, Mono (nchannels=1)
        # codec='pcm_s16le' ensures it's a standard WAV format
        video.audio.write_audiofile(
            output_path, 
            fps=16000, 
            nbytes=2, 
            codec='pcm_s16le', 
            ffmpeg_params=["-ac", "1"] 
        )
        
        print(f"--- Successfully extracted audio to: {output_path} ---")
        return output_path

    except Exception as e:
        print(f"Error extracting audio: {e}")
        return None
    finally:
        # Clean up memory
        if 'video' in locals():
            video.close()

if __name__ == "__main__":
    # Quick test line if you run this file directly
    # extract_audio("data/input/your_test_video.mp4")
    pass