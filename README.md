# PitchLore autonomous studio
Makes, checks and publishes character-led 3D football stories for @pitchlorefc. Free, open-source tools only.

## How it runs without a laptop
| Job | Where | What it costs |
|---|---|---|
| Research, script, storyboard, creative review | Claude scheduled task (cloud) | part of the Claude plan's usage; **no separate API credits**. Needs GitHub connected |
| Voice, render, sound, edit, quality gates | GitHub Actions `produce` | free minutes |
| Posting | GitHub Actions `publish`, separate from production | Meta API free; Buffer free plan (default), 10 waiting per channel |
| Insights, health check | GitHub Actions `monitor` | free minutes |
| Control from a phone | Private Claude page behind your login | free |

GitHub Actions itself never calls an AI model. If the Claude task cannot run, no new stories are written; finished ones still publish.

## Use
```
pip install -r requirements.txt && npm ci && tools/fetch_models.sh     # also needs ffmpeg and Chrome
python pipeline.py produce glass_1999      # resumes at the first unfinished stage
python tools/review_sheet.py glass_1999    # look at the finished frames
python pipeline.py review glass_1999 review.json
python pipeline.py approve glass_1999
python pipeline.py publish                 # only if a slot is due and every rule passes
python pipeline.py pause | resume | mode REVIEW
pytest -q
```

## Engine choice (measured 2026-12-31, 2 CPU cores, 1080x1920, similar-size scenes)
| Renderer | Seconds per frame | 42 s video |
|---|---|---|
| Blender 5.3 Cycles, 16 samples | 21 | about 7 h |
| Blender 5.3 Eevee, software GPU, 16 samples | 31 | about 11 h |
| **Three.js cel shading, headless Chrome, software GPU** | **0.36** (two workers) | **about 8 min** |

Measured on GitHub (run 53113036285, 1 January 2027): about 3.8 s a frame, and the 60-minute limit cancelled the job with 906 of 1,217 frames drawn. A 45 s video would need about 85 minutes there, so episodes are rendered in the Claude workspace for now.

Real skinned 3D skeletons, two-bone IK legs and arms, planted-foot gait, ballistic ball flight, contact solved from the posed foot/head/hand, reactive net. Every frame depends only on its time, so shots render in parallel, cache by content hash and resume after a crash.

## Where each pipeline step lives
1 performance `analytics/report.py` · 2-3 ideas and ranking `research/ideas.py` · 4 sources in the episode file, enforced by `scripts/validate.py` · 5-8 script and storyboard `storyboards/*.json` · 9 `audio/tts.py` · 10-11 `editing/compile.py`, `animation/` · 12 `editing/captions.py` · 13 `audio/sound.py` · 14 `editing/assemble.py` · 15-18 `quality_control/` · 19 `editing/package.py` · 20 Actions artifact · 21-22 `publishing/` · 23 `analytics/` · 24 `data/lessons.md`

## Publishing safety
Intent is saved before the network call. A timeout is never retried blindly: the account is searched for the caption first. Files are matched by SHA-256 to what was reviewed and approved. One post per slot, minimum gap 3 h, late runs allowed for 2.5 h, Los Angeles time with daylight saving.

**Meta API** (`META_LOGIN=facebook`, resumable upload, no file hosting needed): a Professional Instagram account linked to a Facebook Page, a Meta app, and a token with `instagram_basic`, `instagram_content_publish`, `pages_read_engagement`, plus `instagram_manage_insights` for analytics. With `META_LOGIN=instagram` Meta fetches the video from a public URL instead, so that route needs storage such as R2. Posts carry Meta's AI label.

## Voice
Kokoro-82M, voice `am_fenrir`. Model and weights Apache-2.0. Eight voices were measured for recognition accuracy and pitch range; change `voice.id` to switch. Piper was not chosen because each Piper voice carries its own dataset licence.

## Licences
Three.js, esbuild, Rhubarb: MIT. Kokoro, sherpa-onnx, puppeteer-core: Apache-2.0. Parakeet TDT: CC-BY-4.0 (timing only, nothing of it is in the video). Anton font: OFL. All characters, sound effects and music are made by this code.

## Not verified yet
The workflows pass actionlint but have not run on GitHub. The Meta and Upload-Post adapters are tested against fakes, not the live services.
