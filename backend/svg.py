from __future__ import annotations

from typing import Any


def _text(x: int, y: int, value: str) -> str:
    return f'<text x="{x}" y="{y}" font-size="10" font-family="monospace" fill="#000">{value}</text>'


def build_component_svg(data: dict[str, Any], components: list[dict[str, Any]]) -> str:
    lines = [_text(12, 18, "COMPONENT DETAIL")]
    y = 36
    for item in components:
        lines.append(_text(12, y, f"{item['name']} x{item['qty']}"))
        y += 14

    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 420 220">'
        '<rect x="1" y="1" width="418" height="218" fill="#fff" stroke="#000"/>'
        + "".join(lines)
        + "</svg>"
    )


def build_assembly_svg(data: dict[str, Any], components: list[dict[str, Any]]) -> str:
    legs = min(max(int(data.get("legs") or 1), 1), 4)
    spacing = 300 // (legs + 1)

    leg_lines = []
    for index in range(1, legs + 1):
        x = 60 + spacing * index
        leg_lines.append(f'<line x1="210" y1="38" x2="{x}" y2="178" stroke="#000" stroke-width="2"/>')

    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 420 220">'
        '<rect x="1" y="1" width="418" height="218" fill="#fff" stroke="#000"/>'
        '<circle cx="210" cy="34" r="12" fill="#fff" stroke="#000"/>'
        + "".join(leg_lines)
        + _text(12, 206, f"ASSEMBLY | LEGS: {legs}")
        + "</svg>"
    )
