# Lessons
- 2026-12-31: The two animated Reels had median 1,552 views and 33% skip; five still-image Reels 162 views and 54%. n=8, so a strong hint only. Invest in movement.
- The Barbados own-goal and Rogerio Ceni stories are already used.
- Labels belong above heads (y <= .2). Cheering arms must go out and up, never across the face.
- Check the finished MP4, not just scene stills: caption overlaps and a ball hanging in the net only showed there.

## 1 January 2027: engine upgrade (cloth, hands, crowd, scarves, feet)
- Shorts must overlap the top of the thigh: cloth movement there opened a skin gap at the hip. The upper thigh is now shorts-coloured.
- Worst-case foot slip (90th percentile) on the episode 1 storyboard fell from 0.49 to 0.34; the median stayed at 0.05. Touchdown is still the weakest part of the run.
- Four-shot timing here: 407 ms a frame against 380 before, about 7% slower.
- Before/after sheet: docs/sheets/2027-01-01_engine_before_after.jpg. Episode 1 was not re-rendered.

## 1 January 2027: episode 2, fog_1937
- Clips without an upper-body mask replace the legs, so a walking character glides. `peer`, `dejected` and `handsOnHead` are now upper-body only, and the new `nobody_glides` gate fails any moving character whose planted feet slide.
- The old planted_feet gate judged only the median across everyone, which hid four gliding characters. Check people one by one.
- Episode 1 has one such glide: a background player in shot 3 (about 6 s in). It was approved before the gate existed and was not changed.
- Over-the-shoulder shots from inside the goal: camera at x -53.3, y 1.85, in front of the net.
- Hide grass tufts (`"tufts": false`) for indoor or paved sets.
- When sources disagree, put both versions in the script. It is accurate and adds a beat.
- GitHub trial 53113036285 was cancelled at its 60-minute limit with 906 of 1,217 frames drawn: about 3.8 s a frame there against 0.39 s here. A 48 s video would need about 90 minutes.
