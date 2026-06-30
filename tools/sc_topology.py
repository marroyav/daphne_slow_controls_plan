#!/usr/bin/env python3

from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any


DEFAULT_VIEWS = ["overview", "control", "network", "power", "protection", "all"]
ALLOWED_VIEWS = DEFAULT_VIEWS + ["hierarchy", "dependency", "cabling"]

VIEW_RELATIONS = {
    "hierarchy": {"contains"},
    "dependency": {"depends_on", "interfaces_with", "reads_out", "powers", "timed_by"},
    "cabling": {"connects_to"},
    "control": {
        "bridges_to",
        "controls",
        "exports_to",
        "feeds",
        "generates",
        "interfaces_with",
        "maps_to",
        "monitors",
        "publishes_to",
        "uses_protocol",
    },
    "network": {"connects_to", "hosts", "uses_protocol", "publishes_to"},
    "power": {"powers", "permits", "inhibits"},
    "protection": {"protects", "inhibits", "permits", "trips", "depends_on"},
}

RELATION_LABELS = {
    "bridges_to": "bridge",
    "connects_to": "connects",
    "controls": "controls",
    "depends_on": "depends",
    "exports_to": "exports",
    "feeds": "feeds",
    "generates": "generates",
    "hosts": "hosts",
    "inhibits": "inhibits",
    "interfaces_with": "interface",
    "maps_to": "maps",
    "monitors": "monitors",
    "permits": "permit",
    "powers": "power",
    "protects": "protects",
    "publishes_to": "publishes",
    "reads_out": "readout",
    "trips": "trip",
    "uses_protocol": "protocol",
}

CATEGORY_STYLES = {
    "bridge": {"shape": "component", "fillcolor": "#d9f0e5", "color": "#3a8a68", "fontcolor": "#0b2f25"},
    "calibration": {"shape": "box", "style": "rounded,filled", "fillcolor": "#efe2ff", "color": "#7b5bb4", "fontcolor": "#2b2445"},
    "data": {"shape": "note", "fillcolor": "#fff0bf", "color": "#d69a2d", "fontcolor": "#3f2a08"},
    "database": {"shape": "cylinder", "fillcolor": "#dbeafe", "color": "#4379b2", "fontcolor": "#0d2b3d"},
    "detector": {"shape": "box3d", "fillcolor": "#e9edf2", "color": "#5b6675", "fontcolor": "#17202a"},
    "electronics": {"shape": "box", "style": "rounded,filled", "fillcolor": "#d9edf7", "color": "#4c8fb0", "fontcolor": "#0d2b3d"},
    "hmi": {"shape": "tab", "fillcolor": "#e2f6f3", "color": "#2a9d8f", "fontcolor": "#0c3934"},
    "network": {"shape": "folder", "fillcolor": "#ede7f6", "color": "#6d5a8d", "fontcolor": "#2d2540"},
    "power": {"shape": "box", "style": "rounded,filled", "fillcolor": "#ffe0d2", "color": "#df704e", "fontcolor": "#4a1f12"},
    "rack": {"shape": "box", "style": "rounded,filled", "fillcolor": "#f4e5c4", "color": "#b48225", "fontcolor": "#4b3307"},
    "safety": {"shape": "hexagon", "fillcolor": "#ffe0e4", "color": "#bf5267", "fontcolor": "#4b1622"},
    "sensor": {"shape": "ellipse", "fillcolor": "#fff2cc", "color": "#c99700", "fontcolor": "#3f3000"},
    "software": {"shape": "box", "style": "rounded,filled", "fillcolor": "#e7f4ff", "color": "#3f87b5", "fontcolor": "#0d2b3d"},
    "system": {"shape": "box", "style": "rounded,filled", "fillcolor": "#08243a", "color": "#58c7e8", "fontcolor": "#ffffff"},
}

EDGE_STYLES = {
    "exports_to": {"color": "#f4c86f", "fontcolor": "#ffe6a3", "style": "dashed"},
    "feeds": {"color": "#f4c86f", "fontcolor": "#ffe6a3", "style": "dashed"},
    "generates": {"color": "#f4c86f", "fontcolor": "#ffe6a3", "style": "dashed"},
    "bridges_to": {"color": "#5eb98c", "fontcolor": "#a7e3c3", "style": "dashed"},
    "publishes_to": {"color": "#6ecbe8", "fontcolor": "#bdefff"},
    "uses_protocol": {"color": "#40c7f0", "fontcolor": "#9ee8ff", "style": "dotted"},
    "connects_to": {"color": "#e3a63b", "fontcolor": "#f4c86f", "style": "dashed"},
    "powers": {"color": "#df704e", "fontcolor": "#ffb39e", "style": "dashed"},
    "permits": {"color": "#df704e", "fontcolor": "#ffb39e"},
    "inhibits": {"color": "#ff6b7f", "fontcolor": "#ffb8c2", "penwidth": "1.8"},
    "protects": {"color": "#ff6b7f", "fontcolor": "#ffb8c2", "penwidth": "1.8"},
    "trips": {"color": "#ff6b7f", "fontcolor": "#ffb8c2", "penwidth": "1.8"},
}


