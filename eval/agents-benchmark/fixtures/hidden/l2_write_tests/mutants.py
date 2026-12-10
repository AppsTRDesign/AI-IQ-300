"""Mutants of textkit.py: each one breaks a single rule of the spec. A good test suite fails on every mutant.
(old, new) replacements applied to the original source."""
MUTANTS = {
    "turkish_dotless_i_not_mapped": ('"ı": "i", ', ""),
    "slug_keeps_trailing_dash": ('return s.strip("-")', 'return s.lstrip("-")'),
    "slug_not_lowercased": ("s = text.translate(_TR).lower()", "s = text.translate(_TR)"),
    "wrap_off_by_one": ("len(cur) + 1 + len(word) <= width", "len(cur) + 1 + len(word) < width"),
    "wrap_no_value_error": ('raise ValueError("width must be >= 1")', "return []"),
    "wrap_long_word_not_split": ("while len(word) > width:", "while False:"),
    "count_case_sensitive": ("text.lower()", "text"),
    "count_drops_apostrophe": ("r\"[\\w']+\"", "r\"\\w+\""),
}
