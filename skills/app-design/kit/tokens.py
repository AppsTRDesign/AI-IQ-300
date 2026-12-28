"""One theme file for an app, light and dark, from a single brand colour: Flutter, Compose, SwiftUI, React Native or CSS, with every text readable.
Usage: "#brand" <flutter|compose|swiftui|react-native|css> [--accent "#hex"] [--radius 14] [--font "Inter"] [--out file]

The colours are worked out (text on them 4.5:1 or better in both themes), with the names each system uses, a type scale that grows with the user's
setting, spacing in steps of 4 and one radius. Screens then take every colour and size from it, none written by hand.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2] / "_lib"))
sys.path.insert(0, str(HERE.parents[2] / "web-design" / "kit"))
import webkit as wk  # noqa: E402
from colours import hexed, palette, ratio, rgb, shade  # noqa: E402

TYPE = [("title", 28, 700, 34), ("heading", 20, 600, 26), ("body", 16, 400, 24), ("label", 14, 600, 20), ("small", 13, 400, 18)]


def themes(brand: str, accent: str | None) -> dict[str, dict[str, str]]:
    out = {}
    for name, dark in (("light", False), ("dark", True)):
        c = {k.replace("-", "_"): v for k, v in re.findall(r"--([\w-]+):(#\w{6})", palette(brand, accent, dark))}
        c["soft"] = hexed(shade(rgb(brand), 0.18 if dark else 0.93, 0.35))  # chosen chip, tonal button
        c["on_soft"] = c["ink"]
        c["on_bad"] = "#ffffff" if ratio(rgb(c["bad"]), rgb("#ffffff")) >= 4.5 else "#1a1a1a"
        c.setdefault("accent", c["brand"])
        out[name] = c
    return out


def flutter(t, r, font):
    fam = f"fontFamily: '{font}', " if font else ""
    def scheme(n):
        c = {k: "Color(0xFF%s)" % v[1:].upper() for k, v in t[n].items()}
        return (f"  static const {n}Colors = ColorScheme(brightness: Brightness.{n}, primary: {c['brand']}, onPrimary: {c['on_brand']}, primaryContainer: {c['soft']}, onPrimaryContainer: {c['on_soft']},\n"
                f"      secondary: {c['brand_text']}, onSecondary: {c['card']}, error: {c['bad']}, onError: {c['on_bad']}, surface: {c['bg']}, onSurface: {c['ink']}, onSurfaceVariant: {c['muted']},\n"
                f"      surfaceContainer: {c['card']}, surfaceContainerLow: {c['card']}, outline: {c['muted']}, outlineVariant: {c['line']});")
    text = {"title": "headlineMedium", "heading": "titleLarge", "body": "bodyLarge", "label": "labelLarge", "small": "bodySmall"}
    return f"""import 'package:flutter/material.dart';

/// MaterialApp(theme: AppTheme.light, darkTheme: AppTheme.dark). In screens: Theme.of(context).colorScheme.primary, AppTheme.gap * 2.
abstract final class AppTheme {{
  static const double gap = 8, radius = {r};
{scheme('light')}
{scheme('dark')}
  static final light = _of(lightColors), dark = _of(darkColors);

  static ThemeData _of(ColorScheme c) => ThemeData(
        colorScheme: c, useMaterial3: true, scaffoldBackgroundColor: c.surface,
        textTheme: const TextTheme(
{chr(10).join(f"          {text[n]}: TextStyle({fam}fontSize: {s}, fontWeight: FontWeight.w{w}, height: {lh / s:.2f})," for n, s, w, lh in TYPE)}
        ),
        appBarTheme: AppBarTheme(backgroundColor: c.surface, foregroundColor: c.onSurface, elevation: 0, scrolledUnderElevation: 1),
        cardTheme: CardThemeData(color: c.surfaceContainer, elevation: 0, margin: EdgeInsets.zero, shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(radius), side: BorderSide(color: c.outlineVariant))),
        filledButtonTheme: FilledButtonThemeData(style: FilledButton.styleFrom(minimumSize: const Size(64, 52), shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(radius)))),
        inputDecorationTheme: InputDecorationTheme(filled: true, fillColor: c.surfaceContainer, border: OutlineInputBorder(borderRadius: BorderRadius.circular(radius), borderSide: BorderSide(color: c.outlineVariant))),
        navigationBarTheme: NavigationBarThemeData(backgroundColor: c.surfaceContainer, indicatorColor: c.primaryContainer, height: 68),
      );
}}
"""


def compose(t, r, font):
    def scheme(n):
        c = {k: "Color(0xFF%s)" % v[1:].upper() for k, v in t[n].items()}
        return (f"private val {n.capitalize()}Colors = {n}ColorScheme(\n    primary = {c['brand']}, onPrimary = {c['on_brand']}, primaryContainer = {c['soft']}, onPrimaryContainer = {c['on_soft']}, secondary = {c['brand_text']},\n"
                f"    background = {c['bg']}, onBackground = {c['ink']}, surface = {c['bg']}, onSurface = {c['ink']}, onSurfaceVariant = {c['muted']}, surfaceContainer = {c['card']},\n    outline = {c['muted']}, outlineVariant = {c['line']}, error = {c['bad']}, onError = {c['on_bad']},\n)")
    names = {"title": "headlineMedium", "heading": "titleLarge", "body": "bodyLarge", "label": "labelLarge", "small": "bodySmall"}
    return f"""package app.ui.theme  // change to the project's package

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

object Space {{ val gap = 8.dp; val page = 16.dp }}

{scheme('light')}

{scheme('dark')}

