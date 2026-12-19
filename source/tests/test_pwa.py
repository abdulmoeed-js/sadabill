"""Installable web app (pick 4): manifest, icons, service worker and the home page's head tags."""

import json
import re

from sadabill import pwa


def test_manifest_is_installable_and_has_share_target():
    m = json.loads((pwa.PWA_DIR / "manifest.webmanifest").read_text())
    assert m["display"] == "standalone" and m["start_url"].startswith("/") and m["short_name"] == "SadaBill"
    sizes = {i["sizes"] for i in m["icons"]}
    assert {"192x192", "512x512"} <= sizes
    assert any(i.get("purpose") == "maskable" for i in m["icons"])
    for i in m["icons"]:
        assert pwa.file_path(i["src"].rsplit("/", 1)[1]) is not None
    st = m["share_target"]
    assert st["action"] == "/share-target" and st["method"] == "POST" and st["enctype"] == "multipart/form-data"
    assert st["params"]["files"][0]["name"] == "bill"


def test_service_worker_handles_the_share_target_it_is_given():
    sw = (pwa.PWA_DIR / "sw.js").read_text()
    m = json.loads((pwa.PWA_DIR / "manifest.webmanifest").read_text())
    assert m["share_target"]["action"] in sw
    assert '"bill"' in sw and "/sb-shared-bill" in sw
    up = (pwa.PWA_DIR.parent / "upload_component" / "index.html").read_text()
    assert "/sb-shared-bill" in up and '"sb-share"' in up and '"sb-share"' in sw


def test_inject_adds_tags_once():
    html = "<html><head><title>x</title></head><body></body></html>"
    out = pwa.inject(html)
    assert out.count('rel="manifest"') == 1 and "serviceWorker" in out
    assert pwa.inject(out) == out
    assert out.index("manifest") < out.index("</head>")


def test_file_path_refuses_anything_not_listed():
    assert pwa.file_path("icon-192.png") is not None
    for bad in ("../pwa.py", "sw.js", "index.html", "icon-192.png/..", ""):
        assert pwa.file_path(bad) is None


def test_icons_are_the_sizes_they_claim():
    from PIL import Image
    for name in ("icon-192.png", "icon-512.png"):
        n = int(re.search(r"(\d+)", name).group(1))
        assert Image.open(pwa.PWA_DIR / name).size == (n, n)
