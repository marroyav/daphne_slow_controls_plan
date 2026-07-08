#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from pathlib import Path
from typing import Any


DEFAULT_VIEWS = ["overview", "hierarchy", "network", "control", "power_protection", "mapping", "all"]

VIEW_LABELS = {
    "overview": "Overview",
    "hierarchy": "Hierarchy",
    "network": "Network",
    "control": "Control And Publishing",
    "power_protection": "Power And Protection",
    "mapping": "HWDB And Detector Mapping",
    "all": "All Relations",
}

CATEGORY_STYLE = {
    "test_stand": ("box", "#e8f1ff", "#3b6ea8"),
    "rack": ("box3d", "#fff2cc", "#a87500"),
    "server": ("box", "#e6f4ea", "#3d8b5f"),
    "network": ("folder", "#ede7f6", "#6d5a8d"),
    "power": ("box", "#ffe0d2", "#cf6747"),
    "protection": ("hexagon", "#ffe0e4", "#b34b60"),
    "electronics": ("component", "#d9edf7", "#4c8fb0"),
    "sensor": ("ellipse", "#fff5cc", "#c99700"),
    "software": ("tab", "#e7f4ff", "#3f87b5"),
    "database": ("cylinder", "#dbeafe", "#4379b2"),
    "service": ("tab", "#e7f4ff", "#3f87b5"),
    "detector_context": ("box", "#e9edf2", "#5b6675"),
}

EDGE_COLOR = {
    "contains": "#555555",
    "connects_to": "#7b61ff",
    "bridges_to": "#11875d",
    "publishes_to": "#11875d",
    "uses_protocol": "#11875d",
    "powers": "#cf6747",
    "monitors": "#2f80a8",
    "protects": "#b34b60",
    "trips": "#b34b60",
    "permits": "#b34b60",
    "inhibits": "#b34b60",
    "maps_to": "#6b7280",
    "configures": "#6b7280",
}


