---
name: app-design
area: design
short: phone apps: prototype to tap through, theme files, icon, store pictures
with: mobile-app-test=build it and try it on an emulator;graphics=the logo itself;web-design=a website or panel that belongs to it
title: Mobile app design
title_tr: Mobil uygulama tasarımı
title_en: Mobile app design
description: Designs an iPhone and Android app as a prototype to tap through before any code, with every state and dark theme; writes the theme file for Flutter, Compose, SwiftUI and React Native, the icon and the store pictures.
description_tr: iPhone ve Android uygulamasını kod yazılmadan önce dokunulabilir prototip olarak tasarlar; tüm durumlar ve koyu tema dahil. Flutter, Compose, SwiftUI ve React Native için tema dosyası, simge ve mağaza görselleri üretir.
description_en: Designs an iPhone and Android app as a prototype to tap through before any code, with every state and dark theme; writes the theme file for Flutter, Compose, SwiftUI and React Native, the icon and the store pictures.
title_de: Design mobiler Apps
description_de: Gestaltet iPhone- und Android-Apps als klickbaren Prototyp vor dem Code, mit allen Zuständen und dunklem Thema; erzeugt Theme-Dateien für Flutter, Compose, SwiftUI und React Native, Icon und Store-Bilder.
title_fr: Design d'application mobile
description_fr: Conçoit une application iPhone et Android sous forme de prototype tactile avant tout code, avec tous les états et le thème sombre ; produit le fichier de thème pour Flutter, Compose, SwiftUI et React Native, l'icône et les visuels de boutique.
title_pt: Design de aplicações móveis
description_pt: Desenha uma aplicação iPhone e Android como protótipo navegável antes do código, com todos os estados e tema escuro; gera o ficheiro de tema para Flutter, Compose, SwiftUI e React Native, o ícone e as imagens da loja.
title_ar: تصميم تطبيقات الهاتف
description_ar: يصمم تطبيق iPhone وAndroid كنموذج قابل للنقر قبل كتابة الشيفرة، بكل الحالات والوضع الداكن؛ ويكتب ملف السمة لـ Flutter وCompose وSwiftUI وReact Native والأيقونة وصور المتجر.
title_ja: モバイルアプリのデザイン
description_ja: iPhone と Android のアプリを、コードを書く前にタップできる試作として設計します（全状態・ダークテーマ込み）。Flutter、Compose、SwiftUI、React Native のテーマファイル、アイコン、ストア画像も作成。
title_zh: 移动应用设计
description_zh: 在写代码之前，把 iPhone 和 Android 应用设计成可点击的原型，包含所有状态和深色主题；并生成 Flutter、Compose、SwiftUI、React Native 的主题文件、图标和商店图片。
---
Design an app like a senior product designer who also builds it: phone first, each system's own manners, every state drawn. The screens are tapped through before app code is written.

## 0. Order of work
1. In two lines: who uses it, where (one hand, outside, in a hurry), the one thing they come for. Then the way to it in as few taps as possible.
2. `app-design/screens <folder> welcome,home,list,detail,... --name "..." --brand "#hex" --style ios|android --lang tr` writes a prototype (app.html, every screen linked) and board.html (all side by side). `screens list` shows the 20 kinds.
3. Fill every [[...]] with real content of this app, take out what it does not need, add its own screen by copying a section. Draw its pictures as SVG.
4. `app-design/shots <folder> app.html board.html --full`, look at the sheet with `inspect_media`, mend.
5. `app-design/tokens "#hex" flutter|compose|swiftui|react-native|css` writes the theme file, light and dark, with readable text. Then build screen by screen; no colour or size by hand outside it.
6. Icon and start screen: `app-design/brand_pack <logo.svg> <folder>`. Store pictures: `app-design/store_shots`.
A project that has its look keeps it: read its theme file first, add nothing beside it.

## Structure
- 3 to 5 places in the bottom bar, each a noun, always with a word under the icon. More goes under "Me" or into search. One place only: no bar.
- A screen has one title, one main thing, one main action, that one in the thumb's reach. The way back is always the same; what was typed or scrolled is still there.
- A sheet for a short choice, a full screen for work, a dialog only for a question that must be answered.
- First start: at most one screen before the use; sign-up when it is needed, not before; a right (notifications, place, camera) is asked for when it is used, with its reason.

## Two systems
- iPhone: large title that shrinks, bar with tabs, swipe back from the edge, sheets with a handle, switches, SF Symbols in SwiftUI, "Cancel" left and "Done" right.
- Android: Material 3, top bar with the title at the start, navigation bar with a filled pill, one floating button at most, the system's back closes sheets first, snackbar with Undo, edge to edge.
- Both from one code (Flutter, React Native): the brand's look is one, but back, scrolling, date choice, share and dialogs are the system's own (`.adaptive`, `Platform.select`).

## Measures
- Touch 48 dp (Android), 44 pt (iPhone), 8 between them. Page edge 16, steps of 4. Text 16 to 17 for reading, never under 12; five sizes in all.
- Text grows with the user's setting up to 200 %: no fixed heights around text, two lines before cutting. Colour never says something alone. Every icon button has a label for the screen reader; order of reading as seen.
- Keyboard: the right one for the field, "Next" and "Done", the field in view above it, autofill for mail, password, code.
- Safe areas on all four sides; landscape and 360 px width work; from 840 px two columns.

## States and movement
Each screen: loading (its shape, after 300 ms), empty (what will be here, the first action), error (what happened, try again), offline (what was kept and from when), full, very long text. An action shows at once and is taken back if it fails. Deleting: undo, not a question, when it can be undone.
150 to 300 ms, from where it was touched; a light tap of the phone on done or failed, not on every press; the user's "reduce motion" is followed.

## App or website for the phone?
A phone view of a website: skill web-design. An app that is installed: here. Whether it runs: skill mobile-app-test on an emulator, with screenshots compared to the prototype.

## Finish
Prototype and board, theme file, screens in code when asked, icon, and in the report: how to open it, which screens and states are drawn, what is sample content, what was decided and why in three lines.