private val AppType = Typography(
{chr(10).join(f"    {names[n]} = TextStyle(fontSize = {s}.sp, lineHeight = {lh}.sp, fontWeight = FontWeight.W{w})," for n, s, w, lh in TYPE)}
)

private val AppShapes = Shapes(small = RoundedCornerShape({max(4, r // 2)}.dp), medium = RoundedCornerShape({r}.dp), large = RoundedCornerShape({r + 8}.dp))

@Composable
fun AppTheme(dark: Boolean = isSystemInDarkTheme(), content: @Composable () -> Unit) =
    MaterialTheme(colorScheme = if (dark) DarkColors else LightColors, typography = AppType, shapes = AppShapes, content = content)
"""


def swiftui(t, r, font):
    keys = ["brand", "on_brand", "soft", "bg", "card", "ink", "muted", "line", "ok", "wait", "bad", "brand_text"]
    camel = lambda k: re.sub(r"_(\w)", lambda m: m[1].upper(), k)  # noqa: E731
    f = (lambda s, w, rel: f'Font.custom("{font}", size: {s}, relativeTo: .{rel}).weight(.{w})') if font else (lambda s, w, rel: f"Font.{rel}.weight(.{w})")
    rel = {"title": ("title", "bold"), "heading": ("title3", "semibold"), "body": ("body", "regular"), "label": ("subheadline", "semibold"), "small": ("footnote", "regular")}
    return f"""import SwiftUI

/// Color.app.brand, Font.app.title, Space.gap, .buttonStyle(MainButton())
enum AppColor {{
{chr(10).join(f'    static let {camel(k)} = Color(light: 0x{t["light"][k][1:].upper()}, dark: 0x{t["dark"][k][1:].upper()})' for k in keys)}
}}
enum AppFont {{
{chr(10).join(f"    static let {n} = {f(s, rel[n][1], rel[n][0])}" for n, s, w, lh in TYPE)}
}}
enum Space {{ static let gap: CGFloat = 8, page: CGFloat = 16, radius: CGFloat = {r} }}
extension Color {{
    static let app = AppColor.self
    init(light: UInt32, dark: UInt32) {{
        self.init(uiColor: UIColor {{ let v = $0.userInterfaceStyle == .dark ? dark : light
            return UIColor(red: CGFloat(v >> 16 & 255) / 255, green: CGFloat(v >> 8 & 255) / 255, blue: CGFloat(v & 255) / 255, alpha: 1) }})
    }}
}}
extension Font {{ static let app = AppFont.self }}
struct MainButton: ButtonStyle {{
    @Environment(\\.isEnabled) private var on
    func makeBody(configuration: Configuration) -> some View {{
        configuration.label.font(.app.label).foregroundStyle(Color.app.onBrand).frame(maxWidth: .infinity, minHeight: 52)
            .background(Color.app.brand, in: .rect(cornerRadius: Space.radius)).opacity(on ? (configuration.isPressed ? 0.85 : 1) : 0.45)
    }}
}}
"""


def react_native(t, r, font):
    camel = lambda k: re.sub(r"_(\w)", lambda m: m[1].upper(), k)  # noqa: E731
    cols = lambda n: ", ".join(f"{camel(k)}: '{v}'" for k, v in t[n].items())  # noqa: E731
    fam = f"fontFamily: '{font}', " if font else ""
    return f"""import {{ useColorScheme }} from 'react-native';

const light = {{ {cols('light')} }};
const dark: typeof light = {{ {cols('dark')} }};
export const space = (n: number) => n * 4; // space(4) = 16
export const radius = {r};
export const type = {{
{chr(10).join(f"  {n}: {{ {fam}fontSize: {s}, lineHeight: {lh}, fontWeight: '{w}' as const }}," for n, s, w, lh in TYPE)}
}};
// const {{ c, isDark }} = useTheme();  <Text style={{[type.body, {{ color: c.ink }}]}}>
export function useTheme() {{
  const isDark = useColorScheme() === 'dark';
  return {{ c: isDark ? dark : light, isDark }};
}}
"""


def css(t, r, font):
    row = lambda n: "".join(f"--{k.replace('_', '-')}:{v};" for k, v in t[n].items())  # noqa: E731
    return f":root{{color-scheme:light dark;{row('light')}--r:{r}px;--gap:8px;" + "".join(f"--{n}:{w} {s / 16}rem/{lh / s:.2f} {font or 'system-ui'},sans-serif;" for n, s, w, lh in TYPE) + f"}}\n@media (prefers-color-scheme:dark){{:root{{{row('dark')}}}}}\n"


KINDS = {"flutter": (flutter, "lib/theme.dart"), "compose": (compose, "Theme.kt"), "swiftui": (swiftui, "Theme.swift"), "react-native": (react_native, "theme.ts"), "css": (css, "theme.css")}


def main(argv: list[str]) -> None:
    plain, o = wk.args(argv)
    if len(plain) < 2 or plain[1] not in KINDS:
        print(__doc__)
        raise SystemExit(2)
    make, usual = KINDS[plain[1]]
    t = themes(plain[0], o.get("accent"))
    out = Path(o.get("out") or usual)
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() and "force" not in o:
        raise SystemExit(f"{out} exists already: --out another name, or --force")
    out.write_text(make(t, int(o.get("radius", 14)), o.get("font", "")), encoding="utf-8")
    print(f"written: {out}")
    for n, c in t.items():
        print(f"{n}: text on brand {ratio(rgb(c['on_brand']), rgb(c['brand'])):.1f}:1, text {ratio(rgb(c['ink']), rgb(c['bg'])):.1f}:1, quiet text {ratio(rgb(c['muted']), rgb(c['bg'])):.1f}:1, error {ratio(rgb(c['bad']), rgb(c['card'])):.1f}:1")


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
