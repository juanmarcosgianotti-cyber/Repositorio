# Automated video run (Mon/Wed/Fri) — runbook

One run = one design from `videos/cola.json` → EN + ES shorts → QA → Instagram scheduled → files and captions to the user.
Pipeline code: `.claude/skills/stl-explainer-video/gen/` (see SKILL.md, "Automatic pipeline").

## Hard rules
- **Instagram only through Composio account `instagram_jube-fives`** (IG user 29808461648779788). Never any other Instagram connection.
- **Never commit STL/3MF files or Cults photos**: the repo is public and the STLs are paid. `videos/recetas/.gitignore` blocks them; re-download each run.
- Numbers on screen and in VO come only from the STL (pieces, mm, layers) or from the listing text. No invented print times, grams or dB.
- Real footage only if it is clearly the owner's own print/photo. Cults GIFs can be promo videos of commercial products: if in doubt, render only.
- If QA fails and you cannot fix it, **do not publish**; tell the user what failed.
- Work on branch `ccr-e7127af4-cbu40j`; never push to main.

## Steps
1. `git pull`; `bash .claude/skills/stl-explainer-video/gen/setup.sh` (venv at `~/.hip/venv`, ~5 min first time).
   `export WORK_DIR=~/.hip/work/<slug>`.
2. Next design = first `"pendiente"` in `videos/cola.json` (skip `"en espera"`). Set it to `"en producción"`.
3. Files: Composio `CULTS_GRAPH_QL_POST` (account `cults_unput-carol`):
   `{ creation(slug: "<slug>") { name description blueprints { fileName fileUrl } illustrations { imageUrl } } }`.
   The `fileUrl`s are signed; `curl -L` them straight from the container into `videos/recetas/<slug>/` (gitignored).
   Images (images.cults3d.com / videos.cults3d.com) go to `videos/recetas/<slug>/img/`.
4. Look before writing: contact sheet of the photos/GIF frames; STL bbox, part count, overhang area per orientation
   (see the analysis snippet in SKILL.md). Decide `print_rot` (largest flat face down, least overhang) and `hero_rot`.
5. Write `videos/recetas/<slug>/recipe.json` (copy the cutter's as a template) and, when a use-shot adds the "wow",
   `use.py` with `build_use(ctx)` (+ optional `build_hero(ctx, parts)` for label anchors). Script rules: see
   `videos/viralidad_y_automatizacion.md` §3 (send-to-someone reason, 10–13 s, hook on frame 0, payoff before 6 s, loop, question).
6. Preview: `gscene.py recipe.json --shot <s> --frames a,b,c --samples 8 --pct 30 --out $WORK_DIR/prev` for every shot; look at a sheet; fix.
7. `gvoice.py recipe.json en` and `es` → check `mismatches 0` and the heard text.
8. Final: `render_all.sh <recipe dir> $WORK_DIR` (~50 min; run in background), then `gaudio.py` and `gcompose.py` for en and es
   (`--check` first on a few frames), then `qa.py` for both. Look at `qa_sheet_<lang>.jpg`.
9. Publish staging: copy both mp4 to `tmp_publish/`, commit + push; in the Composio workbench download
   `https://raw.githubusercontent.com/juanmarcosgianotti-cyber/Repositorio/<commit>/tmp_publish/<file>` and `upload_local_file` → s3key.
10. Schedule with `send_later` (into this session): EN the same day 20:00 UTC, ES the next day 23:00 UTC (alternate 20:00/23:00 for the EN slot
    per aprendizajes.md). Each message: `INSTAGRAM_POST_IG_USER_MEDIA` (media_type REELS, share_to_feed true, thumb_offset ms of a frame with
    the hook, video_file {name, mimetype video/mp4, s3key}, caption) then `INSTAGRAM_POST_IG_USER_MEDIA_PUBLISH` (max_wait_seconds 180),
    fallback raw URL, then measure the previous posts and update `videos/aprendizajes.md`.
10b. TikTok + YouTube Shorts through **Metricool** (Composio toolkit `metricool_mcp`, brand/blogId `8646730`, timezone
    `America/Argentina/Buenos_Aires`): same day and hour as each Instagram post (20:00 UTC = 17:00 ART, 23:00 UTC = 20:00 ART).
    `METRICOOL_MCP_CREATE_SCHEDULED_POST`, **one post per network** (tailored text), `media` = the commit-pinned raw GitHub URL of the mp4.
    Metricool copies the file to static.metricool.com when scheduling, so `tmp_publish/` copies are no longer needed by Metricool afterwards.
    - TikTok: `providers [{"network":"tiktok"}]`, `text` = full caption (search HowItPrints, not "link in bio"),
      `tiktokData {title: <hook line> (required by Metricool, not shown; TikTok shows `text` as the caption, verified 7/12), privacyOption PUBLIC_TO_EVERYONE, commercialContentOwnBrand true, isAigc true, autoAddMusic false}`.
    - YouTube: `providers [{"network":"youtube"}]`, `text` = description, `youtubeData {title, type "short", privacy "public",
      tags, category HOWTO_STYLE, madeForKids false, isAiGeneratedContent true}`.
    - Do not send `videoThumbnailUrl`/`videoCoverMilliseconds` (rejected on unverified YouTube channels).
    - Never post Instagram through Metricool: Instagram stays on Composio `instagram_jube-fives`.
    - Verify the next day: `METRICOOL_MCP_GET_SCHEDULED_POSTS` (extendedRange true) and `YOUTUBE_LIST_CHANNEL_VIDEOS mine=true` (no "Deleted video").
11. Send the user both mp4 (SendUserFile) and say, in Spanish, what is scheduled where and when. No manual-upload reminders.
11b. Cults listing: build a square GIF (use shot + hero turntable, ~460 px, <6 MB, shared palette) and add it with
    `createIllustration(creationId: <identifier>, imageUrl: <raw GitHub URL>, position: 2)` (Composio `CULTS_GRAPH_QL_POST`, account `cults_unput-carol`).
    Never replace or delete the owner's images without asking. Cults copies the file, so the staged GIF can be deleted right after.
12. Update `cola.json` (status `"programado"` + dates), commit + push. Delete the `tmp_publish/` files after both posts are live.

## Captions (template)
EN: `<hook question> <emoji>` / one line of how it works / `<comment question> 👇` / `STL file on Cults3D → link in bio` /
`3D render · AI voice` / 5 hashtags (`#3dprinting #3dprinted` + 3 topical).
ES: same in Spanish (`Archivo STL en Cults3D → link en la bio`, `Render 3D · voz IA`, `#impresion3d #impresora3d` + 3).
YouTube: title = hook + emoji + `#3dprinting`; description says "search HowItPrints on Cults3D" (links in Shorts aren't clickable).
