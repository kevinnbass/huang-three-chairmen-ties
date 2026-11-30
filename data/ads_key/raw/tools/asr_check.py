"""Second reading of the voice-over of saved ad videos (faster-whisper large-v3 on CPU, int8), for comparison with
the congress pack's machine transcript. Audio is decoded by ffmpeg to 16 kHz mono. Run with the whisper venv:
asr_check.py <video> ... ; prints one JSON line per video."""
import json, subprocess, sys
import numpy as np
from faster_whisper import WhisperModel
m = WhisperModel('large-v3', device='cpu', compute_type='int8', cpu_threads=4, local_files_only=True)
for v in sys.argv[1:]:
    pcm = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', v, '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'],
                         capture_output=True, check=True).stdout
    audio = np.frombuffer(pcm, dtype=np.float32)
    segs, info = m.transcribe(audio, language='en', beam_size=5, vad_filter=False)
    print(json.dumps({'video': v.split('/')[-1], 'segments': [{'start': round(s.start, 2), 'end': round(s.end, 2), 'text': s.text.strip()} for s in segs]}), flush=True)
