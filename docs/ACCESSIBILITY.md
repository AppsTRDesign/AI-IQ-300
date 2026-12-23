# Accessibility

**English** · [Türkçe](ACCESSIBILITY.tr.md) · [README](../README.md)

AI IQ 300 should be usable by everyone, with a keyboard, a screen reader, a phone or a voice. This page says what we
aim for, what already works, what we know is missing and how to tell us about a barrier.

## Our commitment

We aim for the [Web Content Accessibility Guidelines (WCAG) 2.2](https://www.w3.org/TR/WCAG22/) level AA in the app's
interface, and we treat an accessibility barrier as a bug, not as a feature request.

**This is a target, not a claim of conformance.** The app has not been audited against WCAG 2.2 AA, and the gaps under
[Known limitations](#known-limitations) mean it does not fully meet it today:
- screen reader announcements of live areas;
- the colour contrast of some labels;
- keyboard-only use of the editor and the timeline.

## Supported environments

- **Browsers:** current Chrome, Edge, Firefox and Safari; the app is a web page served on `localhost`.
- **Devices:** desktop and phone layouts (from 360 px wide); the phone gets bottom sheets and larger touch targets.
- **Assistive technology:** checked with the browser's accessibility tree only. Screen readers such as NVDA, Narrator
  and VoiceOver have not been tested yet; labelled controls should work with them, but this is not confirmed.
- **Operating systems:** Windows 10/11, Linux and macOS.

## What already works

- **Two languages:** the whole interface, guides and the model's own notes follow the chosen language (Turkish or
  English).
- **Light and dark themes**, following the system setting or chosen by hand.
- **Keyboard use:** dropdowns open with Enter, Space or the arrow keys, move with the arrows and close with Escape;
  dialogs close with Escape; the chat sends with Enter.
- **Labels:** icon-only buttons carry a name (`aria-label` or `title`); lists announce their state (`aria-expanded`).
- **Voice:** answers can be read aloud with local or cloud voices, and spoken commands ("send", "stop", "approve",
  "deny", "new chat") control the chat; dictation fills the message box.
- **Phone and remote use:** the app works from a phone over remote control, with large rows and full-screen panels.
- **Reduced effort:** long tasks run on their own with a live to-do list, so the user does not have to follow every
  step.

## Known limitations

- The code editor (Monaco) and the Video Studio timeline are pointer-first; some timeline edits still need a mouse or
  touch.
- Diagrams, charts and generated images have no automatic text alternative yet; the model's answer usually describes
  them.
- Some live areas (the streaming answer, the step list) are not announced to screen readers as they change.
- Colour contrast of a few secondary labels (`text-subtle`) may fall below AA in the light theme.

## Reporting a barrier

Open an issue with the *Bug report / Hata bildirimi* form and add the word **accessibility** to the title. Tell us the
page, what you tried to do, the browser and assistive technology you use and what happened. If you prefer not to report
in public, use [a private report on GitHub](https://github.com/AppsTRDesign/AI-IQ-300/security/advisories/new).
We answer within 7 days.
