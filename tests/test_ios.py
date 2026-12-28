"""iPhone support with a stand-in for xcrun / xcodebuild (the real programs exist only on a Mac)."""
import asyncio
import json
import plistlib

import pytest

from app import find_tools
from app.tools import ios, mobile

SIMS = {"devices": {"com.apple.CoreSimulator.SimRuntime.iOS-18-2": [{"udid": "A", "name": "iPhone 16 Pro", "state": "Shutdown"}, {"udid": "B", "name": "iPad Air", "state": "Shutdown"}],
                    "com.apple.CoreSimulator.SimRuntime.iOS-26-1": [{"udid": "C", "name": "iPhone 17", "state": "Shutdown"}, {"udid": "D", "name": "Broken", "state": "Shutdown", "isAvailable": False}],
                    "com.apple.CoreSimulator.SimRuntime.watchOS-11-0": [{"udid": "W", "name": "Watch", "state": "Booted"}]}}


def test_devices_newest_iphone_first():
    assert [d["udid"] for d in ios.parse_devices(json.dumps(SIMS))] == ["C", "A", "B"]
    assert ios.parse_devices("") == []


def test_scheme_and_errors():
    listing = 'note\n' + json.dumps({"workspace": {"name": "Shop", "schemes": ["Pods-Shop", "React-Core", "Shop", "ShopTests"]}})
    assert ios.scheme_of(listing) == "Shop"
    assert ios.scheme_of(listing, "ShopTests") == "ShopTests"
    with pytest.raises(RuntimeError):
        ios.scheme_of(listing, "Nope")
    assert ios.errors("a.swift:3:1: error: no x\nfine\na.swift:3:1: error: no x\n** BUILD FAILED **").count("\n") == 1


def test_project_order(tmp_path):
    with pytest.raises(RuntimeError):
        ios.project_of(tmp_path)
    (tmp_path / "ios/Shop.xcodeproj").mkdir(parents=True)
    assert ios.project_of(tmp_path)[0] == "-project"
    (tmp_path / "ios/Shop.xcworkspace").mkdir()
    assert ios.project_of(tmp_path)[0] == "-workspace"


def test_reasons_name_the_way_out(monkeypatch, tmp_path):
    monkeypatch.setattr(ios.sys, "platform", "win32")
    assert "Mac" in asyncio.run(ios.status())["why"]
    monkeypatch.setattr(ios.sys, "platform", "darwin")
    monkeypatch.setattr(find_tools, "xcodes", lambda: [])
    assert asyncio.run(ios.status())["why"] == ios.NO_XCODE
    monkeypatch.setattr(find_tools, "xcodes", lambda: [tmp_path / "Xcode.app"])
    assert "xcode-select" in ios._why("xcrun: error: unable to find utility simctl")
    assert "license accept" in ios._why("You have not agreed to the Xcode license agreements")


def test_whole_way(monkeypatch, tmp_path):
    (tmp_path / "Shop.xcodeproj").mkdir()
    ran = []

    async def fake(*a, **k):
        ran.append(a)
        if a[1:3] == ("simctl", "list"):
            return 0, json.dumps(SIMS)
        if "-list" in a:
            return 0, json.dumps({"project": {"name": "Shop", "schemes": ["Shop"]}})
        if a[0] == "xcodebuild" and "-scheme" in a:
            app = tmp_path / "build/ios-sim/Build/Products/Debug-iphonesimulator/Shop.app"
            app.mkdir(parents=True)
            (app / "Info.plist").write_bytes(plistlib.dumps({"CFBundleIdentifier": "com.x.shop"}))
        if "screenshot" in a:
            from pathlib import Path
            Path(a[-1]).write_bytes(b"png")
        return 0, "com.x.shop: 42"

    monkeypatch.setattr(mobile, "_run", fake)

    async def go():
        d = await ios.start()
        assert d["udid"] == "C" and d["on"]
        ok, said, app = await ios.build(tmp_path, d)
        assert ok, said
        assert await ios.install(d, app) == (True, "com.x.shop")
        assert (await ios.launch(d, "com.x.shop"))[0]
        await ios.screenshot(d, tmp_path / "s/x.png")
    asyncio.run(go())
    assert any("CODE_SIGNING_ALLOWED=NO" in a for a in ran) and (tmp_path / "s/x.png").is_file()
