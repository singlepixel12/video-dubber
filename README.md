# Video Dubber

AI-powered video dubbing pipeline that translates Korean/Chinese drama dialogue to English, generates dubbed audio with TTS, preserves background audio, and outputs a watchable dubbed MP4.

## Quick Start

### 1. Install FFmpeg

```bash
winget install ffmpeg
```

### 2. Install Python dependencies

```bash
pip install -r requirements.txt
```

### 3. Set up API keys

```bash
cp .env.example .env
```

Edit `.env` and fill in your API keys:

| API | Sign Up | Free Tier |
|-----|---------|-----------|
| [LALAL.AI](https://www.lalal.ai/) | Buy license | Pay-per-use |
| [Deepgram](https://console.deepgram.com/signup) | Free signup | $200 credit |
| [DeepL](https://www.deepl.com/pro#developer) | Free signup | 500K chars/mo |
| [ElevenLabs](https://elevenlabs.io/) | Free signup | 10K chars/mo |

### 4. Run

```bash
# Place your video in input/
python main.py input/video.mp4

# Specify source language (default: ko)
python main.py input/video.mp4 --language zh

# Resume from last checkpoint after failure
python main.py input/video.mp4 --resume
```

Output lands in `output/video_dubbed.mp4`.

## Pipeline Steps

| Step | What | Tool |
|------|------|------|
| 01 | Extract audio from video | FFmpeg |
| 02 | Separate vocals + background | LALAL.AI |
| 03 | Transcribe with speaker diarization | Deepgram |
| 04 | Assign male/female voices | Local logic |
| 05 | Translate to English | DeepL |
| 06 | Generate TTS audio per segment | ElevenLabs |
| 07 | Align TTS timing to original | FFmpeg |
| 08 | Stitch segments into timeline | FFmpeg |
| 09 | Mix dubbed audio + background | FFmpeg |
| 10 | Mux audio into video | FFmpeg |

## Customization

### Voice Assignment

After step 04, check `work/<run>/speaker_map.json`. Edit gender/voice assignments, then re-run with `--resume` to regenerate from step 04 onward.

### Cost Estimate

~$0.55–$1.05 per minute of video.

## Testing

All unit tests run without API keys — external services are fully mocked. FFmpeg-dependent tests use real FFmpeg with tiny generated fixtures.

```bash
# Run all unit tests (184 tests, no API keys needed)
pytest tests/ -v

# Integration test (needs real Deepgram/DeepL/ElevenLabs keys in .env)
RUN_INTEGRATION_TESTS=1 pytest tests/test_e2e_no_lalal.py -v
```

## Project Structure

```
main.py              # CLI entry point + orchestrator
config.py            # .env loading, FFmpeg discovery
models.py            # PipelineContext + Segment dataclasses
logger.py            # Logging + StepTracker

01-10_*.py           # Pipeline step modules

utils/
  ffmpeg.py          # FFmpeg subprocess wrapper
  audio.py           # WAV duration + validation
  timing.py          # Alignment calculations
  costing.py         # Cost estimators
  retry.py           # HTTP retry + download

tests/
  conftest.py        # Shared fixtures (FFmpeg-generated WAV/MP4)
  test_*.py          # One test file per source module (21 files)
  test_e2e_*.py      # End-to-end pipeline tests

input/               # Drop MP4 files here
output/              # Dubbed videos
work/                # Intermediate files (per run)
```
