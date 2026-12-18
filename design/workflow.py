"""Package the published static diagram for offline viewing or printing."""
import argparse
from base64 import b64encode
from pathlib import Path

ART = Path(__file__).resolve().parents[1] / "deliverables" / "RepliScope-Architecture-v5.png"
TITLE = "RepliScope | Reproduction, diagnosis and verification"


def html_page():
    data = b64encode(ART.read_bytes()).decode("ascii")
    return f"""<!doctype html>
<html lang="en"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{TITLE}</title>
<style>
html,body{{margin:0;background:#fff}}
main{{margin:auto;max-width:1600px}}
img{{display:block;width:100%;height:auto}}
@page{{size:800pt 525pt;margin:0}}
@media print{{main{{max-width:none}}}}
</style></head><body>
<main><img width="3200" height="2100"
alt="RepliScope locks the plan before scoring 60 Fig. 3a estimates. The reviewer tests discrepancies. A later SQL audit and separate readings of each citation band check a claim."
src="data:image/png;base64,{data}"></main>
</body></html>
"""


def print_page(dest):
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfgen.canvas import Canvas

    size = (800, 525)
    pdf = Canvas(str(dest), pagesize=size, invariant=1, pageCompression=1)
    pdf.setAuthor("RepliScope")
    pdf.setTitle(TITLE)
    pdf.setSubject("Fig. 3a investigation, SQL claim audit and citation-band readings")
    pdf.drawImage(ImageReader(str(ART)), 0, 0, width=size[0], height=size[1])
    pdf.showPage()
    pdf.save()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", nargs="?", type=Path, default=ART.with_name("workflow.html"))
    dest = parser.parse_args().output
    if dest.suffix.lower() not in (".pdf", ".html"):
        parser.error("Choose an HTML or PDF file")
    dest.parent.mkdir(exist_ok=True, parents=True)
    if dest.suffix.lower() == ".pdf":
        print_page(dest)
    else:
        dest.write_bytes(html_page().encode("utf-8"))


if __name__ == "__main__":
    main()
