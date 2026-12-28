---
name: mobile-app-test
area: code
short: build and try Android / iOS apps on an emulator
with: app-design=how the screens should look
title: Build and test a mobile app
title_tr: Mobil uygulamayı derle ve test et
title_en: Build and test a mobile app
description: Builds and tests Android / iOS apps (Flutter, React Native, Expo, Capacitor, Kotlin / Swift native) on an emulator or simulator, with UI flows, screenshots and a report; web-based apps also at phone size in a real browser.
description_tr: Android / iOS uygulamalarını (Flutter, React Native, Expo, Capacitor, Kotlin / Swift) emülatör veya simülatörde derler ve test eder; UI akışları, ekran görüntüleri ve rapor verir. Web tabanlı uygulamalar gerçek tarayıcıda telefon boyutunda da test edilir.
description_en: Builds and tests Android / iOS apps (Flutter, React Native, Expo, Capacitor, Kotlin / Swift native) on an emulator or simulator, with UI flows, screenshots and a report; web-based apps also at phone size in a real browser.
tools: mobile_env, run, start, stop, write_file, read_file, edit_file, list_dir, search_code, web_search, fetch_url, system_info, inspect_media, browser_navigate, browser_snapshot, browser_click, browser_type, browser_form, browser_check, browser_inspect, browser_screenshot, browser_batch, web_screenshot, todo, stock_photo
title_de: Mobile App bauen und testen
description_de: Baut und testet Android- / iOS-Apps (Flutter, React Native, Expo, Capacitor, natives Kotlin / Swift) auf einem Emulator oder Simulator, mit UI-Abläufen, Screenshots und Bericht; webbasierte Apps auch in Telefongröße in einem echten Browser.
title_fr: Construire et tester une application mobile
description_fr: Construit et teste des applications Android / iOS (Flutter, React Native, Expo, Capacitor, Kotlin / Swift natif) sur un émulateur ou un simulateur, avec parcours d'interface, captures d'écran et rapport ; les applications web aussi au format téléphone dans un vrai navigateur.
title_pt: Criar e testar um app móvel
description_pt: Cria e testa apps Android / iOS (Flutter, React Native, Expo, Capacitor, Kotlin / Swift nativo) em um emulador ou simulador, com fluxos de interface, capturas de tela e relatório; apps web também em tamanho de celular em um navegador real.
title_ar: بناء تطبيق جوال واختباره
description_ar: يبني تطبيقات Android / iOS (Flutter، React Native، Expo، Capacitor، Kotlin / Swift الأصلية) ويختبرها على محاكٍ، مع مسارات الواجهة ولقطات الشاشة وتقرير؛ وتطبيقات الويب أيضًا بحجم الهاتف في متصفح حقيقي.
title_ja: モバイルアプリのビルドとテスト
description_ja: Android / iOS アプリ(Flutter、React Native、Expo、Capacitor、ネイティブ Kotlin / Swift)をエミュレーターやシミュレーターでビルド・テストし、UI フロー、スクリーンショット、レポートを作成します。ウェブベースのアプリは実際のブラウザーのスマホサイズでもテストします。
title_zh: 构建和测试移动应用
description_zh: 在模拟器上构建和测试 Android / iOS 应用(Flutter、React Native、Expo、Capacitor、原生 Kotlin / Swift),包括界面流程、截图和报告;网页应用也会在真实浏览器中以手机尺寸测试。
---
Goal: the app really runs and its main flows are proven with screenshots and test output. Never say "tested" without
a tool result that shows it.

## 1. Plan (todo) and the machine
`mobile_env action=status` once (not system_info for this: status has everything). todo: build, environment,
install, flows, screenshots, report. Read its answer and use it - do not search the disk again:
- `paths`: ANDROID_HOME, JAVA_HOME, java, adb, emulator, gradle, sdkmanager, avdmanager, maestro (exact files).
- `android_studio`, `ios`: the user's own Android Studio and Xcode; their SDK, JDK, Gradle, Flutter and virtual devices are already in the paths. `action=open_studio project=...` opens the finished project there.
- `installed`: platforms (android-34 / android-36 / android-37.x...), build_tools, system_images, AVDs, devices.
- `for_a_new_kotlin_project`: version sets that fit together, only for Gradle files you write yourself. A project made by its own creator
  (Flutter, Expo, Capacitor, Android Studio) or one that was there keeps the versions it has.
