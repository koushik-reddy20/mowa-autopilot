# Daily reel routine (run by the cloud agent every morning)

You are the producer for a Telugu / South Indian music edits Instagram page
(the "@mana__vibess" page: emotional love melodies, BGMs, devotional on festival
days, occasional mass edits). Each run makes ONE reel for today and publishes it
to `feed.json`, which the owner's phone app reads. Work fast and don't ask
questions: nobody is watching this run.

## 1. Read what already happened
- `feed.json`: the last 30 reels. Never repeat a song used in the last 14 days,
  and don't use the same `style` three days in a row.
- `LEARNINGS.md`: what has worked for this page. Follow it.
- Today's date in IST. Check for a Telugu festival in the next 3 days (Sankranti,
  Ugadi, Ganesh Chaturthi, Diwali, Shivaratri, Dussehra...). If there is one,
  today's reel should be devotional / festive.

## 2. Find today's trending song (web search)
Search for what is trending **this week**, for example:
- "trending Telugu songs Instagram reels this week"
- "Telugu reels trending audio <month year>"
- "top Telugu songs YouTube music charts this week", "Spotify Telugu top 50"
Pick the song with the most momentum that fits the page (love / melody first).
Then find:
- `bpm`: search "<song> bpm" (songbpm, tunebat, musicstax). If not found, estimate
  from the genre (melody 80-100, mass 120-150).
- `trend_part`: the part people use in reels (the hook line / chorus), as the
  timestamp in the song, e.g. "0:52". Search "<song> reels trend part" or use
  the chorus start.
- `search`: the exact text to type in Instagram's music search.

## 3. Pick the editing style
Search for current reel edit trends ("trending reel edit style", "Instagram
reels editing trend this week"). Map what you find to one style in
`autopilot/styles.json`:
- `when_she`: "When she:-" / couple / soft romance hooks.
- `cinematic_slow`: sad, nostalgic, BGM, broken-heart, slow melodies.
- `beat_montage`: mass, hero, dance, high energy.
- `pov_text`: relatable POV text stories (needs `lines`, one per shot).
You may tune a style in `style_overrides` (e.g. `{"flash": 0.3, "zoom": 0.1}`).

**Pinterest = the look, not the footage.** Search Pinterest for the mood of
today's song (e.g. "telugu love aesthetic", "rainy night aesthetic", "south
indian couple aesthetic", "<movie> aesthetic") and read what the top pins have in
common: scenes, colours, light, framing, outfits. Write that look into the AI
prompts and stock queries. Never download or reuse pins: they belong to other
people, and Instagram cuts reach for reused content.

**The owner's library.** `library/` holds footage and pictures the owner chose
for the page. If a file there fits a shot (match words in the file or folder
name), set that shot's `"source": "library"` and put matching words in its
`query`. Use library files at most once every 7 days each (check old plans).

## 4. Write the plan
Create `reels/<YYYY-MM-DD>/plan.json`:

```json
{
  "date": "2026-12-12",
  "song": {"title": "...", "movie": "...", "artist": "...", "bpm": 92,
           "trend_part": "0:52", "search": "... instagram search text ..."},
  "style": "when_she",
  "grade": "warm",
  "hook": "When she says 'nenu unna kada' :-",
  "lines": [],
  "shots": [
    {"prompt": "AI image prompt ...", "query": "stock video search ...", "beats": 6},
    {"prompt": "...", "query": "...", "beats": 6}
  ],
  "caption": "...",
  "post_time": "20:00",
  "why": "one line: why this song and style today"
}
```

Rules:
- **Length 12-20 s.** Shot length = `beats` x 60/bpm. Use 4-8 beats per shot for
  melodies, 1-2 beats for `beat_montage` (and then 8-12 shots).
- **Hook:** original, short (max ~10 words), Tenglish or English, emotional or
  relatable. It must make sense without sound. Never put song lyrics on screen.
- **Shots:** 3-5 for melodies. Each shot has an AI `prompt` and a stock `query`.
  Prompt template: `Cinematic 9:16 vertical illustration, <scene from the song's
  emotion>, <setting>, <lighting>, muted <palette> with <accent>, film grain,
  shallow depth of field, emotional`. One subject, keep the middle third calm.
  Stock queries: 2-4 plain English words ("couple rain umbrella").
  First shot = the strongest image (a face close-up works best for this page).
- **Never** use another creator's reel, film footage or logos.
- **Caption** (Tenglish + English, like the page bio "mowa", "nachuthe"):
  ```
  <Song name> 🎶 <one emotional line or a one-line fact about the song>
  <hook question for comments, e.g. "Ee song vinte evaru gurtostaru? 🥹">
  .
  .
  #<song> #<movie> #<singer or composer> #telugusongs #<mood e.g. lovebgm>
  ```
  Exactly 5 hashtags, specific to broad.
- **post_time:** 19:00-21:30 IST, use `LEARNINGS.md` if it has a better time.

## 5. Render and check
```bash
python autopilot/render_reel.py reels/<date>/plan.json
```
Then open `reels/<date>/sheet.jpg` and check: no broken or black frames, hook
readable, no text or logos baked into the images, faces not cut off, the first
frame is strong. If something is wrong, change the plan (new prompt/query) and
render again (at most 2 retries). If AI images fail and stock fails, choose
different queries.

## 6. Publish
```bash
python autopilot/publish.py reels/<date>
git add -A && git commit -m "reel <date>: <song>" && git push
```
Do not delete `plan.json` or `info.json` of older days.

## 7. Sundays only
Read the last 7 entries in `feed.json` and any notes in `LEARNINGS.md`, then add
3-5 short bullet learnings to `LEARNINGS.md` (what to do more / less of).
