"""任务1：ER 关系图。

三种策略（均输出纯文本，可直接渲染/粘贴）：
- mermaid  : GitHub/Markdown 原生支持，最易分享
- graphviz : DOT 语言，配合 `dot -Tpng` 出图
- dbml     : Database Markup Language，配合 dbdiagram.io
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List

from ..config import schema


class ErRenderer(ABC):
    @abstractmethod
    def render(self, tables: List[schema.TableDef], rels: List[schema.Relationship]) -> str:
        ...


class MermaidRenderer(ErRenderer):
    def render(self, tables, rels) -> str:
        lines = ["erDiagram"]
        for t in tables:
            lines.append(f'    {t.name.upper()} {{')
            for c in t.columns:
                pk = "PK" if c.pk else " "
                lines.append(f'        {c.dtype} {c.name} {pk} "{c.description}"')
            lines.append("    }")
        for r in rels:
            a, b = r.from_table.upper(), r.to_table.upper()
            card = "||--o{" if r.cardinality == "N:1" else "|o--o{"
            lines.append(f"    {b} {card} {a} : {r.name}")
        return "\n".join(lines)


class GraphvizRenderer(ErRenderer):
    def render(self, tables, rels) -> str:
        lines = ["digraph er {", "    rankdir=LR;", "    node [shape=record];"]
        for t in tables:
            cells = " | ".join(f"{c.name}\\n<{c.dtype}>" for c in t.columns)
            lines.append(f'    {t.name} [label="{{ {t.name} | {cells} }}"];')
        for r in rels:
            style = ' [label="N:1"]' if r.cardinality == "N:1" else ""
            lines.append(f"    {r.from_table} -> {r.to_table}{style};")
        lines.append("}")
        return "\n".join(lines)


class DbmlRenderer(ErRenderer):
    def render(self, tables, rels) -> str:
        out = []
        for t in tables:
            out.append(f"Table {t.name} {{")
            for c in t.columns:
                flag = " [primary key]" if c.pk else ""
                out.append(f"    {c.dtype} {c.name}{flag}")
            out.append("}")
            out.append("")
        for r in rels:
            fk_cols = ", ".join(r.from_columns)
            pk_cols = ", ".join(r.to_columns)
            out.append(
                f"Ref {r.name}: {r.from_table}({fk_cols}) > {r.to_table}({pk_cols})"
            )
        return "\n".join(out)


_RENDERERS = {
    "mermaid": MermaidRenderer,
    "graphviz": GraphvizRenderer,
    "dbml": DbmlRenderer,
}


def render_er(strategy: str = "mermaid") -> str:
    renderer = _RENDERERS[strategy]()
    return renderer.render(schema.TABLES, schema.RELATIONSHIPS)