def main() -> int:
    parser = argparse.ArgumentParser(description="Render FD2-VD VST structure graphs.")
    parser.add_argument("--vst-dir", default="vst_structure", help="VST structure directory.")
    parser.add_argument("--output-dir", default=None, help="Output directory. Defaults to <vst-dir>/graphs.")
    parser.add_argument("--views", default=",".join(DEFAULT_VIEWS), help="Comma-separated graph views.")
    args = parser.parse_args()

    vst_dir = Path(args.vst_dir)
    output_dir = Path(args.output_dir) if args.output_dir else vst_dir / "graphs"
    views = [view.strip() for view in args.views.split(",") if view.strip()]

    model = load_vst_model(vst_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    dot_available = shutil.which("dot") is not None
    for view in views:
        if view not in VIEW_LABELS:
            raise SystemExit(f"Unknown view '{view}'. Expected one of: {', '.join(VIEW_LABELS)}")
        relations = [relation for relation in model["relations"] if relation_matches(relation, view)]
        if not relations:
            print(f"skip {view}: no matching relations")
            continue

        dot_text = render_dot_source(model, view, relations)
        dot_path = output_dir / f"fd2_vd_vst_{view}.dot"
        svg_path = output_dir / f"fd2_vd_vst_{view}.svg"
        dot_path.write_text(dot_text, encoding="utf-8")
        print(f"wrote {dot_path}")

        if dot_available:
            subprocess.run(["dot", "-Tsvg", str(dot_path), "-o", str(svg_path)], check=True)
            print(f"wrote {svg_path}")
        else:
            print("dot not found; wrote DOT source only")

    return 0


def load_vst_model(vst_dir: Path) -> dict[str, Any]:
    systems_path = vst_dir / "records" / "fd2_vd_vst_systems.json"
    relations_path = vst_dir / "records" / "fd2_vd_vst_relations.json"
    systems_payload = json.loads(systems_path.read_text(encoding="utf-8"))
    relations_payload = json.loads(relations_path.read_text(encoding="utf-8"))

    nodes: dict[str, dict[str, Any]] = {}
    for system in systems_payload["systems"]:
        for obj in system["objects"]:
            nodes[obj["key"]] = {
                "key": obj["key"],
                "label": obj["name"],
                "object_type": obj["object_type"],
                "system": system["name"],
                "category": system["category"],
                "description": obj.get("description", ""),
            }

    missing = sorted(
        endpoint
        for relation in relations_payload["relations"]
        for endpoint in (relation["source"], relation["target"])
        if endpoint not in nodes
    )
    if missing:
        raise SystemExit(f"Relations reference unknown VST objects: {', '.join(missing)}")

    return {
        "package": systems_payload["package"],
        "nodes": nodes,
        "relations": relations_payload["relations"],
    }


def relation_matches(relation: dict[str, Any], view: str) -> bool:
    if view == "all":
        return True
    tags = set(relation.get("view_tags", []))
    if view == "power_protection":
        return bool(tags & {"power", "protection"})
    if view == "control":
        return bool(tags & {"control", "publishing"})
    return view in tags


def render_dot_source(model: dict[str, Any], view: str, relations: list[dict[str, Any]]) -> str:
    nodes_by_key = model["nodes"]
    included = sorted({key for relation in relations for key in (relation["source"], relation["target"])})
    clusters: dict[str, list[dict[str, Any]]] = {}
    for key in included:
        node = nodes_by_key[key]
        clusters.setdefault(node["system"], []).append(node)

    title = f"FD2-VD Slow Controls VST - {VIEW_LABELS[view]}"
    lines = [
        "digraph VSTStructure {",
        "  graph [",
        "    rankdir=LR,",
        "    splines=true,",
        "    overlap=false,",
        "    bgcolor=\"white\",",
        "    pad=\"0.25\",",
        "    nodesep=\"0.45\",",
        "    ranksep=\"0.75\",",
        f"    label={dot_string(title)},",
        "    labelloc=\"t\",",
        "    labeljust=\"l\",",
        "    fontname=\"Arial\",",
        "    fontsize=22,",
        "    fontcolor=\"#111827\"",
        "  ];",
        "  node [fontname=\"Arial\", fontsize=10, margin=\"0.12,0.08\", style=\"filled\", penwidth=1.2];",
        "  edge [fontname=\"Arial\", fontsize=9, arrowsize=0.75, penwidth=1.2, color=\"#4b5563\", fontcolor=\"#374151\"];",
        "",
    ]

    for index, (system_name, system_nodes) in enumerate(sorted(clusters.items())):
        fill = "#f9fafb" if index % 2 == 0 else "#f3f4f6"
        lines.extend(
            [
                f"  subgraph cluster_{safe_id(system_name)} {{",
                f"    label={dot_string(system_name)};",
                "    style=\"rounded,filled\";",
                "    color=\"#d1d5db\";",
                f"    fillcolor=\"{fill}\";",
                "    fontname=\"Arial\";",
                "    fontsize=13;",
                "    fontcolor=\"#111827\";",
            ]
        )
        for node in sorted(system_nodes, key=lambda item: item["label"]):
            lines.append(f"    {dot_string(node['key'])} [{node_attrs(node)}];")
        lines.append("  }")
        lines.append("")

    for relation in relations:
        lines.append(
            f"  {dot_string(relation['source'])} -> {dot_string(relation['target'])} [{edge_attrs(relation)}];"
        )
    lines.append("}")
    return "\n".join(lines) + "\n"


def node_attrs(node: dict[str, Any]) -> str:
    shape, fill, color = CATEGORY_STYLE.get(node["category"], ("box", "#f9fafb", "#6b7280"))
    attrs = {
        "label": node["label"],
        "tooltip": node["description"] or node["label"],
        "shape": shape,
        "fillcolor": fill,
        "color": color,
        "fontcolor": "#111827",
    }
    return attrs_to_dot(attrs)


def edge_attrs(relation: dict[str, Any]) -> str:
    label = relation["type"].replace("_", " ")
    if relation.get("protocol"):
        label = f"{label}\\n{relation['protocol']}"
    attrs = {
        "label": label,
        "tooltip": relation.get("description", label),
        "color": EDGE_COLOR.get(relation["type"], "#4b5563"),
        "fontcolor": "#374151",
    }
    if relation.get("cardinality"):
        attrs["xlabel"] = relation["cardinality"]
    if relation["type"] in {"bridges_to", "publishes_to", "uses_protocol", "connects_to", "powers"}:
        attrs["style"] = "dashed"
    if relation["type"] in {"protects", "trips", "inhibits"}:
        attrs["penwidth"] = "1.8"
    return attrs_to_dot(attrs)


def attrs_to_dot(attrs: dict[str, str]) -> str:
    return ", ".join(f"{key}={dot_string(str(value))}" for key, value in attrs.items())


def dot_string(value: str) -> str:
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


def safe_id(value: str) -> str:
    return "".join(char if char.isalnum() else "_" for char in value)


if __name__ == "__main__":
    raise SystemExit(main())
