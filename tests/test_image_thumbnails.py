"""Heavy screenshots (2026-12-08, open item 14): gallery and file tiles get a small WebP of the whole picture instead of
the multi-megabyte PNG; an unchanged file answers 304; a format that cannot be shrunk is refused (the tile then falls
back to the file itself)."""
from io import BytesIO

from fastapi.testclient import TestClient
from PIL import Image


def test_fit_thumbnail_is_small_whole_picture_and_revalidates():
    from backend.app.main import app
    c = TestClient(app)
    sid = c.post("/api/sessions", json={}).json()["id"]
    big = Image.effect_noise((1920, 3600), 80).convert("RGB")  # a tall, noisy full-page screenshot
    buf = BytesIO()
    big.save(buf, format="PNG")
    raw = buf.getvalue()
    assert c.post(f"/api/sessions/{sid}/fs/upload", files={"file": ("shot.png", raw, "image/png")}).status_code == 200
    r = c.get(f"/api/sessions/{sid}/fs/raw", params={"path": "shot.png", "thumbnail": "true", "fit": "true"})
    assert r.status_code == 200 and r.headers["content-type"] == "image/webp"
    assert len(r.content) * 20 < len(raw), (len(r.content), len(raw))
    w, h = Image.open(BytesIO(r.content)).size
    assert max(w, h) <= 400 and abs(w / h - 1920 / 3600) < 0.02  # the whole page, not the top strip
    strip = c.get(f"/api/sessions/{sid}/fs/raw", params={"path": "shot.png", "thumbnail": "true"})
    sw, sh = Image.open(BytesIO(strip.content)).size
    assert sh / sw < 2.1  # the step-list preview keeps its top strip
    again = c.get(f"/api/sessions/{sid}/fs/raw", params={"path": "shot.png", "thumbnail": "true", "fit": "true"},
                  headers={"If-None-Match": r.headers["etag"]})
    assert again.status_code == 304 and not again.content
    gif = BytesIO()
    Image.new("RGB", (40, 40)).save(gif, format="GIF")
    c.post(f"/api/sessions/{sid}/fs/upload", files={"file": ("a.gif", gif.getvalue(), "image/gif")})
    small = c.get(f"/api/sessions/{sid}/fs/raw", params={"path": "a.gif", "thumbnail": "true", "fit": "true"})
    assert small.status_code == 200 and small.content == gif.getvalue()  # no thumbnail of this kind: the picture itself
