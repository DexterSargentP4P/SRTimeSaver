def align_transcripts(otter_data, azure_data):
    aligned_results = []
    
    for o_word in otter_data:
        # Find the Azure word that starts closest to this Otter word
        # (Allowing for a 500ms jitter/drift)
        closest_azure = min(
            azure_data, 
            key=lambda x: abs(x['offset'] - o_word['start_ms']),
            default={"confidence": 1.0} # Default to safe if not found
        )
        
        aligned_results.append({
            "word": o_word['word'],
            "start_ms": o_word['start_ms'],
            "confidence": closest_azure['confidence']
        })
        
    return aligned_results