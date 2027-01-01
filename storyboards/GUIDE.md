# Writing an episode
One JSON file = script + shots. `glass_1999.json` is the reference. Times inside a shot are seconds from its start; `"@3.4+0.2"` means "0.2 s after line 3, word 4 is spoken" (both count from 0).

**Script**: 85-130 words, 9-13 lines, one idea per line, spoken English. Line 0 is the most dramatic moment, already happening. Then stakes, complication, twist, payoff, short question. `emph` colours words, `pause` adds air, `speed`/`gain` shape delivery.

**Shot**: `cue` (when it starts), `cam`, and someone on screen. Aim for 1-2.5 s; change angle when the story changes.
- `cam.keys`: `[t, [pos], [look-at], fov, roll]`; `follow: "actor"` makes both relative to that actor, `aim: "ball"` tracks the ball.
- `actors`: `id, char, at [x,z]` or `path [[t,x,z],...]` (repeat a point to stop), `face` (degrees, actor, "ball", "cam"), `acts [[t, clip, {in,end,rate}]]`, `expr`, `look`, `speak`, `sweat`.
- `groups`: crowds of actors (`n, chars, at, size, clips, ring/arc/spots, runTo`).
- `ball`: `[t, point or "actor.rfoot|lfoot|head|lhand|rhand", mode to next key]`, modes `arc curl roll lin drop hold`. Joint keys are solved from the posed body, so contact is exact. Contact times: volley .42, kick .40, header .50, dive .42 s into the clip.
- Extras: `time` (slow motion), `hits` (net), `fx`, `shakes`, `flash`, `lines`, `labels`, `stamp`, `hud`, `crowd` 0-1, `palette` home/red/empty, `sfx`, `steps`.

Pitch: x from -52.5 to 52.5 (goals on the x ends), z from -34 to 34, metres. Keep labels at y <= .2 and faces clear of y .66-.74 (captions).

## Retention rules (evidence in data/research_retention.md)
- Two or more emotional reversals: hope, then loss, then hope.
- The last line should make someone send it to a friend: a debate, a dare, a fact they will want to repeat.
- Let the story set the length, 35-60 s by default, never 180 s or more. Cut anything that repeats.
- Put the real names and the match in the caption's first lines, so people searching can find it.
- Every post carries the AI label.

## Fog, light and sets
- `world.fogKeys` or a shot's `fog`: `[[t, near, far], ...]` in metres. 2.5/24 is thick, 1.5/15 is a wall. The crowd hides itself when far is under 42.
- `puffs`: `{at:[x,z], size:[x,z], n, o, speed, h}` drifting fog banks or steam. `light`: `{sky, sun, sunI, hemiI, fog}` overrides the episode's world for one shot.
- `props`: `{box:[w,h,d] | cyl:[r,h], at:[x,y,z], color, ry, wall}`; build rooms beyond the stands (z = 150). Actors accept `y` to stand on something.
- Headwear: `cap`, `flatcap`, `helmet`; `tash`; `metal` turns a character into a statue.
