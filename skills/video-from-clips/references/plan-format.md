# plan.json

```json
{
  "songs_file": "WORK/songs.json",
  "parts": [
    {"song": "intro.m4a",
     "chapters": [
       {"title": "2030", "shots": [
          {"clip": "/abs/a.mp4", "start": 3.0, "sec": 6},
          {"clip": "/abs/b.mp4", "start": 0, "sec": 4, "sound": true, "caption": "First steps"},
          {"clip": "/abs/c.mp4", "start": 12, "sec": 4, "rotate": "left", "smooth": true}
       ]},
       {"title": null, "shots": [
          {"sec": 8, "sound": true, "panels": [
             {"clip": "/abs/d.mp4", "start": 10, "x": 0.4},
             {"clip": "/abs/d.mp4", "start": 60, "x": 0.5},
             {"clip": "/abs/e.mp4", "start": 2, "x": 0.7}]}
       ]}
     ]}
  ]
}
```

- `song`: file name as listed in songs.json; `null` = no music (original sound stays on everywhere).
- `title`: centred chapter title, or null. The first title of the film is drawn large.
- `sec`: wanted length; rounded to an even number of beats (minimum 4).
- `sound`: keep original audio and duck the music. `caption`: small text near the bottom.
- `rotate`: "left" (counter-clockwise) or "right". `panels`: side-by-side screens, `x` = horizontal
  centre of each crop as a fraction of width.
- If a part is longer than its song, the longest shots without sound or caption are shortened.