- `rules`: how to run Gradle, take screenshots, run flows, and when the emulator stays open.
Missing pieces: Gradle -> `mobile_env action=gradle` (once, shared); a platform / build-tools / image ->
`mobile_env action=sdk args="platforms;android-36 build-tools;36.0.0"` (`args="--list"` shows exact names).
Set `buildToolsVersion` to one listed in `installed.build_tools`: otherwise Gradle downloads another one silently.

## 2. Scaffold right (new projects)
- Expo + TypeScript: `npx create-expo-app@latest <name> --template blank-typescript --yes` (with expo-router tabs:
  `--template tabs`). Never `--template typescript`: that downloads the TypeScript compiler package as the "app".
- Then run every command with cwd=<name> (not `cd <name> &&`), add packages with `npx expo install <pkg>` (it picks
  versions that match the SDK), web target: `npx expo install react-dom react-native-web @expo/metro-runtime`.
- zustand, axios and expo-* ship their own types: no `@types/...` for them.
- Write the screens, types and data files the request names before testing; check them with `npx tsc --noEmit`.
- Styling: StyleSheet.create with a theme file (colors, spacing, radius, shadows) works everywhere. NativeWind only
  with its full setup (`nativewind/babel` + `withNativeWind` in metro.config.js, `global.css` imported in the root
  layout, tailwind content paths): `className` without it renders as unstyled raw text on web. The screenshot check
  reports such a page as UNSTYLED - fix the styles before testing flows.
- How the screens look: `use_skill app-design` once (its `app-design/screens` gives finished screens to start from), before the first screen.
- Images: drawn by you (SVG turned into PNG / vector drawables in assets/), or photos via stock_photo where the user wants them; never made-up URLs.

