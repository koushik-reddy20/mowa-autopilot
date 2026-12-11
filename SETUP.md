# Mowa Auto: setup

## How it works
```
 6:30 AM IST, in the cloud (laptop and phone can be off)
 ┌──────────────────────────────────────────────────────────┐
 │ Claude scheduled task (cloud)                            │
 │  1. web search: trending Telugu song + trending edit     │
 │  2. writes plan.json (song, BPM, trend part, hook, shots)│
 │  3. render_reel.py: AI images / stock video → 9:16 reel  │
 │     cut on the song's beat, hook text, watermark          │
 │  4. checks the frames, re-renders if bad                  │
 │  5. publish.py → feed.json, git push                      │
 └──────────────────────────────────────────────────────────┘
                 │ (GitHub repo = free storage)
                 ▼
 7:30 PM, phone: Mowa Auto app, one notification a day
   → watch preview → "Post to Instagram" → add the song → Share
```

## One-time setup
1. **GitHub:** create a free account and a **public** repo named `mowa-autopilot`,
   then push this folder to it. (Public, so the phone can read the reels without a password.
   No keys are stored in the repo.)
2. **Free stock video key:** sign up at pixabay.com, then copy your key from pixabay.com/api/docs (free). (Pexels has paused new keys.)
3. **AI images (optional, better look):** a Replicate account + API token (FLUX schnell,
   very cheap per image) or an OpenAI API key.
4. **Cloud task:** in Claude, create a scheduled cloud task on the repo:
   - schedule: every day 06:30 IST (01:00 UTC)
   - prompt: `Follow ROUTINE.md and make today's reel.`
   - environment variables: `PIXABAY_API_KEY`, and `REPLICATE_API_TOKEN` or `OPENAI_API_KEY`
   - network access: allow pixabay.com, cdn.pixabay.com, api.openai.com, api.replicate.com,
     replicate.delivery (or "full" access) so it can download media and search the web
   - setup script: `bash setup.sh` (installs ffmpeg)
   - allow it to push to `main`
5. **Phone app:** build with your repo address, install the APK on the S25 Ultra:
   ```
   bash android/build.sh https://raw.githubusercontent.com/<you>/mowa-autopilot/main/
   ```
   You can also change the address later in the app's Settings.

## Daily posting (about 20 seconds)
Notification → open Mowa Auto → **Post to Instagram** (it downloads the reel, copies the caption
and opens Instagram) → Reel → **Add audio** → search the song shown → start at the time shown
→ paste caption → Share.

## Why the reel is silent
Film songs can only be used legally from Instagram's own music library, and only reels that use
the library song join the song's trending audio page (that's where the reach comes from).
Cuts are timed to the song's BPM, so they land on the beat once you add the song.

## Files
- `ROUTINE.md`: the cloud agent's daily instructions.
- `autopilot/render_reel.py`: renderer. `autopilot/styles.json`: edit styles.
- `autopilot/publish.py`: updates `feed.json`, prunes videos older than 14 days.
- `LEARNINGS.md`: what works for the page (updated every Sunday).
- `android/`: the phone app.
