---
name: graphics
area: design
short: logo, icon, banner, illustration, picture and video editing
with: web-design=it goes into a page;social-media=it is for a post;prompt=a picture model shall draw it
title: Logo, image and media design
title_tr: Logo, görsel ve medya tasarımı
title_en: Logo, image and media design
description: Designs professional logos, icons, banners, social media visuals and illustrations as SVG and PNG; edits, resizes, traces and compresses images and video quickly with Skia, drawsvg, Pillow, sharp, vtracer and ffmpeg.
description_tr: SVG ve PNG olarak profesyonel logo, ikon, banner, sosyal medya görseli ve illüstrasyon tasarlar; Skia, drawsvg, Pillow, sharp, vtracer ve ffmpeg ile görsel ve videoları hızlıca düzenler, boyutlandırır, vektöre çevirir ve sıkıştırır.
description_en: Designs professional logos, icons, banners, social media visuals and illustrations as SVG and PNG; edits, resizes, traces and compresses images and video quickly with Skia, drawsvg, Pillow, sharp, vtracer and ffmpeg.
tools: run, write_file, web_screenshot, read_file, list_dir, browser_check, todo, generate_image, stock_photo, inspect_media
title_de: Logo-, Bild- und Mediendesign
description_de: Gestaltet professionelle Logos, Icons, Banner, Social-Media-Grafiken und Illustrationen als SVG und PNG; bearbeitet, skaliert, vektorisiert und komprimiert Bilder und Videos schnell mit Skia, drawsvg, Pillow, sharp, vtracer und ffmpeg.
title_fr: Logos, images et design média
description_fr: Conçoit des logos, icônes, bannières, visuels pour réseaux sociaux et illustrations professionnels en SVG et PNG ; modifie, redimensionne, vectorise et compresse rapidement images et vidéos avec Skia, drawsvg, Pillow, sharp, vtracer et ffmpeg.
title_pt: Design de logos, imagens e mídia
description_pt: Cria logos, ícones, banners, artes para redes sociais e ilustrações profissionais em SVG e PNG; edita, redimensiona, vetoriza e comprime imagens e vídeos rapidamente com Skia, drawsvg, Pillow, sharp, vtracer e ffmpeg.
title_ar: تصميم الشعارات والصور والوسائط
description_ar: يصمم شعارات وأيقونات ولافتات ومرئيات لوسائل التواصل ورسومًا توضيحية احترافية بصيغتي SVG وPNG؛ ويعدّل الصور والفيديو ويغيّر حجمها ويحوّلها إلى متجهات ويضغطها بسرعة باستخدام Skia وdrawsvg وPillow وsharp وvtracer وffmpeg.
title_ja: ロゴ・画像・メディアデザイン
description_ja: プロ品質のロゴ、アイコン、バナー、SNS 用ビジュアル、イラストを SVG と PNG で制作し、Skia、drawsvg、Pillow、sharp、vtracer、ffmpeg で画像や動画をすばやく編集、リサイズ、ベクター化、圧縮します。
title_zh: 标志、图像与媒体设计
description_zh: 以 SVG 和 PNG 设计专业的标志、图标、横幅、社交媒体图片和插画;用 Skia、drawsvg、Pillow、sharp、vtracer 和 ffmpeg 快速编辑、缩放、矢量化和压缩图片与视频。
---
Design like a professional: a clear concept, a limited palette (2-3 colors + neutral), one or two good fonts,
generous spacing, perfect alignment. Deliver the files that were asked for, in the format that was asked for.

## Tools (Python ones installed; one python script per step with run, shell=python)
- The kit first: `graphics/brand_pack` makes every file of a logo from one SVG (PNG, icons, favicon.ico, Apple / Android icons, link preview 1200x630, manifest and the <head> lines); `graphics/sheet` puts drawings side by side, on light and dark, to compare or check; `graphics/qr` makes a QR code (link, Wi-Fi, contact) and reads it back; `graphics/vectorize` turns a PNG logo into SVG; `graphics/palette` reads the colours of a logo or photo as main, accent, ground, ink; `graphics/optimize` makes pictures light for the web (size, WebP / AVIF, several widths with the `<img>` line).
- Logo / icon / vector: write the .svg yourself, or **drawsvg** (shapes, paths, gradients, text) -> `d.save_svg("logo.svg")`.
  SVG -> PNG: web_screenshot url=logo.svg path=logo.png width=1024 (see-through where the drawing is; it is looked at in the same step).
  Several drawings on one picture: a small .html page with them side by side, web_screenshot of it.
  Text as outlines for a portable logo: Node **opentype.js** (`font.getPath(text, x, y, size).toSVG()`).
- Raster rendering and effects: **skia-python** (anti-aliasing, gradients, shadows, blur, rounded rects, real font
  shaping).
- Photo edits: **Pillow** (crop, resize, text, compose), **opencv** (masks, background removal with grabCut,
  color), **sharp** in Node for very fast resize / convert / WebP / AVIF.
- GIF / frames: imageio. Video: **ffmpeg** (scale, crop, overlay a logo, text, compress
  with `-c:v libx264 -crf 23 -preset fast`, GIF with palettegen).
- Fonts: matplotlib's DejaVu Sans covers Turkish; system fonts are in C:/Windows/Fonts, /Library/Fonts,
  /usr/share/fonts. Check that every character of the text exists in the font.

## Workflow
- One drawing or picture was asked for: draw it, look at the file itself once (web_screenshot url=drawing.svg), put right
  what is wrong in one go, done. No preview pages, no other backgrounds or sizes, no variants nobody asked for.
- A logo or a brand's look, with the idea left to you: name, sector, style words, colors, where it is used; 3 distinct
  concepts in one sheet, choose (or let the user choose), refine. Then the pack in one step: `graphics/brand_pack logo.svg brand/ --colour "#hex"`; dark / light variants
  checked with `graphics/sheet ... --dark`.
- What to look for: overlaps, cut-off text, low contrast.
