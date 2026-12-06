# Video Intelligence Engine V1 — isolated pilot
Local diagnostic report for authorized video files only. Reuses the same libraries as modules/artvision_enigma and the ASR approach from src/gemini_voice.py; does not import rendering or voice-generation pipelines. No API billing, remote calls, video generation, changes to masters, cron or publishing.

## Usage
With FFmpeg/ffprobe installed, in a dedicated Python environment:
    pip install -r tools/video_intelligence/requirements.txt
    python tools/video_intelligence/analyze.py input.mp4 --out report.json --audio

Optional transcription: install faster-whisper==1.2.1 and supply an existing local CTranslate2 model directory with --whisper-model /path/to/model. No model download is initiated. Audio/transcript are opt-in. Reports may contain personal speech; keep private unless explicitly approved for sharing.

## What it measures
- Source SHA256, codec, duration, dimensions, presence of audio.
- PySceneDetect intervals, number of cuts and median duration; hard cuts are not semantic scenes.
- OpenCV brightness, edge variance, sampled differences at 0/1/3/5/7 seconds and near end.
- Optional librosa waveform RMS, peak, onset timings (not proof of beat alignment).
- Optional Faster Whisper language, text and timestamps (review accuracy).

UNAVAILABLE/PARTIAL are distinct from MEASURED. No artistic, anatomy, licensing, social reach or publication certification. Do not infer a winning strategy from legacy data or from shot count alone. Existing gates and editorial review remain mandatory.

## Test
    python -m unittest discover -s tools/video_intelligence -p 'test_*.py' -v
Synthetic fixtures are only technical tests, never social content. Full integration with real ArtVision/ArtMotion videos, PaddleOCR, MediaPipe and Qwen3-VL remains pending. Model licenses and compute must be checked before activation. Preserve links:
- https://github.com/Breakthrough/PySceneDetect
- https://github.com/SYSTRAN/faster-whisper
- https://github.com/openai/whisper
- https://github.com/FFmpeg/FFmpeg
- https://github.com/opencv/opencv
- https://github.com/librosa/librosa
- https://github.com/PaddlePaddle/PaddleOCR
- https://github.com/google-ai-edge/mediapipe
- https://github.com/QwenLM/Qwen3-VL
