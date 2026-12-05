"""The bill photo is inlined as a data URI so it shows on multi-instance hosts such as Vercel."""

from PIL import Image

from sadabill import ui_theme


def test_bill_photo_inlines_and_downsizes():
    html = ui_theme.bill_photo(Image.new("RGBA", (2400, 3000), "white"), alt='Bill "photo"', caption="Your bill")
    assert 'src="data:image/jpeg;base64,' in html
    assert 'alt="Bill &quot;photo&quot;"' in html and "<figcaption>Your bill</figcaption>" in html
    assert len(html) < 400_000


def test_app_no_longer_uses_st_image():
    from pathlib import Path
    app = (Path(__file__).resolve().parents[1] / "app.py").read_text()
    assert "st.image(" not in app


def test_no_sidebar_and_footer_keeps_trust_facts():
    from pathlib import Path
    app = (Path(__file__).resolve().parents[1] / "app.py").read_text()
    assert "st.sidebar" not in app and "settings_panel()" in app
    note = ui_theme.footer_note()
    assert "not affiliated" in note and "never stored" in note
