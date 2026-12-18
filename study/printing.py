"""Shared PDF assembly. Each independently receipted section retains its numbering."""
from pypdf import PdfReader, PdfWriter
from scope.layout import L, R, INK, DIM


def bind(path, title, parts):
    writer = PdfWriter()
    for label, file in parts:
        writer.append(PdfReader(file), outline_item=label, import_outline=False)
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
