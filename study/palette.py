"""Optional post-run check of a plotting assertion. No notebook execution or model calls."""
import argparse
import ast
import importlib.metadata
from pathlib import Path

from scope.materials import check_source
from scope.record import filehash, load, save
from scope.verify import require
from .check import BASE


def inspect(file):
    # Only literal arguments of the assignment in the original Fig. 3a plotting cell are used.
    import matplotlib as mpl
    from matplotlib.colors import to_hex
    doc = load(file)
    position = next(i for i,c in enumerate(doc["cells"]) if "".join(c["source"]).strip()=="# Figure 3a")
    cells = []
    for n, cell in enumerate(doc["cells"][position+1:],position+2):
        if cell["cell_type"]=="markdown":
            break
        if "get_cmap" in "".join(cell["source"]):
            cells.append((n, ast.parse("".join(cell["source"]))))
    require(len(cells)==1,"Choose a unique plotting cell")
    n, tree = cells[0]
    assignment, = [node for node in tree.body if isinstance(node,ast.Assign) and
                   isinstance(node.value,ast.Call) and ast.unparse(node.value.func)=="cm.get_cmap"]
    name, slots = [ast.literal_eval(arg) for arg in assignment.value.args]
    loop, = [node for node in tree.body if isinstance(node,ast.For)]
    label = ast.unparse(assignment.targets[0])
    require(any(isinstance(call,ast.Call) and ast.unparse(call.func)==label and
                isinstance(call.args[0],ast.Name) and call.args[0].id==loop.target.id
                for call in ast.walk(loop)), "Unknown color assignment")
    levels = ast.literal_eval(loop.iter)
    cmap = mpl.colormaps.get_cmap(name).resampled(slots)
    def linear(x):
        return x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4
    rows = []
    for level in levels:
        red, green, blue = map(float, cmap(level)[:3])
        light = .2126*linear(red)+.7152*linear(green)+.0722*linear(blue)
        rows.append(dict(index=level, hex=to_hex(cmap(level)), luminance=round(light,6)))
    return dict(kind="post-run verification of renderer behavior", cell=n, line=assignment.lineno,
                notebook=filehash(file), matplotlib=importlib.metadata.version("matplotlib"),
                name=name, slots=slots, entries=rows,
                documentation="https://matplotlib.org/stable/gallery/color/colormap_reference.html")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data",type=Path,required=True)
    p.add_argument("--out",type=Path)
    a=p.parse_args()
    observed=inspect(check_source(a.data,"wu.ipynb"))
    if a.out:
        save(a.out,observed)
    else:
        require(observed==load(BASE/"deliverables/study/palette.json"),"Palette verification differs")
    print(observed)
