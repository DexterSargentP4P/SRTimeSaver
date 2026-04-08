import json
import time
import azure.cognitiveservices.speech as speechsdk

def get_word_level_data(audio_path, key, region):
    speech_config = speechsdk.SpeechConfig(subscription=key, region=region)
    # IMPORTANT: We need Detailed format for word-level confidence
    speech_config.output_format = speechsdk.OutputFormat.Detailed
    
    audio_config = speechsdk.audio.AudioConfig(filename=audio_path)
    speech_recognizer = speechsdk.SpeechRecognizer(speech_config=speech_config, audio_config=audio_config)

    all_results = []
    done = False

    def handle_final_result(evt):
        if evt.result.reason == speechsdk.ResultReason.RecognizedSpeech:
            # The JSON contains the NBest list, which has the word-level details
            json_data = json.loads(evt.result.json)
            best_transcription = json_data['NBest'][0]
            
            for word in best_transcription.get('Words', []):
                all_results.append({
                    "word": word['Word'],
                    "offset": word['Offset'] / 10000, # Convert HNS to milliseconds
                    "duration": word['Duration'] / 10000,
                    "confidence": word['Confidence']
                })

    def stop_cb(evt):
        nonlocal done
        done = True

    # Connect callbacks for continuous recognition
    speech_recognizer.recognized.connect(handle_final_result)
    speech_recognizer.session_stopped.connect(stop_cb)
    speech_recognizer.canceled.connect(stop_cb)

    print("--- Azure is transcribing... ---")
    speech_recognizer.start_continuous_recognition()
    
    while not done:
        time.sleep(0.5)
        
    speech_recognizer.stop_continuous_recognition()
    return all_results