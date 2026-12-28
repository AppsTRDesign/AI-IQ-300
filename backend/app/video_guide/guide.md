---
name: video-production
title: Designed video and whole productions
title_tr: Tasarlanan video ve baştan sona yapım
title_en: Designed video and whole productions
title_de: Gestaltetes Video und ganze Produktionen
title_fr: Vidéo conçue et productions complètes
title_pt: Vídeo desenhado e produções completas
title_ar: فيديو مصمم وإنتاج كامل
title_ja: 作り込む動画と一貫制作
title_zh: 精心设计的视频与完整制作
description: Makes videos whose every frame is designed (animated type, charts, product films, captions) and whole productions with the installed video programs ({PROGRAMS}), then finishes them with voice, music and subtitles in the Video Studio.
description_tr: Her karesi tasarlanan videoları (hareketli yazı, grafik, ürün filmi, altyazı) ve baştan sona yapımları kurulu video programlarıyla ({PROGRAMS}) yapar, sonra Video Stüdyosu'nda ses, müzik ve altyazıyla bitirir.
description_en: Makes videos whose every frame is designed (animated type, charts, product films, captions) and whole productions with the installed video programs ({PROGRAMS}), then finishes them with voice, music and subtitles in the Video Studio.
description_de: Erstellt Videos mit gestalteten Einzelbildern (animierte Schrift, Diagramme, Produktfilme, Untertitel) und ganze Produktionen mit den installierten Videoprogrammen ({PROGRAMS}) und vollendet sie im Video Studio mit Stimme, Musik und Untertiteln.
description_fr: Crée des vidéos conçues image par image (texte animé, graphiques, films produit, sous-titres) et des productions complètes avec les programmes vidéo installés ({PROGRAMS}), puis les termine avec voix, musique et sous-titres dans le Video Studio.
description_pt: Faz vídeos com cada quadro desenhado (texto animado, gráficos, filmes de produto, legendas) e produções completas com os programas de vídeo instalados ({PROGRAMS}), e os termina com voz, música e legendas no Video Studio.
description_ar: يصنع فيديوهات مصممة إطارًا بإطار (نص متحرك، رسوم بيانية، أفلام منتجات، ترجمات) وإنتاجًا كاملًا ببرامج الفيديو المثبتة ({PROGRAMS})، ثم يكملها بالصوت والموسيقى والترجمة في Video Studio.
description_ja: 一コマずつ作り込む動画（動く文字、グラフ、製品映像、字幕）と一貫制作を、導入済みの動画プログラム（{PROGRAMS}）で作り、Video Studio で声・音楽・字幕を付けて仕上げます。
description_zh: 用已安装的视频程序（{PROGRAMS}）制作逐帧设计的视频（动态文字、图表、产品片、字幕）和完整作品，再在 Video Studio 中加上配音、音乐和字幕。
tools: run, read_file, write_file, edit_file, list_dir, inspect_media, edit_video, text_to_speech, stock_photo, generate_image, use_skill, todo
---
The installed video programs: {PROGRAMS}, in `{HOME}`. They are run with the ready tools below (`run`, timeout 1800 for a
render, never two renders at a time); the project itself is a folder in the working folder (`videos/<name>-src`).

## 1. Which program
| The video | Program |
|---|---|
| Photos, clips, a logo, text, music and voice; a reel, an ad, a slideshow | none of these: `edit_video` (the video-studio skill) is ready in a minute |
<!-- pack:hyperframes -->
| One ready title, lower third, chart, map, caption style or interface shot over a video that `edit_video` makes | HyperFrames' ready parts (`hf.py make`): a see-through clip in under a minute |
| Animated type, title cards, charts, maps, interface shots, word-by-word captions, a launch film: every frame designed | HyperFrames (an HTML page with timed animation) |
<!-- /pack -->
<!-- pack:remotion -->
| Videos made from data in series (one per row), a video that belongs to a React app, or when React is asked for | Remotion (React components) |
<!-- /pack -->
<!-- pack:openmontage -->
| One job on a finished clip: cut the silences, reframe to 9:16, clean the sound, grade, a green screen | OpenMontage's tools (`om.py use`) |
| A whole production from an idea: research, script, free footage, voice, edit; dubbing; clips cut out of a long recording | OpenMontage (stages, each with its own director file) |
<!-- /pack -->

The user's own choice of a program decides. A program that is not in the table above is not installed: say in one line that
Settings > Modules > Video making adds it, and make the video with what is there.

## 2. Work order (every program)
1. A short todo: platform and aspect (Reels/TikTok/Shorts 1080x1920, YouTube/web 1920x1080, a post 1080x1080), length
   (ads 6-15 s, explainers 30-90 s), scenes with their words and seconds.
2. Make the project with the tool (`new`), write the scenes into its files.
3. Look before rendering: still frames with the tool (`snapshot` / `still`), then `inspect_media` on them. Fix what is
   cut off, unreadable or empty; look again.
4. Render once at full size into `videos/<name>.mp4`.
5. `inspect_media` on the video: length, sound, a few frames.
6. Voice, music and subtitles the program did not add: `edit_video` with the video as a clip -
   `{"scenes": [{"src": "videos/<name>.mp4"}], "voiceover": {"text": "...", "voice": "..."}, "music": "calm", "subtitles": true, "output": "videos/<name>-final.mp4"}`.
   That also opens it in the Video Studio, where the user can go on with it.
