# workers/apex_worker/location/apex_executor.py (Updated)
"""
APEX SKG Worker with Batch Processing Support
"""

# Add batch job type
async def _generate_batch(self, job: Dict[str, Any]) -> Dict[str, Any]:
    """Process batch generation job"""
    
    self._log_glyph('batch_start', f"Generating batch: {job['inputs']['batch_name']}", 0.9)
    
    try:
        batch_config = job['inputs']['batch_config']
        documents = job['inputs']['documents']
        
        result = await apex_protocol.generate_batch(batch_config, documents)
        
        self._log_glyph('batch_complete', f"Batch {result['batch_id']} generated", 1.0)
        
        return {
            "status": "success",
            "result": result
        }
        
    except Exception as e:
        self._log_glyph('batch_failed', str(e), 0.0)
        return {"status": "failed", "error": str(e)}