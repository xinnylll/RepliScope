"""Render the exact outcomes from the original, closed 20-packet study."""
from pathlib import Path

from replay_checks import ARMS, cases

FILE = Path("deliverables/RepliScope-Cases.svg")
INK, MUTED, TEAL, RUST = "#142f42", "#4a6170", "#006c60", "#a44319"


def render():
    data = cases(Path("."))
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1060 286" role="img" aria-labelledby="title desc">',
             '<title id="title">Exact grades by method and pair</title>',
             '<desc id="desc">Each pair has a clean packet on the left and a planted discrepancy on the right. '
             'A check mark means pass. A cross means miss.</desc>',
             '<rect width="1060" height="286" fill="white"/>',
             '<g font-family="Segoe UI,Arial,sans-serif" fill="#142f42">']

    def text(x, y, value, size=16, color=INK, weight=400, anchor="start"):
        parts.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" fill="{color}" '
                     f'font-weight="{weight}" font-size="{size}">{value}</text>')

    text(24, 34, "Twenty cases in ten matched pairs", 24, INK, 650)
    text(24, 61, "Each pair shows the clean case on the left and the changed case on the right.", 17, MUTED)
    for x, label, yes in ((828, "Pass", True), (932, "Miss", False)):
        tile(parts, x, 23, yes)
        text(x+33, 41, label, 17)
    for j in range(10):
        x = 184+j*73
        if j>=8:
            parts.append(f'<rect x="{x-6}" y="78" width="71" height="158" fill="#f1f3f6"/>')
        text(x+29, 100, f"{j+1:02d}", 16, MUTED, 650, "middle")
    text(24, 100, "Method", 15, MUTED, 600)
    text(983, 100, "Exact", 15, MUTED, 600, "middle")
    for row, (arm,label) in enumerate(zip(ARMS, ("Rules","First pass","Reviewed"))):
        y = 114+row*44
        parts.append(f'<path d="M24 {y-6}H1036" stroke="#d7e1e4"/>')
        text(24, y+20, label, 19, INK, 600)
        for case in data["cases"]:
            x = 184+(case["pair"]-1)*73 + int(case["different"])*31
            tile(parts, x, y, case["outcomes"][arm]["exact"])
        summary=data["scores"][arm]
        text(983, y+20, f'{summary["exact"]} / {summary["n"]}', 20, INK, 650, "middle")
    parts.append('<path d="M24 241H1036" stroke="#c7d5d9"/>')
    delta = data["changes"]
    text(24, 268, f'After review, {len(delta["gained"])} cases moved from miss to pass '
                  f'and {len(delta["lost"])} from pass to miss.', 17, INK, 600)
    text(1036, 268, "Pairs 09 and 10 use paraphrases.", 16, MUTED, 400, "end")
    parts.extend(["</g>", "</svg>"])
    return "\n".join(parts)+"\n"


def tile(parts, x, y, passed):
    bg, stroke = ("#daf0e9",TEAL) if passed else ("#fce9df",RUST)
    mark = "M6 13l5 5L21 8" if passed else "M8 8l10 10M8 18L18 8"
    parts.append(f'<g transform="translate({x} {y})"><rect width="26" height="26" rx="4" '
                 f'fill="{bg}"/><path d="{mark}" fill="none" stroke="{stroke}" stroke-width="2.6" '
                 'stroke-linecap="round" stroke-linejoin="round"/></g>')


if __name__ == "__main__":
    FILE.write_text(render(), encoding="utf-8", newline="\n")
