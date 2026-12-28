"""Sounds, voice effects, local image models and the skill and role kits."""
import ast
import json
import re
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

from app import image_models as im
from app.tools import sfx
from app.voice import voicefx

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("name", sorted(sfx.SOUNDS))
def test_every_sound(name):
    x = sfx.make(name)
    assert np.isfinite(x).all() and .005 < np.abs(x).max() <= .81 and len(x) > sfx.SR * .03
    assert np.array_equal(x, sfx.make(name)), "the same name gives the same sound"


def test_long_bed_keeps_its_length():
    assert len(sfx.make("rain", 95)) == 95 * sfx.SR


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="needs ffmpeg")
def test_every_voice_effect_is_a_valid_filter():
    chains = [voicefx.chain(n, a, 24000) for n in voicefx.FX for a in (0, 1)] + [voicefx.mood(m, 1, 24000) for m in voicefx.MOOD]
    bad = [c for c in chains if c and subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=300:d=0.3:r=24000", "-af", c, "-f", "null", "-"], capture_output=True).returncode]
    assert not bad


def test_image_model_family_and_steps():
    assert im._family_of(["base_model:black-forest-labs/FLUX.2-klein-4B"]) == "flux2"
    assert im._family_of(["stabilityai/stable-diffusion-xl-base-1.0"]) == "sdxl"
    assert im._family_of(["a cat"]) == ""
    assert im._run_of("sd1", "DreamShaper 8 LCM")["sampler"] == "lcm"
    assert im._run_of("sdxl", "Juggernaut 4step")["steps"] == 4


def test_image_models_listed_only_when_whole(tmp_path, monkeypatch):
    monkeypatch.setattr(im, "SD_HOME", tmp_path)
    monkeypatch.setattr(im, "MODELS", tmp_path / "models")
    d = tmp_path / "models/x"
    d.mkdir(parents=True)
    (d / "model.json").write_text(json.dumps({"name": "X", "family": "sd1", "steps": 6, "files": {"model": "x/x.gguf"}}), encoding="utf-8")
    assert im.installed() == []
    (d / "x.gguf").write_bytes(b"1")
    assert [m["id"] for m in im.installed()] == ["x"]
    (d / "model.json").write_text(json.dumps({"name": "X", "family": "sd1", "files": {"model": "../../secret"}}), encoding="utf-8")
    assert im.installed() == [], "a file outside the folder is not taken"


KITS = sorted(p for base in ("skills", "agents") for p in (ROOT / base).glob("*/kit/*.py") if not p.name.startswith("_"))


@pytest.mark.parametrize("f", KITS, ids=lambda f: f"{f.parts[-3]}/{f.stem}")
def test_kit_tool_says_how_it_is_used(f):
    assert "Usage:" in (ast.get_docstring(ast.parse(f.read_text(encoding="utf-8"))) or "")


@pytest.mark.parametrize("f", sorted((ROOT / "skills").glob("*.md")) + sorted((ROOT / "agents").glob("*.md")), ids=lambda f: f.stem)
def test_named_kit_tools_exist(f):
    for name, tool in re.findall(r"`(?:python skills/kit\.py )?([a-z][a-z-]+)/([a-z_]+)\b(?![/.])", f.read_text(encoding="utf-8")):
        homes = [d for d in (ROOT / "skills" / name / "kit", ROOT / "agents" / name / "kit") if d.is_dir()]
        assert not homes or any((d / f"{tool}{e}").is_file() for d in homes for e in (".py", ".link")), f"{name}/{tool}"
