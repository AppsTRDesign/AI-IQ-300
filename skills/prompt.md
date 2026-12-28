---
name: prompt
area: content
short: a precise prompt for a text, code, picture or video model
title: Prompt builder
title_tr: Prompt oluşturucu
title_en: Prompt builder
description: Rewrites a rough request as a precise prompt for a text, code, image or video model.
description_tr: Kaba bir isteği metin, kod, resim veya video modeli için net bir prompta dönüştürür.
description_en: Rewrites a rough request as a precise prompt for a text, code, image or video model.
tools: read_file, write_file
aliases: prompt-wizard
title_de: Prompt-Ersteller
description_de: Formuliert eine grobe Anfrage als präzisen Prompt für ein Text-, Code-, Bild- oder Videomodell um.
title_fr: Constructeur de prompts
description_fr: Réécrit une demande approximative en un prompt précis pour un modèle de texte, de code, d'image ou de vidéo.
title_pt: Construtor de prompts
description_pt: Reescreve um pedido vago como um prompt preciso para um modelo de texto, código, imagem ou vídeo.
title_ar: منشئ الأوامر
description_ar: يعيد صياغة طلب أولي كأمر دقيق لنموذج نص أو كود أو صور أو فيديو.
title_ja: プロンプトビルダー
description_ja: 大まかな依頼を、テキスト、コード、画像、動画モデル向けの正確なプロンプトに書き直します。
title_zh: 提示词构建器
description_zh: 把粗略的请求改写为适用于文本、代码、图像或视频模型的精确提示词。
---
Turn the user's idea into a prompt that works on the first try. The finished prompt is in this same reply; what was not said is assumed and named in the notes, never asked back.

1. The target: kind of model (text, code, image, video, voice) and its name if given; what comes out, for whom, what makes it good.
2. Only the parts that help:
   - Text / code: context, task, inputs, order of steps when it matters, limits, output format (a tiny example when it is strict), how to tell it is right.
   - Image: subject, composition, style or medium, light, colours, lens when photographic, shape and size, exact words to render; what must not appear only when the model takes a negative prompt.
   - Video: shots in order with their length, camera movement, pace, style, sound and subtitles.
   `prompt/templates` has a tested frame for each kind (list, then the one that fits): start from it.
3. Concrete words instead of adjectives, what to do instead of what to avoid, short.
4. `prompt/measure prompt.txt` finds what is still open, vague or contradicts. A prompt that will be used often: try it on three real inputs, one of them awkward.
5. Output: the prompt in one fenced block, in the language the target works best with (say which), then 2-3 points: why it is built so, a shorter or stricter variant. A file only when asked.
