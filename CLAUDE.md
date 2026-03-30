# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

AI-powered video dubbing pipeline that takes Korean/Chinese short-form drama videos, translates dialogue to English, generates dubbed audio via TTS, preserves background audio, and outputs a watchable dubbed video. Single-command execution, fully API-driven.

## Pipeline Steps

1. **Extract audio** from MP4 (ffmpeg)
2. **Separate audio** into vocals + background (LALAL.AI API v1)
3. **Transcribe** vocals with timestamps and speaker diarization (Deepgram API)
4. **Assign speakers** — map speaker labels to male/female voices
5. **Translate** segments to English (DeepL API)
6. **TTS** — generate English audio per segment (ElevenLabs API)
7. **Align timing** — speed up (max ~1.15x) or pad silence to match original
8. **Stitch** all TTS segments into one timeline
9. **Mix** stitched TTS with background audio (ffmpeg)
10. **Mux** mixed audio back into the original video (ffmpeg)

## Tech Stack

- **Language:** Python 3.14
- **Audio/Video processing:** ffmpeg (subprocess calls, no wrapper library)
- **APIs:** LALAL.AI (audio separation), Deepgram (STT), DeepL (translation), ElevenLabs (TTS)
- **SDKs:** `deepgram-sdk`, `deepl`, `elevenlabs`, `requests` (for LALAL.AI), `python-dotenv`

## Environment Notes

- **FFmpeg:** System-installed via `winget install ffmpeg` (both `ffmpeg` and `ffprobe` in PATH)
- FFmpeg discovery in config.py: `FFMPEG_PATH` env var override → system PATH via `shutil.which`
- Use `ffprobe` for duration queries
- API keys stored in `.env` (see `.env.example` for signup URLs)

## Architecture

### Data Flow
All steps share a `PipelineContext` dataclass (defined in `models.py`) with nested `Segment` objects. State is serialized to `{work_dir}/pipeline_state.json` after each step for resumability.

### Step Function Signature
Every step module exposes: `run(ctx: PipelineContext, config: Config, tracker: StepTracker)`

### Resumability
`python main.py input/video.mp4 --resume` loads last state and skips completed steps.

## Project Structure

```
main.py              # Orchestrator — CLI entry point
config.py            # Configuration, .env loading, FFmpeg discovery
models.py            # PipelineContext + Segment dataclasses
logger.py            # Structured logging + StepTracker context manager

01_extract_audio.py          # ffmpeg: MP4 → mono WAV 44100Hz
02_separate_audio_lalal.py   # LALAL.AI v1: upload → split → poll → download
03_transcribe_deepgram.py    # Deepgram: nova-3, diarize, utterances
04_assign_speakers.py        # Round-robin male/female, editable speaker_map.json
05_translate_deepl.py        # DeepL: batch translate (50/call)
06_tts_elevenlabs.py         # ElevenLabs: MP3 per segment → convert WAV → measure duration
07_align_segments.py         # ffmpeg: apad / atempo / truncate
08_stitch_audio.py           # ffmpeg: adelay + amix on silent base track
09_mix_audio_ffmpeg.py       # ffmpeg: background volume=0.35 + amix
10_mux_video_ffmpeg.py       # ffmpeg: -c:v copy, no re-encode

utils/
  __init__.py
  ffmpeg.py          # run_ffmpeg(), get_duration() via ffprobe
  audio.py           # get_wav_duration() via wave module
  timing.py          # calculate_alignment() → pad/speed_up/truncate
  costing.py         # Per-API cost estimators
  retry.py           # requests_with_retry() + download_file()

input/               # User drops MP4 files here
output/              # Dubbed videos land here
work/                # Intermediate files (timestamped subdirs per run)

.env.example         # API key template with signup URLs
.env                 # Actual keys (gitignored)
requirements.txt
.gitignore

tests/
  conftest.py        # Shared fixtures: FFmpeg-generated WAV/MP4, mock Config, sample Segments
  test_models.py     # Segment + PipelineContext serialization, save/load
  test_config.py     # load_config, validate_config, FFmpeg discovery
  test_logger.py     # get_logger idempotency, StepTracker timing/cost
  test_utils_ffmpeg.py   # run_ffmpeg, get_duration with real FFmpeg
  test_utils_audio.py    # get_wav_duration, validate_audio_file
  test_utils_timing.py   # calculate_alignment pure logic
  test_utils_costing.py  # Cost estimators + format_cost_summary
  test_utils_retry.py    # requests_with_retry, download_file
  test_01_extract_audio.py    # Real FFmpeg extraction
  test_02_separate_audio.py   # Mocked LALAL.AI HTTP flow
  test_03_transcribe.py       # Mocked Deepgram SDK
  test_04_assign_speakers.py  # Real logic, speaker_map.json
  test_05_translate.py        # Mocked DeepL SDK
  test_06_tts.py              # Mocked ElevenLabs SDK
  test_07_align.py            # Real FFmpeg pad/speed/truncate
  test_08_stitch.py           # Real FFmpeg segment stitching
  test_09_mix.py              # Real FFmpeg audio mixing
  test_10_mux.py              # Real FFmpeg video muxing
  test_main.py                # CLI args, orchestration, resume
  test_e2e_mocked.py          # Full pipeline, all APIs mocked
  test_e2e_no_lalal.py        # Integration: real APIs except LALAL.AI

pyproject.toml       # pytest config (custom markers)
```

## Key Constraints

- Timing alignment target: +/-500ms of original segment timing
- TTS speed adjustment capped at ~1.15x; if still too long, truncate with warning
- Background audio volume reduced (~0.35x) when mixing with dubbed dialogue
- Processing target: <3 min per 1 min of video
- Cost target: ~$0.55-$1.05 per 1-minute video

