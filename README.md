# video-from-clips-skill

A skill for Claude Code that turns a folder of phone or camera clips into a finished film: a year recap,
a vacation film, a family or event montage.

Claude reviews the footage, picks and groups shots, cuts them to the beat of your music and renders a draft
with a number on every shot. You reply "drop 4 and 8, keep the sound on 15, show more of 22" and get the next
version. Everything is rendered locally with FFmpeg.

## Install

As a plugin, inside Claude Code:

```
/plugin marketplace add tomWitkowski/video-from-clips-skill
/plugin install video-from-clips@video-from-clips
```

Or copy the skill folder:

```bash
git clone https://github.com/tomWitkowski/video-from-clips-skill
cp -r video-from-clips-skill/skills/video-from-clips ~/.claude/skills/
```

## Requirements

- FFmpeg 6.1+
- Python 3.10+ with Pillow
- Optional, for finding laughter and speech: `mediapipe`, `numpy` and the YAMNet model

## Use

Point Claude at your clips:

> Make an 8-minute film from the clips in ~/Videos/2030, with the songs in ~/Music/film.

## Good to know

- Claude judges footage from sampled frames and measured audio. It does not watch or listen to the film, so
  review each draft yourself.
- Frames from your clips are sent to the model while it selects shots.
- Beat detection assumes steady 4/4 music between 80 and 160 BPM.
- Music is yours to supply. A film with commercial songs is for private use.

## Contents

| Path | What |
|---|---|
| `skills/video-from-clips/SKILL.md` | workflow, editing lessons, technical traps |
| `scripts/survey.py` | contact sheets of all footage |
| `scripts/beats.py` | tempo and downbeats of each song |
| `scripts/sounds.py` | timestamps of laughter and speech |
| `scripts/assemble.py` | renders the film from `plan.json` |

(`scripts/` is inside the skill folder.)

## License

MIT
