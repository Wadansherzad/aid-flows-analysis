"""Step 12: build the final PDF guides in docs/final/ from HTML templates in docs/final/src/.

Why a build script: code in the PDFs is copied from the real project files at build time,
so the guides can never show code that differs from the repository.

Placeholders in a template:
  {{code:PATH:START-END}}  -> lines START..END of PATH (e.g. sql/02_clean.sql:6-26), as a code block
  {{dax:MEASURE NAME}}     -> that measure's code block from dashboard/dax_measures.md
  {{img:PATH|CAPTION}}     -> an image from the project with a caption
  {{css}}                  -> the shared stylesheet (src/style.css)
The HTML is printed to PDF with Microsoft Edge in headless mode (no extra Python packages needed).

Run from the project root:  python docs/final/build_pdfs.py [name ...]   (default: all templates)
"""
from pathlib import Path
import html, re, subprocess, sys

ROOT = Path(__file__).resolve().parents[2]
SRC, BUILD, OUT = ROOT / "docs/final/src", ROOT / "docs/final/build", ROOT / "docs/final"
EDGE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")


def code_block(path: str, start: int, end: int) -> str:
    lines = (ROOT / path).read_text(encoding="utf-8").splitlines()
    assert 1 <= start <= end <= len(lines), f"{path}: lines {start}-{end} out of range (file has {len(lines)})"
    body = html.escape("\n".join(lines[start - 1:end]))
    lang = Path(path).suffix.lstrip(".")
    return f'<div class="code {lang}"><div class="src">{path} · lines {start}–{end}</div><pre>{body}</pre></div>'


def dax_block(name: str) -> str:
    text = (ROOT / "dashboard/dax_measures.md").read_text(encoding="utf-8")
    blocks = re.findall(r"```DAX\n(.*?)```", text, flags=re.S)
    hits = [b.strip() for b in blocks if b.strip().startswith(name + " =")]
    assert len(hits) == 1, f"DAX measure '{name}' found {len(hits)} times in dax_measures.md"
    return (f'<div class="code dax"><div class="src">dashboard/dax_measures.md · {html.escape(name)}</div>'
            f"<pre>{html.escape(hits[0])}</pre></div>")


def img_block(spec: str) -> str:
    path, _, caption = spec.partition("|")
    file = ROOT / path
    assert file.exists(), f"image not found: {path}"
    return f'<figure><img src="{file.as_uri()}"><figcaption>{caption}</figcaption></figure>'


def render(template: Path) -> str:
    text = template.read_text(encoding="utf-8")
    text = text.replace("{{css}}", (SRC / "style.css").read_text(encoding="utf-8"))
    text = re.sub(r"\{\{code:([^:}]+):(\d+)-(\d+)\}\}", lambda m: code_block(m[1], int(m[2]), int(m[3])), text)
    text = re.sub(r"\{\{dax:([^}]+)\}\}", lambda m: dax_block(m[1]), text)
    text = re.sub(r"\{\{img:([^}]+)\}\}", lambda m: img_block(m[1]), text)
    left = re.findall(r"\{\{[^}]*\}\}", text)
    assert not left, f"unresolved placeholders: {left}"
    return text


def to_pdf(html_file: Path, pdf_file: Path) -> None:
    subprocess.run([str(EDGE), "--headless", "--disable-gpu", "--no-pdf-header-footer",
                    "--print-to-pdf-no-header", f"--print-to-pdf={pdf_file}", html_file.as_uri()],
                   check=True, capture_output=True, timeout=120)
    assert pdf_file.exists() and pdf_file.stat().st_size > 10_000, f"PDF not created: {pdf_file}"


if __name__ == "__main__":
    BUILD.mkdir(exist_ok=True)
    names = sys.argv[1:] or [p.stem for p in sorted(SRC.glob("*.html"))]
    for name in names:
        html_file = BUILD / f"{name}.html"
        html_file.write_text(render(SRC / f"{name}.html"), encoding="utf-8")
        pdf_file = OUT / f"{name}.pdf"
        pdf_file.unlink(missing_ok=True)
        to_pdf(html_file, pdf_file)
        print(f"{pdf_file.relative_to(ROOT)}  {pdf_file.stat().st_size / 1e3:,.0f} KB")
