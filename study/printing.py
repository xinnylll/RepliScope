"""Assemble PDFs without changing the original reports on disk."""
import re

from pypdf import PdfReader, PdfWriter
from scope.layout import L, R, INK, DIM, width


# Match only the right-aligned counter drawn by scope.layout.Page.begin.
# Keep the original text operators everywhere else, including section headings.
_COUNTER = re.compile(
    rb"(?m)^BT 1 0 0 1 [0-9.]+ (30\.[0-9]+ Tm /\S+ 8\.5 Tf 10\.2 TL )"
    rb"\(\d{2}    /    \d{2}\) Tj T\* ET$"
)


def _number_page(page, number, total):
    """Replace the counter on a writer's page, leaving no hidden local number."""
    label = f"{number}    /    {total}"
    left = R - width(label, 8.5, "VB")
    content = page.get_contents()
    data, count = _COUNTER.subn(
        lambda match: (f"BT 1 0 0 1 {left:.3f} ".encode("ascii") + match[1]
                       + f"({label}) Tj T* ET".encode("ascii")),
        content.get_data() if content is not None else b"",
    )
    if count != 1:
        raise ValueError(f"Expected one footer counter on page {number}, found {count}")
    content.set_data(data)
    page.replace_contents(content.flate_encode())


def bind(path, title, parts, *, continuous=False):
    writer = PdfWriter()
    for label, file in parts:
        writer.append(PdfReader(file), outline_item=label, import_outline=False)
    if continuous:
        for number, page in enumerate(writer.pages, 1):
            _number_page(page, number, len(writer.pages))
    writer.add_metadata({"/Title": title, "/Author": "RepliScope"})
    with path.open("xb") as stream:
        writer.write(stream)
    return len(writer.pages)


def lattice(page, rows, top, bottom, ticks, keys, *, left=L+31, right=R-10):
    x = lambda i: left + (right-left)*i/(len(rows)-1)
    y = lambda v: bottom - (bottom-top)*(v-ticks[0])/(ticks[-1]-ticks[0])
    for tick in ticks:
        page.line(left, y(tick), right, y(tick))
        page.txt(left-7, y(tick)+3, f"{tick:g}", 8, "VS", DIM, "right")
    for i, row in enumerate(rows):
        page.txt(x(i), bottom+15, row["team"], 8.5, "VS", DIM, "center")
    for field, color, marker in keys:
        for i, row in enumerate(rows):
            yy = y(row[field])
            if i:
                page.line(x(i-1), y(rows[i-1][field]), x(i), yy, color, 1.6)
            if marker == "square":
                page.rect(x(i)-2.4, yy-2.4, 4.8, 4.8, color)
            else:
                page.dot(x(i), yy, color, 2.5)
    page.txt((left+right)/2, bottom+32, "Authors per article", 9, "VB", INK, "center")
