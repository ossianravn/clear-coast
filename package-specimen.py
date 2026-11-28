"""Package the editable tester and its four webfonts as a single offline HTML file."""
import re
from base64 import b64encode
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent


def build():
    html = (ROOT / "family-specimen.html").read_text(encoding="utf-8")
    css = (ROOT / "fonts/clear-coast.css").read_text(encoding="utf-8")

    def embed(match):
        font = (ROOT / "fonts" / match.group(1)).read_bytes()
        data = b64encode(font).decode("ascii")
        return f'url("data:font/woff2;base64,{data}")'

    css, count = re.subn(r'url\("\./(ClearCoast-[A-Za-z]+\.woff2)"\)', embed, css)
    link = '<link rel="stylesheet" href="fonts/clear-coast.css">'
    if count != 4 or html.count(link) != 1:
        raise ValueError("Expected one family stylesheet with four local webfonts")
    standalone = html.replace(link, f"<style>\n{css}</style>")
    style_link = '<link rel="stylesheet" href="specimen.css">'
    script_tag = '<script defer src="specimen.js"></script>'
    download = 'href="fonts/ClearCoast-Desktop.zip"'
    for fragment in (style_link, script_tag, download, "</body>"):
        if standalone.count(fragment) != 1:
            raise ValueError(f"Expected one occurrence of {fragment}")
    styles = (ROOT / "specimen.css").read_text(encoding="utf-8")
    script = (ROOT / "specimen.js").read_text(encoding="utf-8")
    desktop = b64encode((ROOT / "fonts/ClearCoast-Desktop.zip").read_bytes()).decode("ascii")
    standalone = standalone.replace(style_link, f"<style>\n{styles}</style>")
    # An inline script cannot be deferred, so place it after the page markup.
    standalone = standalone.replace(script_tag, "").replace("</body>", f"<script>\n{script}</script>\n</body>")
    standalone = standalone.replace(download, f'href="data:application/zip;base64,{desktop}"')
    entry = ZipInfo("ClearCoast-Specimen.html", (2026, 11, 28, 0, 0, 0))
    entry.create_system = 3
    entry.external_attr = 0o100644 << 16
    with ZipFile(ROOT / "ClearCoast-Specimen.zip", "w") as bundle:
        bundle.writestr(entry, standalone.encode("utf-8"), compress_type=ZIP_DEFLATED)


if __name__ == "__main__":
    build()