## API Integration Details

| API | Auth | Python Package | Key Patterns |
|-----|------|---------------|-------------|
| LALAL.AI | `X-License-Key` header | `requests` | Async polling: upload → split/demuser → poll /check/ every 5s → download |
| Deepgram | API key | `deepgram-sdk` | `PrerecordedOptions(model="nova-3", diarize=True, utterances=True)` |
| DeepL | API key | `deepl` | `translate_text([list], target_lang="EN-US")`, batch 50/call |
| ElevenLabs | API key | `elevenlabs` | `text_to_speech.convert()`, different voice_id per speaker |

## Commands

```bash
# Setup
pip install -r requirements.txt
cp .env.example .env  # Then fill in API keys

# Run pipeline
python main.py input/video.mp4
python main.py input/video.mp4 --language ko
python main.py input/video.mp4 --resume   # Resume from last checkpoint
```

## Testing

184 unit tests + 2 integration tests. All unit tests run without API keys — external services are fully mocked. FFmpeg-dependent tests use real FFmpeg with tiny generated fixtures (lavfi sine waves and color bars).

```bash
# Run all unit tests (no API keys needed)
pytest tests/ -v

# Run a specific test file
pytest tests/test_07_align.py -v

# Integration e2e (needs real API keys in .env, skips LALAL.AI)
RUN_INTEGRATION_TESTS=1 pytest tests/test_e2e_no_lalal.py -v
```

### Test Conventions
- One test file per source module (`test_<module>.py`)
- Session-scoped FFmpeg fixtures in `conftest.py` — generated once, shared across all tests
- Step modules imported via `importlib.import_module()` (digit-prefixed filenames)
- External APIs mocked via `unittest.mock.patch`; real FFmpeg used for audio/video processing steps
- Custom marker `@pytest.mark.integration` for tests requiring real API keys

## Next Steps — Getting to a Real Run

### 1. Get API Keys

Sign up and grab keys for each service. All have free tiers sufficient for testing:

| Service | Free Tier | Sign Up |
|---------|-----------|---------|
| **Deepgram** | $200 credit | https://console.deepgram.com/signup |
| **DeepL** | 500K chars/month | https://www.deepl.com/pro#developer |
| **ElevenLabs** | 10K chars/month | https://elevenlabs.io/ |
| **LALAL.AI** | Paid license required | https://www.lalal.ai/ |

**Priority order:** Deepgram + DeepL + ElevenLabs first (all have free tiers). LALAL.AI last (paid only — the integration test skips it anyway).

### 2. Configure .env

```bash
cp .env.example .env
# Then fill in your keys:
```

```
LALAL_LICENSE_KEY=your_key_here
DEEPGRAM_API_KEY=your_key_here
DEEPL_API_KEY=your_key_here
ELEVENLABS_API_KEY=your_key_here
```

Validate keys are loaded correctly:
```bash
python -c "from config import load_config, validate_config; c = load_config(); print(validate_config(c))"
```
An empty list `[]` means all keys are set and FFmpeg is found.

### 3. Run Unit Tests (No API Keys Needed)

Verify everything works before touching real APIs:
```bash
# All 184 unit tests — mocked APIs, real FFmpeg
pytest tests/ -v

# Quick smoke test on a single module
pytest tests/test_01_extract_audio.py -v
```

### 4. Run Integration Test (Real APIs, No LALAL.AI)

This exercises Deepgram + DeepL + ElevenLabs with real API calls against a tiny generated fixture:
```bash
RUN_INTEGRATION_TESTS=1 pytest tests/test_e2e_no_lalal.py -v
```

### 5. Run Pipeline on Real Video Content

Drop an MP4 into `input/` and run:
```bash
# Korean drama clip
python main.py input/your_video.mp4 --language ko

# Chinese drama clip
python main.py input/your_video.mp4 --language zh

# Resume if interrupted mid-pipeline
python main.py input/your_video.mp4 --resume
```

Output lands in `output/`. Intermediate files (WAVs, TTS segments, etc.) are in `work/`.

### 6. Test Individual Pipeline Steps

To debug or iterate on a specific step, run the pipeline once (it checkpoints after each step), then use `--resume` to re-run from where it left off. You can also inspect intermediate files in `work/<timestamp>/`:

- `full_audio.wav` — extracted audio (step 1)
- `vocals.wav` / `background.wav` — separated tracks (step 2)
- `pipeline_state.json` — full pipeline state with segments, timestamps, translations
- `segments/seg_*.wav` — individual TTS outputs (step 6)
- `segments/aligned_*.wav` — time-aligned TTS (step 7)
- `stitched_tts.wav` — all TTS segments on one timeline (step 8)
- `mixed_audio.wav` — TTS + background combined (step 9)
- `output/*.mp4` — final dubbed video (step 10)

### 7. Validate Output Quality

After a successful run, check:
- **Lip-sync / timing:** Are dubbed lines landing within ~500ms of the original dialogue?
- **Speaker voices:** Do male/female assignments sound right? Edit `work/<run>/speaker_map.json` and `--resume` from step 6 to reassign.
- **Background audio:** Is the background audible but not overpowering? Adjust `background_volume` in config if needed.
- **Translation quality:** Check `pipeline_state.json` for the translated text per segment.

### 8. Cost Tracking

The pipeline logs per-step cost estimates. For a 1-minute video, expect roughly:
- Deepgram STT: ~$0.01
- DeepL translation: ~$0.01
- ElevenLabs TTS: ~$0.50–$1.00 (dominant cost)
- LALAL.AI: depends on license tier

Total target: **~$0.55–$1.05 per minute** of video.
