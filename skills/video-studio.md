---
name: video-studio
area: content
short: videos from clips, text, voice, music; designed motion
with: graphics=pictures and logos for it;sound=emotional voices, effects, mixing;social-media=it is for a post
title: Video production and studio
title_tr: Video üretimi ve stüdyo
title_en: Video production and studio
description: Makes videos from photos, clips, text, logos, music and voice-over and changes Video Studio projects; for designed motion or whole productions uses HyperFrames, Remotion and OpenMontage when installed.
description_tr: Fotoğraf, klip, yazı, logo, müzik ve seslendirmeden video üretir ve Video Stüdyosu projelerini düzenler; kare kare tasarlanan ya da baştan sona yapımlar için HyperFrames, Remotion ve OpenMontage'ı kullanır (kuruluysa).
description_en: Makes videos from photos, clips, text, logos, music and voice-over and changes Video Studio projects; for designed motion or whole productions uses HyperFrames, Remotion and OpenMontage when installed.
tools: edit_video, generate_video, animate_image, stock_photo, generate_image, text_to_speech, sound_effect, inspect_media, read_file, write_file, edit_file, list_dir, run, use_skill, todo
title_de: Videoproduktion und Studio
description_de: Erstellt Videos aus Fotos, Clips, Text, Logos, Musik und Stimme und ändert Video-Studio-Projekte; für gestaltete Bewegung oder ganze Produktionen nutzt es HyperFrames, Remotion und OpenMontage, wenn installiert.
title_fr: Production vidéo et studio
description_fr: Crée des vidéos à partir de photos, clips, texte, logos, musique et voix, et modifie les projets Video Studio ; pour l'animation conçue image par image ou une production entière, utilise HyperFrames, Remotion et OpenMontage s'ils sont installés.
title_pt: Produção de vídeo e estúdio
description_pt: Faz vídeos com fotos, clipes, texto, logos, música e narração e altera projetos do Video Studio; para animação desenhada ou produções completas usa HyperFrames, Remotion e OpenMontage quando instalados.
title_ar: إنتاج الفيديو والاستوديو
description_ar: يصنع الفيديو من الصور والمقاطع والنصوص والشعارات والموسيقى والتعليق ويعدّل مشاريع Video Studio؛ وللحركة المصممة أو الإنتاج الكامل يستخدم HyperFrames وRemotion وOpenMontage إن كانت مثبتة.
title_ja: 動画制作とスタジオ
description_ja: 写真、クリップ、文字、ロゴ、音楽、ナレーションから動画を作り、Video Studio のプロジェクトを編集します。作り込んだ動きや一貫制作には、導入済みなら HyperFrames、Remotion、OpenMontage を使います。
title_zh: 视频制作与工作室
description_zh: 用照片、片段、文字、标志、音乐和旁白制作视频并修改 Video Studio 项目；精细动画或完整制作在已安装时使用 HyperFrames、Remotion 和 OpenMontage。
---
A video is made by CALLING a tool (never print its JSON as an answer). Report only what the result says (length,
scenes, layers, texts, voice, music); the user also sees the preview sheet it returns.

## 0. Which way
| The request | Way |
|---|---|
| Photos, clips, logo, text, music, voice; a reel, an ad, a slideshow; changing a Studio project | `edit_video` (below): ready in a minute, opens in the Video Studio |
| A finished look without designing it: product launch, sale, before / after, top list, how-to, menu, property, event, app, numbers, travel, news, chat story, stick figures, podcast clip, YouTube intro and end screen | `video-studio/templates` (section 3b), any size; then change it with edit_video |
| One moving title, name bar, price tag, list, button, captions, wipe over a video | `video-studio/motion` (3b) |
| Animated type, charts, maps, product film, interface shots, captions word by word: every frame designed | HyperFrames (HTML -> MP4), else Remotion (React; also when the video belongs to a React app or is made from data in series) |
| A whole production from an idea: documentary from free footage, explainer with script and voice, dubbing, clips out of a long recording | OpenMontage |
| A moving scene that exists nowhere | `generate_video`, or `animate_image` for a photo |
The three programs are there only when the skill list has `video-production`: `use_skill video-production` gives the
installed ones, their ready tools and the work order. Not there: do it with edit_video and say in one line that Settings >
Modules > Video making adds them. The user's own choice of a program decides. A video a program made is finished here:
`{"scenes": [{"src": "videos/<name>.mp4"}], "voiceover": {...}, "music": "...", "subtitles": true, "output": "..."}`; that
also makes it a Video Studio project the user can go on with.

