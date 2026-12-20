# Shorts quality playbook

Rules for every AI-made Short on this channel. Written after the dream-bedroom
Short (Dec 2026) came out technically fine but random and static. Read this
before scripting or spending credits on a new video.

## 1. Concept first, before any money is spent

- Every element needs a reason the viewer can feel in one second. If a choice
  (this animal, this month, this room) could be swapped for another without
  anyone noticing, the concept is not finished.
- One idea that connects all the scenes: a recurring character, a story with a
  setup and payoff, or a clear rule (e.g. each month's animal is that month's
  real birthstone colour, or the season actually matches the room).
- Write the one-line pitch and the payoff. If the payoff isn't surprising or
  satisfying, rework it before going further.
- Push back on a brief that lacks this, even a detailed one. Say what's missing
  and propose a fix before generating anything.

## 2. Something happens in every shot

- Each clip prompt describes an action with a beginning and an end (a pour, a
  pull, a reveal, a reaction), not a subject sitting in a place.
- Hook in the first second: motion or a reveal on frame one, plus the title.
- End on a payoff or a twist, then a comment prompt that lets viewers argue
  (never declare a winner for them).

## 3. Consistent look

- One style line shared by every shot: same camera height, lens feel,
  lighting direction and colour palette.
- For a recurring character, make a reference image first and generate each
  clip from it (image-to-video with a first frame), so the character looks the
  same in every scene.
- Ask for real animals ("a real living baby X, not a toy or plush") and "no
  people, no human hands"; both have gone wrong before.

## 4. Storyboard, then test, then the full run

1. Script + shot list with the action in each shot.
2. Stills for every shot with a cheap image model (cents each). Review them
   together for logic and consistency; fix before animating.
3. Generate 1-2 test clips on the chosen video model and check the frames.
4. Only then generate the rest. Check every clip's frames; redo wrong ones
   (tell the owner before more than 3 redos).

## 5. Model and budget

- Veo 3.1 Lite (about $0.08/s with audio at 1080p) is for tests and filler.
- Hero shots, or a whole video when quality matters, use a stronger model
  (e.g. Veo 3.1 Fast at about $0.12/s with audio, or full Veo 3.1). Check
  current prices with `make_clips_openrouter.py --dry-run` first.
- Keep enough credits on hand for the run plus redos: OpenRouter reserves a
  job's maximum cost up front and refuses jobs when the balance is low.
- Run jobs one or two at a time on small balances; three at once hit
  OpenRouter's in-flight limit.

## 6. Channel safety

- Don't make every upload the same template ("your birth month = ..."). Vary
  formats; YouTube's inauthentic content policy can demonetize a whole channel
  for templated, repetitive uploads.
- Turn on "altered or synthetic content" for realistic AI video.
- Music only from YouTube's Audio Library, with attribution if the track asks.
