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
- **Long sections, long crossfades (an editor's practice):** build the music from a few long sections
  (intro, full section, outro) and join them with crossfades lasting seconds, on the bars. Both sides
  share the beat grid (whole-bar source offsets), so the kicks overlap through the fade. Section joins
  use 2 bars (≈4 s) up to about 7 bars (13 s), with log/equal-power curves. Jumps inside one groove can
  use 0.5–1.4 s. A frame-length join into a different-sounding section felt abrupt even with matched
  RMS and exact beats. End either with a long crossfade into the song's real ending, or by crossfading
  into a full instrumental part and fading out (6–15 s). Keep sung words out of every overlap. Audition
  `.sesx` sessions are XML: `audioClip` start/end/sourceIn in samples, `fadeIn`/`fadeOut` start/end points.
- In Premiere a long crossfade is a Constant Power transition with the length in timecode, centred on
  the join. A fade-out is a single-sided one at the end of the last music clip. The media on both sides
  of the join provides the handles. Read the result back (see `premiere-bridge`): a 101-frame crossfade
  landed centred, ±50 frames.
- **Repeated sections:** DJ edits loop parts of a track. Compare per-phrase energy in 5 bands
  (<90 Hz, 90–250, 250–2k, 2–6k, >6k) plus RMS. Phrases that match to 0.1 dB in every band are the
  same audio, so you can jump between them without a seam. Here the intro (with its vocal teaser) came
  back as the breakdown before the full-band drop.
- **Build-up without words:** start on the song's own instrumental intro, then join to where the bass
  enters, then to the breakdown, then the drop. Each join sits on a phrase start (same phrase phase),
  and the loudness change is the intended one (bass in +2.5 dB, drop +4 dB).
- Take whole phrases: for example the hook, the full-band verse and the first chorus, then jump to
  the song's own last bars for a real ending.
- Join on the same bar phase. Leave sung words whole: end before the pickup of the next line
  ("Soon I…" sits half a bar before the next phrase).
- **Trimming inside a sung verse:** a cut need not sit on a bar line. Cut from beat *k* to beat *k + 16*
  (the same position in the bar and phrase), where both points fall in a gap between sung words. To find
  one, take the harmonic part (`librosa.effects.hpss`) and look at its RMS in 50 ms steps ±300 ms around
  each candidate beat. You want a dip at the beat and the next word starting about 100 ms later. That
  removed one lyric pair cleanly, with levels within 1 dB.
- **End on the high:** a long, quieter song outro after the last chorus reads as "the mood goes down".
  Jump from the bar after the last chorus line to the song's last 1–3 bars (same phrase phase) and let
  the final hit decay under the end card.
- **Choosing the jump into an ending:** score each candidate pair (out-beat *a*, in-beat *b*, same phrase
  position) by how alike beats *a−4…a+3* and *b−4…b+3* are. Use beat-synchronous chroma (cosine) plus
  40-band mel dB, and pick the lowest score. DJ outros often thin out into a loop. A join straight from
  the chorus into the thin loop sounds like the music dropping out, even with matched RMS. Enter one bar
  before the song's own drop instead, then skip inside the loop (loop-internal jumps scored about 0.1, almost
  identical). Prove it with the mel-dB change over 1 s either side of the join: the abrupt join measured
  9.2 dB, the fixed one 4 dB, ordinary spots inside the song 2–4 dB.
- Check the join: RMS 1 s either side (matched within 0.1 dB here) and the sample step. Use a
  3–4 frame constant-power crossfade, plus a 3-frame fade-in if the first sample isn't near zero.
  Video: a short dip to black on the last frames, under the decay.

## 4. Cut list on the beat grid
- **Talking heads don't cut to music:** shots of someone talking into the camera look wrong on a music edit.
  Use laughs, smiles, action and general/wide shots instead, and don't show the same person in the same
  setup twice.
- **Rhythm that reads well:** people shots of 2–4 beats, broken up by 1-beat close-up inserts (hands,
  food, glasses, candles, gift details, lamps). Prefer people who are laughing or smiling.
- **Close-ups from medium shots:** punch in (about 1.2–1.6× over the fill scale) on the laughing face.
  OpenCV 4 Haar cascades (frontal + profile + mirrored profile; `opencv-python-headless<5`, because 5.x
  has no `CascadeClassifier`) propose faces on the first, middle and last frame. They are noisy, so
  choose the centre by eye on a gridded board. Then render the predicted crop for the first, middle and
  last frame of every shot before building: handheld shots drift out of a tight crop.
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