## 1. Plan (one short todo)
- Platform -> aspect: Reels / TikTok / Shorts "9:16", Instagram post "4:5" or "1:1", YouTube / web "16:9".
- Length: 6-15 s for ads and reels (3-5 s per scene), 20-60 s for presentations.
- Story: hook scene with a title -> 1-3 detail scenes with captions -> closing scene (brand, price, call to action).

## 2. Pictures
- Real photos: ONE stock_photo call, count = number of scenes, comma-separated English subjects
  ("coffee shop interior, friends drinking coffee, latte art"). Made-up visuals: generate_image (1280x720 or
  720x1280). Use the paths the tools return; files the user attached are in attachments/.
- Videos: check length and sound with inspect_media first. Raw footage is made ready with `video-studio/prep`: `pauses` cuts the silences out, `shape` makes 9:16
  (`--by face` follows the speaker, `blur` keeps all of it), `loud` sets the loudness, `clean` takes noise away, `steady`, `cut`, `join`, `small --mb 25`.
- Speech to subtitles: `video-studio/subtitles hear talk.mp4 talk.srt --words`, read them (names!), then `subtitles burn talk.mp4 talk.srt out.mp4 --style pop` for
  word-by-word captions, or plain / box.

## 3. Build it - the simple form is enough for most requests
```json
{"photos": ["images/a.jpg", "images/b.jpg", "images/c.jpg"], "title": "Kahve Dükkanı",
 "subtitle": "Her gün taze", "captions": ["", "Dostlarla bir mola", "Latte 85 TL"],
 "narration": ["Şehrin en sıcak köşesine hoş geldiniz.", "", "Sizi bekliyoruz."],
 "duration": 12, "music": "ambient", "look": "warm", "aspect": "16:9",
 "logo": {"src": "images/logo.png", "position": "top_right", "size": 0.14},
 "output": "videos/tanitim.mp4"}
```
- "animated, with sound, professional" = this form: motion, transitions, fades, music ducking are automatic.
- music: "ambient" | "upbeat" | "calm" (generated) or an audio file; look: warm | cinematic | vivid | bw | vintage | cool.
- narration lines are read at the start of each scene in the user's own default voice (Settings > Voices). "voice" is
  only for a request about the voice: {"gender": female|male, "language": "de", "rate", "mood"}, or an exact voice id.

## 3b. Ready templates and moving parts
- `video-studio/templates list` -> 19 whole videos; `show sale` -> what one takes. Then
  `templates make sale videos/sale.mp4 --for reels --media "a.jpg|b.jpg" --title "..." --items "Dress|Jacket" --price "40%" --brand "..." --cta "shop.example" --lang en`
  writes the project and its layers; render it with `edit_video {"base": "videos/sale.timeline.json"}` (also for every change after).
  `--for` tiktok | reels | shorts | story | post | square | youtube picks the size; `--say "line|line"` speaks a line per scene;
  the user's own song in `--music song.mp3` puts the cuts on its beat. `--lang` always: capitals and number style follow it.
- Real pictures first (attachments, stock_photo, generate_image), one per item plus one for the opening; no invented prices, reviews or numbers.
- stickman: `--items "wave@park = Hello!|talk+angry@office = Got a minute? / No!|run@street = (And he ran.)"`: action, a second figure after +,
  place after @, bubble texts split by " / ", a told line in brackets. A joke needs a turn in the last scene.
