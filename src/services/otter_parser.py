import pysrt

def parse_otter_srt(srt_path):
    """
    Converts an Otter SRT into a list of block objects (full lines).
    """
    subs = pysrt.open(srt_path)
    otter_blocks = []
    
    for sub in subs:
        otter_blocks.append({
            "text": sub.text.replace('\n', ' '), # The full line of text
            "start_ms": sub.start.ordinal,       # Start time in ms
            "end_ms": sub.end.ordinal            # End time in ms
        })
            
    return otter_blocks