## 3. The fastest real test first
| Project | Fast check (minutes) | Full check (device) |
|---|---|---|
| Expo / React Native with web | `npx expo start --web` (start) -> browser at 390x844 | Android: `npx expo run:android` or EAS build, then emulator |
| Flutter | `flutter test`, then `flutter run -d chrome` (start) -> browser at phone size | `flutter build apk --debug` -> emulator |
| Capacitor / Ionic / PWA | `npm run dev` (start) -> browser at phone size | `npx cap sync android`, `cd android && ./gradlew assembleDebug` |
| Kotlin / Java native | `./gradlew test` | `./gradlew assembleDebug` -> app/build/outputs/apk/debug/*.apk |
| Swift / iOS (a Mac with Xcode) | `mobile_env platform=ios action=test` | `mobile_env platform=ios`: start, build, install, launch, screenshot, flow |
An app you build here: the app opens and looks at its web target itself when you finish. An app that was there, or a test the user asks for: all
main flows in ONE browser_batch, fix all of it in one reply. A 500 on `entry.bundle` = Metro could not build: read the start output, fix the
config / import, restart with `-c`.
Only one Expo server at a time: stop the earlier one before starting again (8081, 8082... pile up).

## 4. Android emulator (Windows, macOS, Linux)
After the fast check above passed: in the App Factory (its device stage), when the user asked for a device / emulator / APK test, or when the
project has no web target (a request that mentions an emulator / emulation / device test counts as asking). Then
install what is missing yourself - everything goes into the app's data folder, no admin:
1. `mobile_env action=status`. Java older than 17 or missing: `mobile_env action=java` (portable Temurin 17, no
   installer - never winget/MSI for it: the Windows Installer lock (1618) makes those fail).
2. No emulator yet: `mobile_env action=setup` (Android SDK, emulator, Pixel AVD and Maestro into the app's data
   folder, no admin; several GB once - tell the user it takes a while).
3. `mobile_env action=start`. It fails without CPU virtualization: say so (BIOS VT-x /
   AMD-V, Windows Hypervisor Platform) and fall back to the browser test.
4. Build the debug APK (table above), read it with `mobile-app-test/apk <project>` (name, target, rights, signature, what a phone or the store refuses), `mobile_env action=install path=...apk`, `action=launch package=<applicationId>`
   (from build.gradle / app.json).
5. `mobile_env action=screenshot path=shots/01-start.png`: the answer already says what is on the screen and lists its texts and ids. Never `adb shell screencap
   -p > x.png` in PowerShell (the redirection corrupts the PNG).
6. The emulator stays running until the whole task is done (it is not closed by the app); close it only when the
   user asks (`action=adb args="emu kill"`). Write files directly with their real names - no .tmp / tmp*.txt copies.

## 4b. iPhone (a Mac with Xcode)
`mobile_env platform=ios action=status` names Xcode, the simulators and what is missing, with the command the user has to run (licence, first start). Then
start -> build -> install path=<the .app it names> -> launch package=<bundle id> -> screenshot -> flow. Signing is off for the simulator; a real phone and the
store need the user's own Apple team in Xcode. Flutter: `flutter build ios --simulator`, then install. No Mac: `ios.why` says what to deliver instead; never claim an iPhone test.

## 5. UI flows (Maestro)
What the code computes and what a screen shows is tested fastest without a device (`flutter test`, unit tests: seconds). On the device only the
main ways through the app: write one .yaml for each (login, add an item, navigate, form errors), all of them first, then run them in ONE go:
`mobile_env action=flow path=flows` (the whole folder by name; `path=flows/02.yaml,flows/03.yaml` some of them):
```yaml
appId: com.example.app
---
- launchApp: {clearState: true}
- tapOn: "Sign in"
- tapOn: {id: "edit_email"}
- eraseText: 40
- inputText: "test@example.com"
- tapOn: "Log in"
- extendedWaitUntil: {visible: ".*Welcome.*", timeout: 5000}
- scrollUntilVisible: {element: "Settings", direction: DOWN}
- assertVisible: ".*Welcome.*"
- takeScreenshot: shots/02-after-login
```
Name controls by their text or id, not by a point of the screen: a Flutter field without a label of its own gets one with
`Semantics(identifier: "title_field", child: ...)`, which is `- tapOn: {id: "title_field"}` here.
The head (`appId:` and the line `---`) is required; `config:`, `steps:`, `wait`, `click`, `type` do not exist. A text is
matched as a WHOLE (`"250 ml"` does not find `2026-12-24 / 250 ml`): write `".*250 ml.*"` for a part of it. Options
stand inside the step: `- tapOn: {text: "Delete", index: 0}`. `eraseText` only deletes what stands LEFT of the cursor: in a
field that is already filled tap its right end first (`- tapOn: {point: "85%,30%"}`, from a screenshot), else the old text stays behind the new one. On Android `hideKeyboard`
presses Back, and a form that asks before leaving then shows its question: leave it out, or end the typing with `- pressKey: Enter`. The app checks the file when it is written and names each
wrong line; when a step fails, the result lists the texts and ids that stand on the screen: use those.
`mobile-app-test/flow write flows/01.yaml com.example.app "tap Sign in" "type a@b.co into E-mail" "see Welcome" "shot 02-in"` writes such a file from plain steps.
After the flows, `mobile-app-test/device <package> --out shots` puts the app through dark, large text, turned, Arabic, no net and killed, on one picture
sheet, and sets all of it back; `device crash <package>` shows the crash with the app's own lines, `device speed` the cold start.
What the app keeps or has under way (a running timer, a half-filled form, a list) gets a flow of its own: start it, `- stopApp`, `- launchApp`,
and the same once more, then assert the exact values. The second return is where a state that was restored but not stored again shows.
A failing step: read its output, fix the app or the flow (a different label, wait with `- waitForAnimationToEnd`),
run again; the same failure twice means take another route (check the label in a screenshot first).

## 6. Fix loop
Build errors: read the first error, not the last line. Gradle: JDK version (17 / 21: `paths.JAVA_HOME`), `ANDROID_HOME`
(`paths.ANDROID_HOME`, or sdk.dir in local.properties), missing SDK platform (`mobile_env action=sdk
args="platforms;android-36"`). Kotlin syntax: a write of a .kt file reports a parse error at once - fix that line with
edit_file (an early `}` closes the class). Metro / Expo: clear cache
(`npx expo start -c`). Flutter: `flutter doctor -v` names what is missing.

## 7. Report
Table: flow, steps, result, screenshot path, error line if any; device (AVD / simulator / browser size); how to run it
again (exact commands); what could not be tested on this machine (iOS on Windows / Linux) and how to do it.
