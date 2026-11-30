---
name: china-tech-daily-videos
description: Daily AI Tour China video factory. Researches the past week's most talked-about China technology news (SCMP and other outlets plus social media buzz), picks 10 topics, and produces 10 two-minute narrated explainer videos (Kokoro voice, captions, data visuals), each ending with the AITourChina.com call to action, then uploads them to Google Drive. Use when asked to run the daily China tech videos, make the 10 daily explainers, or run the AI Tour China video skill.
---

# China Tech Daily Videos

Produce **10 explainer videos** about this week's most interesting China tech stories and deliver them to Google Drive.
Each video is about **2 minutes**, narrated with the **Kokoro** voice `am_michael`, built from a JSON script by the bundled template, and **always ends with the AITourChina.com call to action** (added automatically by `make_video.py`, never remove it).

Fixed settings:
- Time zone: **Europe/Oslo**. The run starts around 1 a.m. and must finish well before 11 a.m.
- Google Drive parent folder: **"AI Tour China – Daily Videos"**, id `18i9NYkb3Gy5Y8s_7tvm0Aq6rqsNq9s7r`.
- Videos must be **≤ 2.9 MB**: the Drive connector refuses requests over ~3.1 MB of file data. `make_video.py` compresses automatically.
- Brand line on every slide: `AI Tour China · <Mon D, YYYY>`.

`SKILL` below means this skill's folder (`.claude/skills/china-tech-daily-videos` in the AI-TOUR-CHINA repo).

## Step 0: Setup (about 1 minute)

```bash
bash SKILL/scripts/setup.sh
TODAY=$(TZ=Europe/Oslo date +%F); OUT=/home/user/daily/$TODAY; mkdir -p $OUT/scripts
```
It installs `kokoro-onnx` and downloads the model from GitHub (Hugging Face is blocked here). ffmpeg and Playwright are preinstalled.

## Step 1: Avoid repeats

Search Drive for the summary docs from the last 7 days and note their topics:
`search_files` with query `'18i9NYkb3Gy5Y8s_7tvm0Aq6rqsNq9s7r' in ancestors and title contains 'China tech topics'`, then read the newest few with `read_file_content`.
Do not repeat a topic unless there is a genuinely new development; if so, say what is new in the video.

## Step 2: Research the week (target 20–40 minutes)

Use WebSearch (send several queries in the same turn). Cover the **last 7 days** only. Direct fetches of scmp.com are blocked, so rely on search results; use the `web-fetch` agent for other article pages when a result is thin.