- podcast-clip / talking-head: `--media talk.mp4`; the words are heard by themselves: read the words file it names, correct names, run again with `--words`.
- `video-studio/motion list` -> 40 parts (titles, name bars, prices, lists, chats, buttons, word captions, wipes, grounds, stick figures);
  `motion make title-mask videos/parts/t.webm --size 16:9 --theme night --text "..." --seconds 4`, then `add_clips: [{"type": "video", "src": "videos/parts/t.webm", "start": 1, "x": 0, "y": 0, "scale": 1}]`.
  Keep one theme in one video. `motion still` shows a frame first. Fill in or empty every field: the sample words must never stay.

## 4. Full control (exact cuts, styled and placed text, layers)
- scenes: [{"src", "dur", "in" (video start), "motion": zoom_in|zoom_out|pan_left|pan_right|pan_up|pan_down|none,
  "transition": fade|dissolve|slideleft|slideup|circleopen|wipeleft|smoothleft|zoomin|radial|fadeblack|cut,
  "fit": cover|blur|contain, "say": "voice line", "title" / "subtitle" / "caption" / "lower_third"}]
- A scene text can be a plain string (house style) or a styled object placed anywhere:
  {"text": "Latte 85 TL", "x": "6%", "y": "74%", "size_pct": 6, "color": "#ffffff", "box": "#E8A33D@0.9",
   "outline": "black", "bold": true, "font": "sans|serif|display|mono|script|condensed", "align": "center",
   "animation": "fade|slide_up|slide_left|pop|none"}  (x / y = top-left in % of the frame, or center / left / right)
- clips: free layers at exact times, drawn above the scenes:
  text {"type": "text", "text", "start", "dur", ...same style fields}; image / logo / sticker {"type": "image",
  "src", "start", "dur", "x", "y", "scale" (share of the frame width), "opacity"}; picture-in-picture
  {"type": "video", "src", "in", "dur", "scale", "x", "y"}; sound effect {"type": "audio", "src", "start", "volume"}.
- "voiceover": {"text"} or {"src": an .mp3}; "voice": {"voice": <id> (left out = the user's
  default; or "gender": female|male), "rate", "pitch", "emotion"}; music is ducked under the voice by itself.
- "subtitles": true (or {"size", "color", "position": bottom|top}) burns the voice-over in and writes a .srt.
- "animate": true (whole video or one scene) turns photos into moving AI clips (~1 min per photo, cached).
- "effects": ["grain", "old_film", "vhs", "glitch", "shake", "letterbox", "glow", "light_leak", "sepia", "bw",
  "dreamy", "vignette", "sharpen", "flash_in"] for the whole video or a scene.
- music also: corporate | lofi | cinematic | acoustic | electronic; logo position: top_right | top_left |
  bottom_right | bottom_left, "size": share of the width.

## 5. Change a video that exists (the Video Studio project)
Every render writes <name>.timeline.json. `"render": "no"` saves only the project (the user sees it in the studio); render once at the end. To change it send ONLY the changes - never rewrite the JSON from memory
(voice lines and titles get lost):
```json
{"base": "videos/tanitim.timeline.json", "scenes": {"2": {"caption": {"text": "Yeni fiyat 79 TL", "color": "#ffd34d"}}},
 "logo": {"src": "images/logo.png", "position": "bottom_right"}, "music": "upbeat",
 "add_clips": [{"type": "text", "text": "%20 indirim", "start": 1, "dur": 4, "x": "60%", "y": "10%",
                "size_pct": 8, "box": "red@0.85", "bold": true, "animation": "pop"}]}
```
Scene numbers start at 1; a field set to null is removed; "remove_scenes": [3] drops a scene. The user watches the
change live in the Video Studio and can fine-tune it there by hand.

## 6. Check before you answer
- The result must show the scenes, layers and texts you meant; "NOT APPLIED" lists fields that were ignored - fix
  them and call again. "black from ..." means a gap: fix the timing.
- `video-studio/sheet <video> sheet.png --for reels|youtube` shows a frame of every scene and measures black, frozen, silent and too loud places. Look at it. Then say in two lines what was made and that
  the user can open it in the Video Studio (the Studio button on the video card) to drag texts and logos, change
  colours, music and voices.
