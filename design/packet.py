"""Bind the unedited CLI report and the separate evaluation for a single-file handout."""
import argparse
from pathlib import Path
from pypdf import PdfReader, PdfWriter

from scope.record import digest, filehash, load
from scope.verify import require

CLI = Path("runs/release/report")
EVALUATION = Path("deliverables/RepliScope-Experiments.pdf")


def bind(output):
    pdf = CLI / "RepliScope-Fig2a.pdf"
    receipt = load(CLI / "publication.json")
    require(filehash(pdf) == receipt["pdf_sha256"] and
            digest(load(CLI.parent / "evidence/lock.json")) == receipt["plan"],
            "Unverified CLI publication")
    writer = PdfWriter()
    writer.add_metadata({"/Title": "RepliScope | Fig. 2a reproduction and agent evaluation",
                         "/Author": "RepliScope", "/Subject": "CLI report followed by the post-run evaluation"})
    originals = []
    for src, label in [(pdf, "Original CLI report"), (EVALUATION, "Agent evaluation")]:
        part = PdfReader(src)
        writer.append(part, outline_item=label)
        originals.extend(part.pages)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("xb") as stream:
        writer.write(stream)
    merged = PdfReader(output)
    require(len(merged.pages) == len(originals), "Page count mismatch")
    for page, original in zip(merged.pages, originals):
        require(page.get_contents().get_data() == original.get_contents().get_data() and
                page.extract_text() == original.extract_text(), "A page changed during assembly")
    print("Verified",len(merged.pages),"unchanged page streams and texts in",output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New path for the combined PDF")
    bind(parser.parse_args().output)
