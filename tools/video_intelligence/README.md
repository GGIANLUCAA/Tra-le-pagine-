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

## V1.1 — optional OCR and hand diagnostics
- `--ocr tesseract --ocr-language eng`: CPU offline, install tesseract and the needed language packs. Outputs text, confidence and normalized boxes.
- `--ocr paddle --paddle-det DIR --paddle-rec DIR`: optional PaddleOCR 3.x and matching PaddlePaddle runtime. Preinstall both models and run with networking disabled. No model retrieval in the wrapper. Adapter pending real inference validation.
- `--hand-model FILE.task`: optional MediaPipe Tasks local hand model, samples only. Adapter pending real inference validation. Not an anatomy or finger-count QA gate.
- Qwen3-VL remains pending (hardware, model license and end-to-end inference).
- CI includes a synthetic title OCR check; never interpret synthetic test output as an approved artwork or a social performance metric.
- V1 base verified on run 47586544938 (4 seconds, one cut, median shot 2 seconds, audio RMS 0.08785); no ASR inference in that run.
- Docs: https://www.paddleocr.ai/main/en/version3.x/pipeline_usage/OCR.html ; https://developers.google.com/edge/mediapipe/solutions/vision/hand_landmarker?tab=Python

## Selected ready-made tools — 2026-12-06
Keep Android as controller; GitHub CPU runners execute isolated checks. No extra platform, new schedule, paid API, production changes, or deletion.
- CLIP is already implemented in ArtDiscovery V2 (tools/artdiscovery/archive_v2.py on artdiscovery/v2-archive-20261203), with existing hash dedup and tested ranking. Reuse it instead of copying another classifier. See ArtDiscovery HANDOFF and run 47143053820.
- ImageDedup is an optional comparison against existing hash results: `python tools/video_intelligence/optional_tools.py duplicates IMAGES --out candidates.json`. Read-only. Install imagededup in a dedicated environment.
- Silero VAD: `python tools/video_intelligence/analyze.py input.mp4 --vad --out report.json`. Optional standalone speech segmentation; Faster Whisper already offers VAD during transcription. Install silero-vad and onnxruntime in a separate CPU environment.
- MediaPipe and PaddleOCR adapters already exist in advanced.py; independent CPU pilot checks actual hand detection and title recognition with official public model downloads. Paddle pilot verifies the upstream library by model name; the local-directory wrapper still requires a separate production test. No real private asset sent to providers.
- Keep Tesseract fallback: verified synthetic title test run 47618786396.
- Optional pilot jobs run only for this branch. Failure of one does not block the rest. No production use until individual output and licenses are verified.

## Pilot findings 2026-12-06
Run 47621675302: ImageDedup PHash identified the exact copy among 3 fixture images; PaddleOCR upstream CPU inference recognized ART VISION. MediaPipe failed loading libGLESv2.so.2; Silero failed in torchaudio audio decoding (torchcodec required). The fix installs runtime graphics libraries and decodes normalized PCM with Python wave/NumPy/Torch instead of torchaudio. Push CI retries only failed tools; manual dispatch retains all four. Pending retest, no production or artwork-specific accuracy claims.
