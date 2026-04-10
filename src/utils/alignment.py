def align_to_otter_blocks(otter_blocks, azure_data):
    """
    Checks each Otter block against Azure confidence scores.
    """
    final_blocks = []
    
    for block in otter_blocks:
        # Check if any Azure word within this block's timeframe has low confidence
        # We look for Azure words that start between the block's start and end times
        relevant_azure_words = [
            a for a in azure_data 
            if block['start_ms'] <= a['offset'] <= block['end_ms']
        ]
        
        # If any word in this timeframe is < 0.45, mark the whole block as an issue
        has_issue = any(a['confidence'] < 0.45 for a in relevant_azure_words)
        
        final_blocks.append({
            "start_ms": block['start_ms'],
            "end_ms": block['end_ms'],
            "text": block['text'],
            "has_issue": has_issue
        })
        
    return final_blocks