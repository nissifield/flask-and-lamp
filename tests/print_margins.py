"""Check the visible bounds of every published sheet with Poppler and Ghostscript."""
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
CLEARANCE_PT = 14


def inspect(path):
    info = subprocess.check_output(
        ["pdfinfo", "-f", "1", "-l", "99999", str(path)], text=True)
    count = int(re.search(r"^Pages:\s+(\d+)", info, re.M)[1])
    sizes = re.findall(r"Page\s+\d+ size:\s+([\d.]+) x ([\d.]+) pts", info)
    scan = subprocess.run(
        ["gs", "-q", "-dBATCH", "-dNOPAUSE", "-dSAFER", "-dUseCropBox",
         "-sDEVICE=bbox", "-r300", str(path)], capture_output=True, check=True, text=True)
    boxes = re.findall(r"^%%HiResBoundingBox: (.*)", scan.stderr, re.M)
    assert count == len(boxes) == len(sizes) and count > 0, path
    for number, (size, box) in enumerate(zip(sizes, boxes, strict=True), 1):
        width, height = map(float, size)
        left, bottom, right, top = map(float, box.split())
        assert right > left and top > bottom, (path, number, "blank")
        edges = (left, bottom, width - right, height - top)
        assert min(edges) >= CLEARANCE_PT, (path, number, "near edge", edges)
    return count


if __name__ == "__main__":
    paths = sorted((ROOT / "materials").rglob("*.pdf"))
    assert paths
    pages = sum(inspect(path) for path in paths)
    print(f"{len(paths)} files, {pages} nonblank pages with at least {CLEARANCE_PT} pt clearance")
