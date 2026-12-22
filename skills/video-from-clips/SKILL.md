---
name: video-from-clips
description: Assemble a finished film (year recap, vacation film, family or event montage) from a folder or collection of phone/camera clips - selecting shots, grouping them into chapters, cutting to music, and refining over review rounds with the user. Use whenever someone wants "a video from these clips", a highlight or memory film, a montage with songs, or gives feedback on a previous cut, even if they never say "montage". Not for single-file edits (trim, convert, caption one video).
compatibility: FFmpeg 6.1+, Python 3.10+ with Pillow. Optional local sound classifier (mediapipe + YAMNet) for finding laughter or speech.
---

# Film from a collection of clips

You choose and order the shots; the user judges. You cannot watch motion or hear audio - you see sampled
frames and measure sound - so build fast rough cuts that are easy to criticise, and iterate.

## 0. Agree the brief (ask only what you cannot infer)
Which sources and period, target length, chapters or themes, what to leave out, where it will be played
(a TV needs the safe format below), music files. Defaults: 1080p30, about 8 minutes at most, chronological.
Use the user's own file names as hints: a clip they renamed is a clip they care about, and files they
deleted stay out.

Music: use files the user supplies. If they ask you to fetch songs, say it is for private use only
(a film with commercial music should not be published), and check you picked the official recording.

Keep the originals read-only. Put output in a new folder, one new file per version, so earlier cuts survive.

## 1. Survey
    python3 scripts/survey.py WORK CLIPDIR [CLIPDIR ...]
Writes `WORK/clips.json` and contact sheets (8 frames per clip). Read **every** sheet before choosing.
Note place/day groups, best moments, duplicates, sideways footage, covered lens, and anything private
(someone undressing, documents, screens): leave that out and tell the user. For long or promising clips
make a dense sheet: `python3 scripts/survey.py WORK --dense CLIP START END N`.

## 2. Find the moments worth hearing
If the user cares about reactions (a child laughing, a toast, a remark):
    python3 scripts/sounds.py MODEL.tflite CLIP...
(setup is in its docstring). Confirm hits on frames. Or let the user name the shots by number - often quicker.

## 3. Music and rhythm
    python3 scripts/beats.py WORK/songs.json SONG...
Gives BPM and the first downbeat. Cuts land on beats, chapters start on a bar, a song change coincides
with a chapter change. Check that the song total roughly matches the planned length.

## 4. Write the plan and render
Write `plan.json` (format: `references/plan-format.md`), then
    python3 scripts/assemble.py plan.json FILM_v1.mp4 --work WORK/render
It snaps lengths to beats, mixes music with the chosen original sound, numbers every shot in the lower
left corner and writes `FILM_v1.shots.txt` (number, timecode, source, offset). Unchanged shots are cached,
so later rounds are quick. Rendering takes minutes: run it in the background.

## 5. Check before handing over
- Duration equals the printed length; `ffmpeg -v error -i FILM -f null -` prints nothing.
- Pull one frame from every shot and look: black frames, rotated picture, cut-off heads, fingers on the lens.
- Say plainly what you did not verify (motion, sound, playback on their TV).

## 6. Review rounds
Ask for feedback by number: remove / replace / shorten / lengthen / keep sound / caption. Numbers shift
between versions, so say which version a number refers to. Map numbers to sources through the list file
of **that** version before editing. When a request is ambiguous ("more on shot 7"), look inside the source
clip for the moment instead of just extending the cut. Render the final with `--no-numbers`, and polish
music transitions only once the shots are settled.

## Editing taste (learned from real review rounds - apply from the first cut)
- **Near-duplicates are the most common complaint.** Never use two takes of the same scene back to back,
  or split one clip into two look-alike shots. When in doubt, keep one.
- **Titles sparingly:** an opening title and place names. No month subtitles, mood chapter names or end
  cards unless asked. Small captions only for milestones the user names.
- **Don't over-represent one outing** - two shots can be enough for a short visit.
- **Vary length:** about 2-5 s for scenery and filler; longer only where something happens. Let the action
  finish (the throw lands, the view appears) rather than cutting on the clock.
- **Original sound is off by default**, on for chosen shots with the music ducked. In a first cut, when you
  don't yet know which moments matter, keep originals audible and music quiet so the user can pick.
- **Don't drop sideways footage - rotate it.** Phones can turn mid-clip, so check the chosen range.
- Vertical clips sit on a blurred background. A split screen suits simultaneous action (two players and an
  onlooker); tell the user when the panels were not actually simultaneous.

## Technical traps
- TV-safe output: H.264 High@4.0, yuv420p, 30 fps constant, AAC stereo, `+faststart` (assemble.py does this).
- FFmpeg durations need a leading zero: `d=0.6`, never `d=.6`.
- Concatenating segments with audio drifts; assemble.py joins audio sample-exactly and retimes video.
- A 29 fps source shown at 30 fps stutters: set `"smooth": true` (plays about 3% faster).
- Judge a rotation or crop on a frame before rendering the whole film.
- Phones over MTP are slow: list names first, copy only what is needed, verify sizes.