Query set (adapt the wording, add this week's dates):
- `SCMP technology China this week`, `South China Morning Post China tech news <month> <year>`
- `China AI model launch this week`, `DeepSeek OR Qwen OR Kimi OR Doubao new model`
- `China humanoid robot news this week`, `Unitree OR UBTech OR XPeng IRON OR AgiBot news`
- `China chip semiconductor news this week Huawei SMIC export controls`
- `China EV autonomous driving news this week BYD XPeng Xiaomi NIO`
- `China drone low-altitude economy eVTOL news`, `China space launch commercial news this week`
- `China tech trending Weibo this week`, `viral China tech video X this week`, `China tech LinkedIn trending`
- Outlet sweeps: Reuters, Bloomberg, Caixin Global, Nikkei Asia, Rest of World, TechNode, Pandaily, CnEVPost, 36Kr, Global Times tech, The Information.

**Popularity signals** (score each candidate 1–5 on each, then rank):
1. Coverage breadth: number of independent outlets reporting it this week.
2. Social buzz: trending on Weibo, viral on X, YouTube or Douyin, or heavily shared on LinkedIn or Reddit.
3. Interest for the AI Tour China audience: AI, robotics, chips, EVs and autonomy, and "the future is in China" angles get a bonus.
4. Visual potential: hard numbers (specs, prices, dates, rankings) that make good charts.

**Pick 10 topics** with variety: at most 3 from any one category (AI models, chips, robotics, EVs/autonomy, drones/eVTOL, space, consumer devices, policy/trade, business/funding).
Every topic needs **at least 2 independent sources from this week**, and every number in a video must come from a source. Prefer official company pages for specs and reputable outlets for context. Label company claims as claims.
If fewer than 10 topics can be verified, make fewer videos and say so in the summary. Never invent facts to fill the quota.

Write `$OUT/research.md`: for each chosen topic, a headline, why it was chosen (signals), key facts with numbers, and source URLs.

## Step 3: Write one JSON script per video

Save as `$OUT/scripts/NN-short-slug.json` (NN = 01–10). The schema is below; see `SKILL/examples/sample_video.json` for a complete example.

Script rules:
- **Length**: 6–7 content scenes and **210–250 words of narration in total**. With scene pauses Kokoro averages about 125 words a minute, and the CTA adds about 12 seconds, so this gives about 2 minutes (tested: 247 words → 126 s, 196 words → 101 s).
- Scene 1 is a `title` scene with a hook in the narration. The story follows: what happened, the key numbers, a comparison or context, a timeline or what's next, and why it matters.
- Use a **different visual type** for consecutive scenes where possible: stats, compare, bars, timeline, bullets, quote.
- Narration is spoken English for a smart general audience. Keep sentences short, avoid jargon and expand acronyms once.
- On-screen text stays short: titles ≤ 45 characters, stat values ≤ 10 characters, bullet points ≤ 70 characters.
- Do NOT add a `cta` scene and do not mention AITourChina.com yourself. The script adds the fixed closing line automatically: "If you want to learn more about the AI and robotics scene here in China, please go to AITourChina.com."
- `sources`: short outlet names (for example `["SCMP", "Reuters", "Company website"]`), shown on the closing slide.
- Pronunciation: common acronyms, company names and many Chinese place and person names (UBTech, XPeng, BYD, SMIC, HBM, FP8, Qwen, Shenzhou, Tiangong, Li Qiang, Guangzhou, $ amounts, %) are converted automatically by the `SAY` list in `make_video.py`; add new recurring names there. For Chinese personal or product names Kokoro may mangle, add a `"speak"` field to that scene with a phonetic spelling. The caption still uses `narration`.
- Pick an `accent` color that fits the story (hex). Defaults are red `#e5242c`/`#ff6b6b`; good alternatives are blue `#3d8bff`/`#7fb0ff`, green `#19d39b`/`#6ff0c4`, orange `#ff8a2a`/`#ffb36b`, and purple `#8b5cf6`/`#b69cff`.

### JSON schema

```json
{
  "slug": "2026-12-01-03-unitree-h2x",          // file name, use the date plus the NN number
  "title": "Unitree's H2-X",                    // internal title
  "brand": "AI Tour China · Dec 1, 2026",
  "accent": "#3d8bff", "accent2": "#7fb0ff",
  "sources": ["SCMP", "Reuters"],
  "scenes": [
    {"type": "title", "kicker": "Robotics", "title": "Big headline", "subtitle": "One-line hook", "tag": "Week of Nov 24, 2026", "narration": "..."},
    {"type": "stats", "kicker": "...", "title": "...", "items": [{"value": "59.3", "unit": "kg", "label": "Weight"}], "note": "optional footnote", "narration": "..."},
    {"type": "compare", "kicker": "...", "title": "...", "columns": ["A", "B", "C"], "highlight": 0,
     "rows": [{"label": "Price", "values": ["$1", "$2", "$3"], "best": 0}], "note": "...", "narration": "..."},
    {"type": "bars", "kicker": "...", "title": "...", "items": [{"label": "X", "sub": "2025", "value": 784, "display": "784 GB/s", "dim": true}], "max": 1000, "narration": "..."},
    {"type": "timeline", "kicker": "...", "title": "...", "events": [{"date": "Q1 2026", "title": "Launch", "detail": "short"}], "narration": "..."},
    {"type": "bullets", "kicker": "...", "title": "...", "points": ["**Bold** key phrase then detail"], "narration": "..."},
    {"type": "quote", "kicker": "...", "title": "optional", "quote": "Short quote", "source": "Name, role", "narration": "..."}
  ]
}
```
Limits: stats 2–6 items; compare 2–4 columns and ≤ 6 rows; bars ≤ 5 items; timeline ≤ 5 events; bullets ≤ 4 points. `best` may be an index or a list of indexes and marks the winning cell in gold. `**bold**` works in titles, labels, points and notes. Strip the `//` comments above; real files must be valid JSON.

## Step 4: Check the layout, then render

For each script:
```bash
python3 SKILL/scripts/make_video.py $OUT/scripts/NN-slug.json $OUT --stills   # ~25 s, writes $OUT/<slug>_sheet.png
```
**Look at the sheet with the Read tool.** Fix any clipped or overlapping text, empty scenes or wrong numbers in the JSON, then re-check. Then render:
```bash
python3 SKILL/scripts/make_video.py $OUT/scripts/NN-slug.json $OUT          # ~3 min, writes $OUT/<slug>.mp4 (≤ 2.9 MB)
```
Run renders one at a time; each uses all CPU cores. Ten videos take about 30–40 minutes. Check the printed duration: aim for 105–135 s. If a video is under 95 s or over 150 s, adjust the narration and re-render.

## Step 5: Upload to Google Drive

1. Create today's subfolder in the parent folder: `create_file` with title `YYYY-MM-DD`, `contentMimeType` `application/vnd.google-apps.folder`, `parentId` `18i9NYkb3Gy5Y8s_7tvm0Aq6rqsNq9s7r`. If it already exists from an earlier attempt, reuse it.
2. Upload each video **in its own call** (the limit is ~3.1 MB of files per call):
   - `sha256sum $OUT/<slug>.mp4`
   - `create_file` with `title` "NN – <Readable title>.mp4", `parentId` set to the day folder, `contentMimeType` `video/mp4`, `disableConversionToGoogleType` true, and `base64Content` `sha256:<hash>:<absolute path>`. That is a file reference: never paste base64.
3. Create the summary doc in the day folder: `create_file` with title `YYYY-MM-DD – China tech topics`, `contentMimeType` `text/plain`, and `textContent` holding, for each video, the number and title, a 2-sentence summary, why it was picked, the Drive link of the video and the source URLs. Future runs read this doc to avoid repeats (Step 1).

If an upload is refused for size, re-run `make_video.py` with `MAX_VIDEO_BYTES=2500000` set and upload again. If Drive is unavailable, finish everything else and report clearly which files were not uploaded and where they are.

## Step 6: Final report

End with a short message: the Drive folder link, a numbered list of the 10 titles with their durations, anything that failed or was skipped, and any facts flagged as company claims or uncertain.

## Quality bar

- Accuracy beats volume. Every number on screen must be traceable to a source in `research.md`.
- Neutral, factual tone. No speculation presented as fact, no political commentary beyond what sources report.
- The AITourChina.com closing scene must be present in every video (it is appended automatically, so verify it in the sheet).