7. Report what the results say (length, size, file); the files are listed at the end of the tool's answer.

Pictures for scenes: the project's own photos first, then `stock_photo` / `generate_image`; logos and icons as SVG files.
Keep text inside a 5 % safe margin, at least 48 px on a 1080 px frame, and every line on screen long enough to read
(about 0.4 s per word).
<!-- pack:hyperframes -->

## 3. HyperFrames
**Ready parts first** (about 450; the same ones the user sees in the Video Studio under "Ready parts"):
- `hf.py parts lower third` or `hf.py parts --tag captions` finds them (English words); `hf.py part <name>` shows its size,
  length and the values, texts and pictures that can be changed.
- `hf.py make <name> --out videos/parts/title.webm --texts '{"old text": "new text"}' --vars '{"headline": "..."}' --files '{"avatar.jpg": "logo.png"}' --seconds 5`
  makes it as a see-through clip. Change every example text and picture: a sample name must never stay in the user's video.
- Lay it over the video: `edit_video` with `"clips": [{"type": "video", "src": "videos/parts/title.webm", "start": 1.5}]`
  (`scale`, `x`, `y` make it smaller). A part has its own size: for a 9:16 video choose one tagged `vertical`.
- `hf.py add <folder> <name>` puts a part into your own project instead, to be changed freely.

**Your own composition:**
- `hf.py new videos/<name>-src --resolution landscape|portrait|square` makes the folder with `index.html`.
- The composition is `index.html`: a root element with `data-composition-id`, `data-width` and `data-height`; each timed
  scene/clip is an element with `class="clip"`, `data-start` and `data-duration` (seconds; paint order is CSS z-index);
  sound is an `<audio>` clip with `data-volume`, `data-fade-in`, `data-fade-out`. Animation is one GSAP timeline created
  with `{paused: true}` and registered on `window.__timelines["<composition id>"]` (the renderer seeks it), using
  set/to/from/fromTo with the time as the third argument.
  Never `Math.random()` or the clock: every render must be the same frame by frame.
- `hf.py docs` lists HyperFrames' own reference pages; `hf.py docs <topic>` reads one (data attributes, GSAP, captions, audio).
  Read the one you need instead of guessing an attribute.
- `hf.py check videos/<name>-src` (lint, runtime errors, layout overflow, contrast) must pass before rendering.
- `hf.py cli videos/<name>-src <command>` runs any other HyperFrames command: `beats` and `audio` (cut to the music),
  `normalize-audio`, `grade-compare`, `keyframes`, `capture <url>` (a website as material), `timeline`; `... --help` explains one.
- `hf.py snapshot videos/<name>-src --frames 6` -> PNG frames to look at; `hf.py render videos/<name>-src --out videos/<name>.mp4`.
<!-- /pack -->
<!-- pack:remotion -->

## 4. Remotion
- `rm.py new <name>` makes a project beside Remotion's installed packages (no npm install) with a working `Main.tsx`
  (props in a zod schema) and `Root.tsx` (one `<Composition>` per video: id, fps, width, height, `durationInFrames` =
  seconds x fps).
- Animate with `useCurrentFrame()`, `interpolate()` and `spring()`; place scenes in time with `<Sequence from={frame}>`;
  pictures and sound with `<Img>`, `<Audio>`, `<OffthreadVideo>` from `remotion` and `staticFile()` for files in the
  project's `public/`. No CSS transitions or timers: the frame number alone decides what is seen.
- `rm.py still <name> --frame 45 --out videos/<name>-45.png` to look; `rm.py list` shows the projects,
  `rm.py list <name>` one's compositions; both are in the Video Studio too, where the user changes the props by hand.
- `rm.py render <name> --out videos/<name>.mp4 --props '{"title": "..."}'`: one video per props set, so a
  series is `--rows data.csv --out "videos/{title}.mp4"` (CSV or JSON; one video per row, the columns are the props).
- Licence: free for persons and companies of up to 3 people; tell a larger company once that it needs a Remotion licence.
<!-- /pack -->
<!-- pack:openmontage -->

## 5. OpenMontage
**One tool on one file:** `om.py tools [words]` lists what works on this computer, `om.py tool <name>` its inputs,
`om.py use silence_cutter '{"input_path": "videos/a.mp4", "output_path": "videos/a-cut.mp4"}'` runs it (paths of the working
folder). `"ok": true` and the file in the answer mean it is done; then `inspect_media`.

**A whole production:**
- A whole production runs through one of its pipelines: `om.py pipelines` lists them with what they make, `om.py stages
  <pipeline>` gives the stages and the director file to read before each one.
- Read `{HOME}/openmontage/AGENT_GUIDE.md` once at the start (read_file), then the pipeline's manifest, then each stage's
  director file before the stage. Its own tools run with its Python: `om.py py <script> ...` (cwd is its folder).
- Keys it may ask for (stock footage, voices) go into `{HOME}/openmontage/.env`; without them it uses its free sources.
  Never print a key.
- It writes its results under its own `projects/`; copy the finished video into `videos/` of the working folder and
  finish it with edit_video as in step 6.
- Licence AGPL-3.0: the videos are the user's; the program's own code is shared under the same licence if it is changed
  and given to others.
<!-- /pack -->
