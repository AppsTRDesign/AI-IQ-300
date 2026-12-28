---
name: sound
area: content
short: voices with emotion, sound effects, voice characters, mixing
with: video-studio=it goes into a video;social-media=it is for a post;marketing=an ad's words
title: Voice, emotion and sound effects
title_tr: Ses, duygu ve ses efekti
title_en: Voice, emotion and sound effects
description: Voice-overs and dialogs with real emotion on every cloud and local voice, sound effects, voice characters (telephone, robot, monster), cleaning recordings, mixing voice with music and effects.
description_tr: Bulut ve yerel her sesle duygulu seslendirme ve diyalog, ses efektleri, ses karakterleri (telefon, robot, canavar), kayıt temizleme, sesi müzik ve efektle karıştırma.
description_en: Voice-overs and dialogs with real emotion on every cloud and local voice, sound effects, voice characters (telephone, robot, monster), cleaning recordings, mixing voice with music and effects.
tools: text_to_speech, sound_effect, speech_to_text, edit_video, inspect_media, read_file, write_file, list_dir, run, use_skill, todo
title_de: Stimme, Gefühl und Soundeffekte
description_de: Sprachaufnahmen und Dialoge mit echtem Gefühl in jeder Cloud- und lokalen Stimme, Soundeffekte, Stimmcharaktere (Telefon, Roboter, Monster), Aufnahmen säubern, Stimme mit Musik und Effekten mischen.
title_fr: Voix, émotion et effets sonores
description_fr: Voix off et dialogues avec une vraie émotion sur toutes les voix cloud et locales, effets sonores, personnages vocaux (téléphone, robot, monstre), nettoyage d'enregistrements, mixage voix, musique et effets.
title_pt: Voz, emoção e efeitos sonoros
description_pt: Narrações e diálogos com emoção real em todas as vozes de nuvem e locais, efeitos sonoros, personagens de voz (telefone, robô, monstro), limpeza de gravações, mixagem de voz com música e efeitos.
title_ar: الصوت والعاطفة والمؤثرات
description_ar: تعليق صوتي وحوارات بعاطفة حقيقية على كل الأصوات السحابية والمحلية، ومؤثرات صوتية، وشخصيات صوتية (هاتف، روبوت، وحش)، وتنظيف التسجيلات، ومزج الصوت مع الموسيقى والمؤثرات.
title_ja: 声・感情・効果音
description_ja: クラウドとローカルのすべての声で感情のこもったナレーションや会話を作り、効果音、声のキャラクター（電話、ロボット、怪物）、録音のノイズ除去、声と音楽・効果音のミックスを行います。
title_zh: 声音、情感与音效
description_zh: 用所有云端和本地声音制作富有情感的旁白与对话，提供音效、声音角色（电话、机器人、怪兽）、录音降噪，以及人声与音乐、音效的混音。
---
Make the sound by CALLING a tool, then say what came out: file, length, voice, mood. For a video, the finished sound goes in with edit_video.

## 1. Which way
| The request | Way |
|---|---|
| A text read aloud, a voice-over, a dialog | `text_to_speech` (section 2) |
| One sound: whoosh, applause, rain, "a cat on a piano" | `sound_effect` |
| Several effects on a video or recording at their seconds | `sound/effects put` |
| A voice as telephone, robot, monster, cave, whisper | text_to_speech `effect`, or `sound/voice` for a finished file or a part of it |
| Voice + music + effects as one track: podcast, ad, story | `sound/mix` |
| A noisy, uneven recording | `sound/clean` |
| Is the text ready to be read, how long is it | `sound/script` |

## 2. Emotion: what the user's voices can do (always)
{VOICES}

- `mood` is for the whole reading, `emotion` 0-1 how strong; a cue in brackets at the BEGINNING of a sentence is for that sentence:
  `[excited] We did it! [sighs] But it was not easy. [whispers] Nobody knows yet.` Cues are always English, whatever language is read.
- Voices that act tags (ElevenLabs v3 and later) take any short stage direction: `[laughs]`, `[chuckles]`, `[sighs]`, `[whispers]`, `[shouting]`, `[crying]`,
  `[sarcastic]`, `[curious]`, `[nervously]`, `[pause]`, and may take them inside a sentence. One or two per sentence; more of them sounds torn.
  Punctuation acts as well: "..." hesitates, CAPITALS stress one word, "?!" is disbelief.
- Voices that are directed (Gemini, OpenAI mini) follow the mood and the cues as a spoken direction.
- Plain voices (Edge, Piper, Kokoro and most packs) are shaped after reading: pitch, pace, tone, trembling, whisper, a real sigh or gasp, silence
  for `[pause]`, `[short pause]`, `[long pause]`. They cannot laugh or cry: write that into the words ("Ha ha!") or put a `sound_effect` there.
- A strong scene on a plain voice: `emotion` 0.8 and short sentences. Calm narration: 0.3-0.5. The same mood on every sentence is no emotion: change it where the text turns.
- The user's own default voice reads unless they ask for another; `speakers` gives each person of a dialog their own.

## 3. A good reading
1. Write for the ear: one thought per sentence, under 20 words, numbers, dates, links and abbreviations as they are said.
2. `sound/script text.txt --for <kind from the list above> --lang tr --seconds 30` shows the length and what will be read badly. Change the text, not the speed.
3. text_to_speech with `srt="true"` when subtitles are wanted.
4. Listen: `inspect_media` on the result (said words, length). A word read wrongly: write it as it sounds.

## 4. Effects
- The built-in ones are made here at once, free of licences: `sound/effects list`. Anything else: `sound_effect` with an English description
  ("heavy wooden door creaks open, then slams"): what it is made of, how it moves, where; ElevenLabs uses the user's credits, so one good description, not ten tries.
- Under a voice 0.15-0.35, at a cut or a title 0.4-0.7, alone 1. A place sound (rain, crowd, night) runs under the whole scene at 0.1-0.25.
- Effects sit where something happens on screen: a whoosh begins 0.15-0.2 s BEFORE the cut, an impact exactly on the title, a riser ends on the turn.
  Three or four different sounds per half minute are enough.
- In a video project they stay movable: `edit_video {"base": "...", "add_clips": [{"type": "audio", "src": "sounds/whoosh.wav", "start": 3.1, "volume": 0.5}]}`; a voice clip
  there takes `"fx": "telephone"`, `"fx_amount": 0.7`.

## 5. Recipes
- **Podcast or story:** script, text_to_speech with speakers, then
  `sound/mix show.mp3 --voice "voice.mp3" --music song.mp3 --music-volume 0.25 --fx "rain@0-40*0.15 | knock@12" --for podcast`.
- **Ad, 15-20 s:** hook in the first 2 s with an impact, excited to warm, one pause before the price, a ding on it.
- **Phone call in a scene:** two voices; the far one `effect="telephone"`, a phone-ring before it.
- **Inner voice, memory:** effect thoughts or dream at 0.4, music lower.
- **Children's tale:** a voice per animal (chipmunk, giant, monster at 0.4), a cartoon effect at each surprise.
- **Voice from a noisy phone recording:** `sound/clean rec.m4a clean.mp3`, then `sound/clean measure clean.mp3`.

## 6. Never
- Another real person's voice without their consent, or a recording passed off as somebody's words.
- A free recording without its credit: the line is in sounds/CREDITS.txt; tell the user when the licence is CC BY.
