"""Preserve an existing actual_predicted SVG's data and simplify only its x-axis ticks.

Input source: ai-course-datasets textbook_extensions/20261016/ch06/body/
results/sec_07_main/ch06_actual_vs_predicted.svg, commit
4e0529fab2e8e785efec47ed5b633640f13f18b5.
Requires lxml, Pillow and the Inkscape CLI. No fitting or new data generation.
"""
from pathlib import Path
import argparse, hashlib, json, subprocess
from lxml import etree as ET
from PIL import Image

NS = {"s": "http://www.w3.org/2000/svg"}
DROP = ["xtick_2", "xtick_4", "xtick_6", "xtick_8"]

def main(source, output):
    output.mkdir(parents=True, exist_ok=True)
    original = ET.parse(str(source))
    edited = ET.parse(str(source))
    points = lambda root: [(u.get("x"), u.get("y"), u.get("style"))
                          for u in root.xpath("//s:g[@id='PathCollection_1']//s:use", namespaces=NS)]
    before = points(original)
    assert len(before) == 180
    for name in DROP:
        nodes = edited.xpath(f"//s:g[@id='{name}']", namespaces=NS)
        assert len(nodes) == 1
        nodes[0].getparent().remove(nodes[0])
    svg = output / "actual_predicted_ticks_readable.svg"
    edited.write(str(svg), encoding="utf-8", xml_declaration=True)
    parsed = ET.parse(str(svg))
    assert points(parsed) == before
    labels = parsed.xpath("//s:g[starts-with(@id,'xtick_')]//s:text/text()", namespaces=NS)
    assert labels == ["50000", "150000", "250000", "350000", "450000"]
    # Exclude the four intended nodes; all other SVG content must remain identical.
    for name in DROP:
        node = original.xpath(f"//s:g[@id='{name}']", namespaces=NS)[0]
        node.getparent().remove(node)
    assert ET.tostring(original, method="c14n") == ET.tostring(parsed, method="c14n")
    png = output / "actual_predicted_ticks_readable.png"
    subprocess.run(["inkscape", str(svg), "--export-type=png", f"--export-filename={png}",
                    "--export-width=3720", "--export-height=2232",
                    "--export-background=white", "--export-background-opacity=1"], check=True, capture_output=True)
    with Image.open(png) as image:
        assert image.size == (3720, 2232)
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    checks = {"scatter_points": 180, "scatter_coordinates_and_styles_identical": True,
              "all_svg_content_except_four_tick_groups_identical": True,
              "tick_labels": labels, "data_scale_changed": False,
              "insert_inches": [6.2, 3.72], "pixel_dimensions": [3720, 2232],
              "effective_dpi_at_insert_size": [600, 600],
              "source_sha256": sha(source), "svg_sha256": sha(svg), "png_sha256": sha(png),
              "model_refitting": False, "new_performance_measurements": False}
    (output / "figure_verification.json").write_text(json.dumps(checks, indent=2))
    print(json.dumps(checks))

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    main(args.source, args.output)