def main() -> int:
    parser = argparse.ArgumentParser(description="Render slow-controls topology diagrams from JSON records.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    list_parser = subparsers.add_parser("list", help="List systems described by JSON files.")
    list_parser.add_argument("--input-dir", default="topology/systems", help="Directory containing topology JSON files.")

    render_parser = subparsers.add_parser("render", help="Render one JSON topology file.")
    render_parser.add_argument("--input", required=True, help="Input topology JSON file.")
    render_parser.add_argument("--view", default="overview", choices=ALLOWED_VIEWS, help="Diagram view to render.")
    render_parser.add_argument("--output-dir", default="build/slow_controls_topology", help="Output directory.")

    all_parser = subparsers.add_parser("render-all", help="Render all JSON topology files.")
    all_parser.add_argument("--input-dir", default="topology/systems", help="Directory containing topology JSON files.")
    all_parser.add_argument("--output-dir", default="build/slow_controls_topology", help="Output directory.")
    all_parser.add_argument("--views", default=",".join(DEFAULT_VIEWS), help="Comma-separated list of views.")

    publish_parser = subparsers.add_parser("publish", help="Publish a static HTML5 diagram site.")
    publish_parser.add_argument("--input-dir", default="topology/systems", help="Directory containing topology JSON files.")
    publish_parser.add_argument("--output-dir", default="docs", help="Output directory for the static site.")
    publish_parser.add_argument("--views", default=",".join(DEFAULT_VIEWS), help="Comma-separated list of views.")

    args = parser.parse_args()
    if args.command == "list":
        for path in topology_paths(Path(args.input_dir)):
            model = load_model(path)
            print(f"{model['system']['key']}: {model['system']['name']} ({path})")
        return 0
    if args.command == "render":
        render_one(load_model(Path(args.input)), args.view, Path(args.output_dir))
        return 0
    if args.command == "render-all":
        views = [view.strip() for view in args.views.split(",") if view.strip()]
        for path in topology_paths(Path(args.input_dir)):
            model = load_model(path)
            for view in views:
                render_one(model, view, Path(args.output_dir))
        return 0
    if args.command == "publish":
        views = [view.strip() for view in args.views.split(",") if view.strip()]
        publish_site(Path(args.input_dir), Path(args.output_dir), views)
        return 0
    return 1


def topology_paths(input_dir: Path) -> list[Path]:
    paths = sorted(input_dir.rglob("*.json"))
    if not paths:
        raise SystemExit(f"No JSON files found under {input_dir}")
    return paths


def load_model(path: Path) -> dict[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise SystemExit(f"{path}: invalid JSON: {exc}") from exc

    if "system" in payload and "nodes" in payload and "relations" in payload:
        model = normalize_native_model(payload, path)
    elif "records" in payload and "relations" in payload:
        model = normalize_hwdb_export(payload, path)
    else:
        raise SystemExit(f"{path}: expected native topology JSON or hardware-database published JSON")

    validate_model(model, path)
    return model


def normalize_native_model(payload: dict[str, Any], path: Path) -> dict[str, Any]:
    system = dict(payload["system"])
    if "key" not in system or "name" not in system:
        raise SystemExit(f"{path}: system requires key and name")

    nodes = [dict(node) for node in payload.get("nodes", [])]
    if not any(node.get("key") == system["key"] for node in nodes):
        nodes.insert(
            0,
            {
                "key": system["key"],
                "label": system["name"],
                "category": "system",
                "scope": "System",
                "url": system.get("url"),
            },
        )

    relations = [dict(relation) for relation in payload.get("relations", [])]
    return {
        "schema_version": payload.get("schema_version", 1),
        "system": system,
        "nodes": nodes,
        "relations": relations,
        "sources": payload.get("sources", {}),
    }


def normalize_hwdb_export(payload: dict[str, Any], path: Path) -> dict[str, Any]:
    system_payload = payload.get("system") or {}
    system = {
        "key": system_payload.get("key", path.stem),
        "name": system_payload.get("name", path.stem.replace("_", " ").title()),
        "detector": system_payload.get("detector"),
        "source": system_payload.get("source_key"),
    }

    nodes: list[dict[str, Any]] = []
    for record in payload.get("records", []):
        kind = record.get("kind")
        if kind not in {"system", "subsystem", "component"}:
            continue
        category = record.get("category")
        if kind == "subsystem":
            category = "software" if category == "subsystem" else category
        nodes.append(
            {
                "key": record["key"],
                "label": record.get("label", record["key"]),
                "category": map_hwdb_category(category),
                "scope": record.get("subsystem_label") or record.get("kind_label") or "HWDB Export",
                "source": record.get("source_key"),
            }
        )

    relations: list[dict[str, Any]] = []
    for relation in payload.get("relations", []):
        relations.append(
            {
                "source": relation["source_node"],
                "target": relation["target_node"],
                "type": relation.get("relation_type", relation.get("category", "interfaces_with")),
                "label": relation.get("category"),
                "cardinality": relation.get("cardinality"),
                "tags": relation.get("tags", []),
                "source_ref": relation.get("source_key"),
            }
        )
    return {"schema_version": 1, "system": system, "nodes": nodes, "relations": relations, "sources": payload.get("sources", {})}


def map_hwdb_category(category: str | None) -> str:
    if category in {"electronics", "cable", "fiber", "sensor", "interface"}:
        return category
    if category == "hardware":
        return "detector"
    return "software"


def validate_model(model: dict[str, Any], path: Path) -> None:
    seen: set[str] = set()
    for node in model["nodes"]:
        key = node.get("key")
        if not key:
            raise SystemExit(f"{path}: node missing key")
        if key in seen:
            raise SystemExit(f"{path}: duplicate node key {key}")
        seen.add(key)

    for relation in model["relations"]:
        for endpoint in ("source", "target"):
            key = relation.get(endpoint)
            if not key:
                raise SystemExit(f"{path}: relation missing {endpoint}")
            if key not in seen:
                model["nodes"].append(
                    {
                        "key": key,
                        "label": key.split(".")[-1].replace("_", " ").title(),
                        "category": "software",
                        "scope": "Unresolved Export Nodes",
                    }
                )
                seen.add(key)


def render_one(model: dict[str, Any], view: str, output_dir: Path) -> None:
    relations = [relation for relation in model["relations"] if relation_matches(relation, view)]
    if not relations:
        print(f"skipped {model['system']['key']} {view}: no matching relations", file=sys.stderr)
        return

    output_dir.mkdir(parents=True, exist_ok=True)
    stem = f"{model['system']['key']}_{view}"
    dot_text = to_graphviz(model, view, relations)
    dot_path = output_dir / f"{stem}.dot"
    svg_path = output_dir / f"{stem}.svg"
    pdf_path = output_dir / f"{stem}.pdf"

    dot_path.write_text(dot_text, encoding="utf-8")
    svg_path.write_text(responsive_svg(render_dot(dot_text, "svg").decode("utf-8")), encoding="utf-8")
    pdf_path.write_bytes(render_dot(dot_text, "pdf"))
    print(f"wrote {svg_path}")
    print(f"wrote {pdf_path}")


def publish_site(input_dir: Path, output_dir: Path, views: list[str]) -> None:
    models = [load_model(path) for path in topology_paths(input_dir)]
    output_dir.mkdir(parents=True, exist_ok=True)

    assets_dir = output_dir / "assets"
    diagrams_dir = output_dir / "diagrams"
    dot_dir = output_dir / "dot"
    pdf_dir = output_dir / "pdf"
    views_dir = output_dir / "views"
    data_dir = output_dir / "data"
    for path in (assets_dir, diagrams_dir, dot_dir, pdf_dir, views_dir, data_dir):
        path.mkdir(parents=True, exist_ok=True)

    copy_logo_assets(assets_dir)

    published: list[dict[str, Any]] = []
    for model in models:
        system_items: list[dict[str, Any]] = []
        for view in views:
            item = publish_view(model, view, diagrams_dir, dot_dir, pdf_dir, views_dir)
            if item is not None:
                system_items.append(item)
        published.append(
            {
                "system": model["system"],
                "sources": model.get("sources", {}),
                "views": system_items,
                "stats": topology_stats(model),
            }
        )

    generated = datetime.now().strftime("%Y-%m-%d %H:%M")
    (assets_dir / "topology.css").write_text(site_css(), encoding="utf-8")
    (assets_dir / "viewer.js").write_text(viewer_js(), encoding="utf-8")
    (data_dir / "topology-index.json").write_text(json.dumps({"generated": generated, "systems": published}, indent=2), encoding="utf-8")
    (output_dir / "index.html").write_text(index_html(published, generated), encoding="utf-8")

    print(f"wrote {output_dir / 'index.html'}")


def publish_view(
    model: dict[str, Any],
    view: str,
    diagrams_dir: Path,
    dot_dir: Path,
    pdf_dir: Path,
    views_dir: Path,
) -> dict[str, Any] | None:
    relations = [relation for relation in model["relations"] if relation_matches(relation, view)]
    if not relations:
        return None

    system_key = model["system"]["key"]
    stem = f"{system_key}_{view}"
    dot_text = to_graphviz(model, view, relations)
    svg_text = responsive_svg(render_dot(dot_text, "svg").decode("utf-8"))

    dot_path = dot_dir / f"{stem}.dot"
    svg_path = diagrams_dir / f"{stem}.svg"
    pdf_path = pdf_dir / f"{stem}.pdf"
    page_path = views_dir / f"{stem}.html"

    dot_path.write_text(dot_text, encoding="utf-8")
    svg_path.write_text(svg_text, encoding="utf-8")
    pdf_path.write_bytes(render_dot(dot_text, "pdf"))

    item = {
        "system_key": system_key,
        "system_name": model["system"]["name"],
        "view": view,
        "title": f"{model['system']['name']} - {view_title(view)}",
        "description": view_description(view),
        "svg": f"diagrams/{svg_path.name}",
        "dot": f"dot/{dot_path.name}",
        "pdf": f"pdf/{pdf_path.name}",
        "page": f"views/{page_path.name}",
        "relation_count": len(relations),
        "node_count": len(nodes_for_relations(model, relations)),
    }
    page_path.write_text(view_html(item), encoding="utf-8")
    return item


def relation_matches(relation: dict[str, Any], view: str) -> bool:
    if view == "all":
        return True
    tags = set(relation.get("tags", []))
    if view in tags:
        return True
    if view == "overview":
        return "overview" in tags
    return relation.get("type") in VIEW_RELATIONS.get(view, set())


def nodes_for_relations(model: dict[str, Any], relations: list[dict[str, Any]]) -> set[str]:
    nodes = {model["system"]["key"]}
    for relation in relations:
        nodes.add(relation["source"])
        nodes.add(relation["target"])
    return nodes


def topology_stats(model: dict[str, Any]) -> dict[str, int]:
    return {
        "nodes": len(model["nodes"]),
        "relations": len(model["relations"]),
        "sources": len(model.get("sources", {})),
    }


def to_graphviz(model: dict[str, Any], view: str, relations: list[dict[str, Any]]) -> str:
    node_by_key = {node["key"]: node for node in model["nodes"]}
    included = {model["system"]["key"]}
    for relation in relations:
        included.add(relation["source"])
        included.add(relation["target"])

    clusters: dict[str, list[dict[str, Any]]] = {}
    for key in sorted(included, key=lambda item: node_by_key[item].get("label", item)):
        node = node_by_key[key]
        clusters.setdefault(node.get("scope") or "Unscoped", []).append(node)

    title = f"{model['system']['name']} - {view.title()} View"
    lines = [
        "digraph SlowControlsTopology {",
        '  graph [',
        '    rankdir=LR,',
        '    splines=true,',
        '    overlap=false,',
        '    newrank=true,',
        '    compound=true,',
        '    bgcolor="#071421",',
        '    pad="0.35",',
        '    nodesep="0.45",',
        '    ranksep="0.9",',
        f'    label="{dot_escape(title)}",',
        '    labelloc="t",',
        '    labeljust="l",',
        '    fontname="Arial",',
        '    fontsize=24,',
        '    fontcolor="#edf8ff"',
        "  ];",
        '  node [fontname="Arial", fontsize=11, margin="0.18,0.12", penwidth=1.3, style="filled"];',
        '  edge [fontname="Arial", fontsize=10, arrowsize=0.8, penwidth=1.2, color="#6ecbe8", fontcolor="#bdefff"];',
        "",
    ]

    for index, scope in enumerate(sorted(clusters)):
        cluster_id = dot_id(scope)
        fill = cluster_fill(index)
        lines.extend(
            [
                f"  subgraph cluster_{cluster_id} {{",
                f'    label="{dot_escape(scope)}";',
                '    style="rounded,filled";',
                '    color="#456174";',
                f'    fillcolor="{fill}";',
                '    penwidth=1.1;',
                '    fontname="Arial";',
                '    fontsize=13;',
                '    fontcolor="#e8f7ff";',
            ]
        )
        for node in clusters[scope]:
            lines.append(f'    {dot_id(node["key"])} [{node_attrs(node)}];')
        lines.append("  }")
        lines.append("")

    for relation in relations:
        lines.append(f'  {dot_id(relation["source"])} -> {dot_id(relation["target"])} [{edge_attrs(relation)}];')
    lines.append("}")
    return "\n".join(lines) + "\n"


def node_attrs(node: dict[str, Any]) -> str:
    category = node.get("category", "software")
    style = dict(CATEGORY_STYLES.get(category, CATEGORY_STYLES["software"]))
    label = node.get("label", node["key"])
    count = node.get("count")
    if count:
        label = f"{label}\\n{count}"
    attrs = {
        "label": label,
        "tooltip": node.get("description") or label,
    }
    attrs.update(style)
    if "style" not in attrs:
        attrs["style"] = "filled"
    if node.get("url"):
        attrs["URL"] = node["url"]
        attrs["target"] = "_top"
    return format_attrs(attrs)


def edge_attrs(relation: dict[str, Any]) -> str:
    relation_type = relation.get("type", "interfaces_with")
    style = dict(EDGE_STYLES.get(relation_type, {"style": "dashed"}))
    label = relation.get("label") or RELATION_LABELS.get(relation_type, relation_type.replace("_", " "))
    protocol = relation.get("protocol")
    if protocol:
        label = f"{label}: {protocol}"
    attrs = {
        "label": label,
        "tooltip": relation.get("description") or label,
    }
    attrs.update(style)
    if relation.get("cardinality"):
        attrs["xlabel"] = relation["cardinality"]
    if relation.get("url"):
        attrs["URL"] = relation["url"]
        attrs["target"] = "_top"
    return format_attrs(attrs)


def render_dot(dot_text: str, output_type: str) -> bytes:
    result = subprocess.run(
        ["dot", f"-T{output_type}"],
        input=dot_text.encode("utf-8"),
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        raise SystemExit(f"dot failed: {result.stderr.decode('utf-8', errors='replace').strip()}")
    return result.stdout


def responsive_svg(svg_text: str) -> str:
    svg_text = re.sub(r'<svg width="[^"]+" height="[^"]+"', '<svg width="100%" height="100%"', svg_text, count=1)
    if 'preserveAspectRatio="' not in svg_text:
        svg_text = svg_text.replace("<svg ", '<svg preserveAspectRatio="xMidYMid meet" ', 1)
    return svg_text


def format_attrs(attrs: dict[str, Any]) -> str:
    return ", ".join(f'{key}="{dot_escape(str(value))}"' for key, value in attrs.items() if value is not None)


def dot_escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace('"', '\\"')


def dot_id(text: str) -> str:
    identifier = re.sub(r"[^0-9A-Za-z_]", "_", text)
    if identifier and identifier[0].isdigit():
        identifier = f"n_{identifier}"
    return identifier or "node"


def cluster_fill(index: int) -> str:
    palette = ["#0f2434", "#102b2e", "#221f33", "#302720", "#2a2430", "#1f2c24", "#2b2632"]
    return palette[index % len(palette)]


def index_html(published: list[dict[str, Any]], generated: str) -> str:
    cards = "\n".join(system_section(system) for system in published)
    total_nodes = sum(system["stats"]["nodes"] for system in published)
    total_relations = sum(system["stats"]["relations"] for system in published)
    total_views = sum(len(system["views"]) for system in published)
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>DUNE Slow Controls Topology</title>
  <link rel="stylesheet" href="assets/topology.css">
</head>
<body>
  <header class="site-header">
    <div class="brand-strip" aria-label="Project logos">
      <img class="brand-logo dune-logo" src="assets/logos/DUNElogo_white.png" alt="DUNE">
      <img class="brand-logo daphne-logo" src="assets/logos/logosolo.png" alt="DAPHNE">
      <img class="brand-logo fnal-logo" src="assets/logos/FNAL-Logo-NAL-Light.png" alt="Fermilab">
    </div>
    <div class="header-main">
      <p class="eyebrow">DUNE Slow Controls</p>
      <h1>Topology Atlas</h1>
      <p class="lede">Generated HTML5 views of slow-controls topology records, bridge paths, network protocols, power paths, and detector-protection boundaries.</p>
    </div>
    <div class="stats" aria-label="Topology summary">
      <div><span>{total_nodes}</span><small>Nodes</small></div>
      <div><span>{total_relations}</span><small>Relations</small></div>
      <div><span>{total_views}</span><small>Views</small></div>
    </div>
  </header>
  <main>
    <section class="toolbar">
      <a href="data/topology-index.json">Topology JSON</a>
      <span>Generated {esc(generated)}</span>
    </section>
    {cards}
  </main>
</body>
</html>
"""


def system_section(system: dict[str, Any]) -> str:
    model = system["system"]
    source_links = source_link_list(system.get("sources", {}))
    cards = "\n".join(view_card(view) for view in system["views"])
    return f"""<section class="system-section" id="{esc_attr(model["key"])}">
  <div class="section-head">
    <p class="eyebrow">{esc(model.get("detector") or "Slow Controls")}</p>
    <h2>{esc(model["name"])}</h2>
    <p>{esc(model.get("description") or "Generated slow-controls topology views.")}</p>
  </div>
  <div class="diagram-grid">
    {cards}
  </div>
  {source_links}
</section>
"""


def view_card(item: dict[str, Any]) -> str:
    return f"""<article class="diagram-card">
  <a class="preview-link" href="{esc_attr(item["page"])}" aria-label="Open {esc_attr(item["title"])}">
    <img src="{esc_attr(item["svg"])}" alt="{esc_attr(item["title"])}">
  </a>
  <div class="diagram-meta">
    <p class="eyebrow">{esc(view_title(item["view"]))}</p>
    <h3>{esc(item["title"])}</h3>
    <p>{esc(item["description"])}</p>
    <p class="downloads">
      <a href="{esc_attr(item["page"])}">HTML</a>
      <a href="{esc_attr(item["svg"])}">SVG</a>
      <a href="{esc_attr(item["pdf"])}">PDF</a>
      <a href="{esc_attr(item["dot"])}">DOT</a>
    </p>
  </div>
</article>
"""


def source_link_list(sources: dict[str, str]) -> str:
    if not sources:
        return ""
    links = "\n".join(f'<a href="{esc_attr(url)}">{esc(label.replace("_", " "))}</a>' for label, url in sorted(sources.items()))
    return f"""<details class="sources">
  <summary>Remote Source Register</summary>
  <div class="source-grid">
    {links}
  </div>
</details>
"""


def view_html(item: dict[str, Any]) -> str:
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{esc(item["title"])}</title>
  <link rel="stylesheet" href="../assets/topology.css">
  <script defer src="../assets/viewer.js"></script>
</head>
<body class="viewer-page">
  <header class="viewer-header">
    <div class="viewer-brand-block">
      <div class="viewer-logos" aria-label="Project logos">
        <img src="../assets/logos/DUNElogo_white.png" alt="DUNE">
        <img src="../assets/logos/logosolo.png" alt="DAPHNE">
        <img src="../assets/logos/FNAL-Logo-NAL-Light.png" alt="Fermilab">
      </div>
      <div>
        <p class="eyebrow">{esc(view_title(item["view"]))}</p>
        <h1>{esc(item["title"])}</h1>
      </div>
    </div>
    <nav class="viewer-actions" aria-label="Diagram actions">
      <a href="../index.html">Index</a>
      <a href="../{esc_attr(item["svg"])}">SVG</a>
      <a href="../{esc_attr(item["pdf"])}">PDF</a>
      <a href="../{esc_attr(item["dot"])}">DOT</a>
    </nav>
  </header>
  <main class="viewer-shell">
    <div class="viewer-toolbar" aria-label="Zoom controls">
      <button type="button" data-view-mode="fit">Fit</button>
      <button type="button" data-view-mode="width">Width</button>
      <button type="button" data-view-mode="100">100%</button>
      <button type="button" data-view-mode="150">150%</button>
      <button type="button" data-view-mode="200">200%</button>
    </div>
    <div class="viewer-canvas">
      <img class="viewer-diagram" src="../{esc_attr(item["svg"])}" alt="{esc_attr(item["title"])}">
    </div>
  </main>
</body>
</html>
"""


def view_title(view: str) -> str:
    titles = {
        "all": "All Relations",
        "cabling": "Cabling",
        "control": "Control",
        "dependency": "Dependencies",
        "hierarchy": "Hierarchy",
        "network": "Network",
        "overview": "Overview",
        "power": "Power",
        "protection": "Protection",
    }
    return titles.get(view, view.replace("_", " ").title())


def view_description(view: str) -> str:
    descriptions = {
        "all": "Complete rendered graph for every relation in the JSON topology record.",
        "cabling": "Cable, fiber, flange, timing, and other physical connection relationships.",
        "control": "Bridge paths, OPC-UA publication, Ignition integration, and command or monitoring surfaces.",
        "dependency": "Functional dependency, interface, power, timing, and readout relationships.",
        "hierarchy": "Assembly and parent-child structure.",
        "network": "ZMQ, SNMP, IPMI/BMC, BACnet, native OPC-UA, PLC, and control-network endpoints.",
        "overview": "High-level topology view across the HWDB source, SC generator, bridges, Ignition, historian, DAQ, and protection layers.",
        "power": "PDU, supply, permit, and affected-load relationships.",
        "protection": "DPS PLC inputs, hard inhibits, supply-side permits, and hard-action paths.",
    }
    return descriptions.get(view, "Generated view of the selected topology relations.")


def site_css() -> str:
    return r""":root {
  color-scheme: dark;
  --bg: #071421;
  --panel: #0d1d2b;
  --panel-2: #10283a;
  --line: #26485f;
  --text: #eef7fb;
  --muted: #a9bdc9;
  --accent: #68c7df;
  --accent-2: #f0c766;
}

* { box-sizing: border-box; }
html, body { margin: 0; min-height: 100%; background: var(--bg); color: var(--text); font-family: Arial, Helvetica, sans-serif; }
a { color: var(--accent); text-decoration: none; }
a:hover { text-decoration: underline; }
.site-header {
  min-height: 280px;
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 32px;
  align-items: end;
  padding: 52px clamp(20px, 5vw, 72px);
  border-bottom: 1px solid var(--line);
  background: #091827;
}
.brand-strip {
  grid-column: 1 / -1;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 26px;
  min-height: 64px;
}
.brand-logo { display: block; object-fit: contain; }
.dune-logo { width: min(180px, 28vw); height: 68px; object-position: left center; }
.daphne-logo { width: min(230px, 34vw); height: 70px; }
.fnal-logo { width: min(210px, 30vw); height: 44px; object-position: right center; }
.header-main { max-width: 900px; }
.eyebrow { margin: 0 0 8px; color: var(--accent-2); font-size: 12px; font-weight: 700; letter-spacing: 0; text-transform: uppercase; }
h1, h2, h3, p { overflow-wrap: anywhere; }
h1 { margin: 0; font-size: clamp(36px, 6vw, 72px); line-height: 0.96; letter-spacing: 0; }
h2 { margin: 0; font-size: 30px; letter-spacing: 0; }
h3 { margin: 0; font-size: 18px; letter-spacing: 0; }
.lede { max-width: 760px; color: var(--muted); font-size: 18px; line-height: 1.45; }
.stats { display: grid; grid-template-columns: repeat(3, minmax(96px, 1fr)); border: 1px solid var(--line); background: var(--panel); }
.stats div { padding: 18px; border-left: 1px solid var(--line); }
.stats div:first-child { border-left: 0; }
.stats span { display: block; font-size: 30px; font-weight: 700; }
.stats small { color: var(--muted); }
main { padding: 28px clamp(20px, 5vw, 72px) 60px; }
.toolbar { display: flex; flex-wrap: wrap; gap: 14px; align-items: center; justify-content: space-between; padding: 14px 0 28px; color: var(--muted); }
.system-section { margin: 0 0 54px; }
.section-head { max-width: 900px; margin: 0 0 20px; }
.section-head p:not(.eyebrow) { color: var(--muted); line-height: 1.5; }
.diagram-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 18px; }
.diagram-card { border: 1px solid var(--line); background: var(--panel); overflow: hidden; }
.preview-link { display: block; height: 260px; background: #071421; border-bottom: 1px solid var(--line); }
.preview-link img { width: 100%; height: 100%; object-fit: contain; display: block; }
.diagram-meta { padding: 16px; }
.diagram-meta p { color: var(--muted); line-height: 1.45; }
.downloads { display: flex; gap: 12px; flex-wrap: wrap; margin-bottom: 0; }
.downloads a, .viewer-actions a, .toolbar a, .viewer-toolbar button {
  border: 1px solid var(--line);
  background: var(--panel-2);
  color: var(--text);
  padding: 8px 10px;
  font: inherit;
}
.sources { border: 1px solid var(--line); background: rgba(255,255,255,0.02); padding: 12px 14px; margin-top: 18px; }
.sources summary { cursor: pointer; color: var(--accent-2); font-weight: 700; }
.source-grid { display: flex; gap: 10px; flex-wrap: wrap; padding-top: 12px; }
.source-grid a { border: 1px solid var(--line); padding: 7px 9px; background: var(--panel); }
.viewer-page { height: 100vh; overflow: hidden; display: grid; grid-template-rows: auto 1fr; }
.viewer-header { display: flex; gap: 16px; align-items: center; justify-content: space-between; padding: 14px 18px; border-bottom: 1px solid var(--line); background: #091827; }
.viewer-brand-block { display: flex; gap: 16px; align-items: center; min-width: 0; }
.viewer-logos { display: flex; gap: 10px; align-items: center; flex: 0 0 auto; }
.viewer-logos img { display: block; object-fit: contain; width: 66px; height: 30px; }
.viewer-logos img:nth-child(2) { width: 78px; }
.viewer-logos img:nth-child(3) { width: 92px; }
.viewer-header h1 { font-size: 20px; line-height: 1.2; }
.viewer-actions { display: flex; gap: 8px; flex-wrap: wrap; }
.viewer-shell { min-height: 0; padding: 0; display: grid; grid-template-rows: auto 1fr; }
.viewer-toolbar { display: flex; gap: 8px; padding: 10px 18px; border-bottom: 1px solid var(--line); background: var(--panel); }
.viewer-toolbar button { cursor: pointer; }
.viewer-toolbar button.active { border-color: var(--accent); color: var(--accent); }
.viewer-canvas { min-height: 0; overflow: auto; padding: 16px; background: #071421; }
.viewer-diagram { display: block; margin: 0 auto; background: #071421; }

@media (max-width: 760px) {
  .site-header { grid-template-columns: 1fr; align-items: start; }
  .brand-strip { justify-content: flex-start; flex-wrap: wrap; }
  .dune-logo { width: 126px; height: 52px; }
  .daphne-logo { width: 160px; height: 52px; }
  .fnal-logo { width: 148px; height: 36px; }
  .stats { grid-template-columns: repeat(3, 1fr); }
  .viewer-header { align-items: flex-start; flex-direction: column; }
  .viewer-brand-block { align-items: flex-start; flex-direction: column; }
  .viewer-toolbar { overflow-x: auto; }
}
"""


def viewer_js() -> str:
    return r"""const canvas = document.querySelector(".viewer-canvas");
const diagram = document.querySelector(".viewer-diagram");
const controls = Array.from(document.querySelectorAll("[data-view-mode]"));
let currentMode = "fit";

function setActive(mode) {
  controls.forEach((button) => button.classList.toggle("active", button.dataset.viewMode === mode));
}

function intrinsicRatio() {
  if (!diagram || !diagram.naturalWidth || !diagram.naturalHeight) {
    return 0.75;
  }
  return diagram.naturalHeight / diagram.naturalWidth;
}

function applyMode(mode) {
  if (!canvas || !diagram) {
    return;
  }
  currentMode = mode;
  const ratio = intrinsicRatio();
  const availableWidth = Math.max(320, canvas.clientWidth - 32);
  const availableHeight = Math.max(240, canvas.clientHeight - 32);
  let width = availableWidth;
  if (mode === "fit") {
    width = Math.min(availableWidth, availableHeight / ratio);
  } else if (mode === "width") {
    width = availableWidth;
  } else {
    width = Math.max(320, diagram.naturalWidth * (Number(mode) / 100));
  }
  diagram.style.width = `${Math.round(width)}px`;
  diagram.style.height = "auto";
  setActive(mode);
}

if (diagram && diagram.complete) {
  applyMode(currentMode);
} else if (diagram) {
  diagram.addEventListener("load", () => applyMode(currentMode), {once: true});
}

window.addEventListener("resize", () => applyMode(currentMode));
controls.forEach((button) => button.addEventListener("click", () => applyMode(button.dataset.viewMode)));
"""


def esc(value: Any) -> str:
    return html.escape(str(value), quote=False)


def esc_attr(value: Any) -> str:
    return html.escape(str(value), quote=True)


def copy_logo_assets(assets_dir: Path) -> None:
    source_dir = Path(__file__).resolve().parents[1] / "topology" / "assets" / "logos"
    target_dir = assets_dir / "logos"
    target_dir.mkdir(parents=True, exist_ok=True)
    for name in ("DUNElogo_white.png", "FNAL-Logo-NAL-Light.png", "logosolo.png", "lettersalone.png"):
        source = source_dir / name
        if source.exists():
            shutil.copy2(source, target_dir / name)


if __name__ == "__main__":
    raise SystemExit(main())
