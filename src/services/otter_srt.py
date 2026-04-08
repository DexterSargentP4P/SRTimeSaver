import pysrt

def parse_otter_srt(srt_path):
    subs = pysrt.open(srt_path)
    otter_words = []
    
    for sub in subs:
        # Otter SRTs usually have multiple words per block
        text = sub.text.replace('\n', ' ')
        words = text.split()
        
        # We estimate word timing by dividing the duration of the block
        duration = (sub.end.ordinal - sub.start.ordinal)
        word_duration = duration / len(words) if words else 0
        
        for i, word in enumerate(words):
            otter_words.append({
                "word": word,
                "start_ms": sub.start.ordinal + (i * word_duration),
                "end_ms": sub.start.ordinal + ((i + 1) * word_duration)
            })
            
    return otter_words