---
name: edit-to-music
description: Cutting a short edit of raw footage to a music track - reviewing long footage fast (contact sheets with a loudness bar, parallel reviewers writing a shot log), finding a track's exact tempo, downbeats, phrases and vocal lines, editing the music to length, turning a beat-based cut list into frame-exact cuts, and verifying picture and audio before and after export. Tool-agnostic (the cut list feeds Premiere, After Effects or ffmpeg). Use when the user wants footage cut to a song, a fast event/party recap, or cuts on the beat.
---

# Cutting footage to music (verified on a 1:43 party edit, 25 fps, 118 BPM disco track)

For laying the cut into Premiere see `premiere-bridge` (frame-exact placement, transitions, export).
Word-level lyrics use the faster-whisper recipe in `vo-timing`.

## 1. Review the footage fast
- **Contact sheets:** one frame every 2 s (`ffmpeg -vf fps=1/2:round=near,scale=320:180`), 6×5 per
  sheet, each thumb labelled `clip m:ss dB` with a bar for the RMS of the 2 s around it (loud = laughs,
  cheers). 40 min of SD footage made 54 sheets in about 20 s.
  **Trap:** with `fps=1/2` the thumb labelled *t* shows source second *t+1* (checked against exactly
  decoded frames). Label the real time, or add 1 s when reading the log.
- **Parallel reviewers:** split the sheets over about 4 subagents. Give each the label format, the
  timing trap and a TSV schema: `clip, in_s, out_s, shot (ECU..WS/DETAIL), type, score 1-5, quality
  (ok/soft/shaky/dark/whip), description`. Ask for `#` lines for unusable stretches, a summary with
  the story order and recurring people, and a top-12 list. Each took about 5 minutes for 13 sheets.
- Ask early whether clip sound is wanted. "Music only" removes all audio editing.

## 2. Analyse the track (librosa via `uv run --with librosa`)
- **Tempo:** `beat_track` intervals are quantised to the hop (512 at 22.05 kHz = 23 ms). Its median
  said 117.45 BPM for a track that is really 118.345 BPM. 1 BPM of error drifts about 1.5 frames per
  100 s at 25 fps. Instead, scan BPM in 0.005 steps with an onset envelope at hop 64. For each BPM,
  find the phase whose beat positions (±2 % of the period) carry the most onset energy, and keep the
  best BPM and phase. Then re-check the best phase offset per 40 s window: ±30 ms everywhere = a
  gridded track, one straight grid `beat(k) = t0 + k·period`.
- **Downbeats and phrases:** compute beat-synchronous chroma on the harmonic part, then the novelty
  between consecutive beats. Fold it mod 4, 8 and 16; the peaks mark bar and phrase starts (chords
  change there, sometimes a beat early). Also compare 8-beat blocks for each phase offset: the
  biggest block-to-block change marks the phrase phase. Confirm with the obvious events: the full
  band coming in (+5 dB RMS), and the song's last hit (the next beat drops 20 dB or more). Both fell
  on the same phrase phase.
- **Vocal map:** faster-whisper `medium`, `word_timestamps=True` on an excerpt, then convert each word
  to a beat index. `small` with VAD off invented lines in instrumental stretches.

## 3. Edit the music to length
- Take whole phrases: for example the hook, the full-band verse and the first chorus, then jump to
  the song's own last bars for a real ending.
- Join on the same bar phase. Leave sung words whole: end before the pickup of the next line
  ("Soon I…" sits half a bar before the next phrase).
- Check the join: RMS 1 s either side (matched within 0.1 dB here) and the sample step. Use a
  3–4 frame constant-power crossfade, plus a 3-frame fade-in if the first sample isn't near zero.
  Video: a short dip to black on the last frames, under the decay.

## 4. Cut list on the beat grid
- Write the cut list in beats: `(clip, source_in_s, beats, label)`. Give each music section a fixed
  number of beats (here intro 8, build 80, full band 48, chorus 44, outro 20) and fill it. Cut speed
  follows the energy: 4-beat shots in the build, 1–2 beats at the peak, 6 for a must-have reaction.
- Frames: `tl(i) = round(beat(k0+i)·fps) − round(beat(k0)·fps)`, piecewise per music segment. At
  118 BPM and 25 fps, beats alternate 12 and 13 frames, so never use a fixed frames-per-beat. The last
  shot runs to the end of the decay.
- Check every source range against the clip duration before building.

## 5. Verify before and after
- **Storyboard:** first, middle and last frame of every shot, decoded **exactly**
  (`select='eq(n\,N)'`, one ffmpeg run per clip). Input `-ss` on MPEG-2 program streams snapped
  ±2 frames and showed the wrong pictures. Typical fixes: in-points that start on a whip (move
  0.3–0.5 s), "laughs" that aren't, and end cards that pan off the logo.
- **After export:** decode frames at shot midpoints and match them against the exact source frames
  (offset 0 expected). Cross-correlate the exported audio with a reference render of the music edit:
  the lag should be constant (AAC priming gives a steady 1024 samples).
