"""医学词典引擎：为题干、线索、选项与复盘中的药物与专业医学名词注入可点击 Wiki 链接。"""
from __future__ import annotations

from dataclasses import dataclass
import html
import json
from pathlib import Path
import re
from typing import Dict, List, Optional, Tuple


@dataclass(frozen=True)
class GlossaryEntry:
    id: str
    term: str
    aliases: Tuple[str, ...]
    category: str
    summary: str
    mechanism: str
    caution: str


CATEGORY_STYLE: Dict[str, Tuple[str, str, str, str]] = {
    # category -> (icon, bg, fg, border)
    "药物": ("💊", "#E0F2FE", "#0369A1", "#38BDF8"),
    "检查/指标": ("🔬", "#F3E8FF", "#6D28D9", "#C084FC"),
    "处置/手术": ("🏥", "#D1FAE5", "#047857", "#34D399"),
    "医学名词": ("📖", "#FEF3C7", "#B45309", "#FBBF24"),
}


class MedicalGlossary:
    """基于 assets/medical_glossary.json 的轻量词条识别与 HTML 标注器。"""

    def __init__(self, assets_dir: Path):
        self.entries_by_id: Dict[str, GlossaryEntry] = {}
        self._surface_to_id: Dict[str, str] = {}
        self._pattern: Optional[re.Pattern[str]] = None
        self._load(assets_dir / "medical_glossary.json")

    def _load(self, path: Path) -> None:
        if not path.exists():
            return
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return
        surfaces: List[str] = []
        for raw in data.get("entries", []):
            eid = str(raw.get("id", "")).strip()
            term = str(raw.get("term", "")).strip()
            if not eid or not term:
                continue
            aliases = tuple(a.strip() for a in raw.get("aliases", []) if str(a).strip())
            entry = GlossaryEntry(
                id=eid,
                term=term,
                aliases=aliases,
                category=str(raw.get("category", "医学名词")),
                summary=str(raw.get("summary", "")),
                mechanism=str(raw.get("mechanism", "")),
                caution=str(raw.get("caution", "")),
            )
            self.entries_by_id[eid] = entry
            for s in (term,) + aliases:
                key = s.lower()
                if key not in self._surface_to_id:
                    self._surface_to_id[key] = eid
                    surfaces.append(s)

        if not surfaces:
            return
        # 最长匹配优先，避免短词抢占复合词（如“低分子肝素”优先于“肝素”）
        surfaces.sort(key=len, reverse=True)
        parts: List[str] = []
        for s in surfaces:
            esc = re.escape(s)
            # 纯 ASCII 缩写词（如 CTA、DWI、MAP、ICD、DKA、INR）加英文边界防误匹配英文单词子串
            if s.isascii():
                parts.append(rf"(?<![A-Za-z0-9]){esc}(?![A-Za-z0-9])")
            else:
                parts.append(esc)
        self._pattern = re.compile("|".join(parts), re.IGNORECASE)

    def get(self, term_id: str) -> Optional[GlossaryEntry]:
        return self.entries_by_id.get(term_id)

    def annotate_html(self, html_text: str, link_color: str = "#0369A1") -> str:
        """在不破坏已有 HTML 标签的前提下，将命中词条包裹为可点击的 wiki: 锚点。"""
        if not html_text or self._pattern is None:
            return html_text

        tokens = re.split(r"(<[^>]+>)", html_text)
        out: List[str] = []
        in_anchor = 0
        in_code = 0

        def _replace(m: re.Match[str]) -> str:
            matched = m.group(0)
            eid = self._surface_to_id.get(matched.lower())
            if not eid:
                return matched
            return (
                f'<a href="wiki:{eid}" '
                f'style="color:{link_color}; text-decoration:underline;">'
                f"{matched}</a>"
            )

        for tok in tokens:
            if not tok:
                continue
            if tok.startswith("<") and tok.endswith(">"):
                low = tok.lower()
                if low.startswith("<a ") or low == "<a>":
                    in_anchor += 1
                elif low.startswith("</a"):
                    in_anchor = max(0, in_anchor - 1)
                elif low.startswith("<code") and not low.startswith("</"):
                    in_code += 1
                elif low.startswith("</code"):
                    in_code = max(0, in_code - 1)
                out.append(tok)
            else:
                if in_anchor > 0 or in_code > 0:
                    out.append(tok)
                else:
                    out.append(self._pattern.sub(_replace, tok))
        return "".join(out)

    def annotate_plain(self, plain_text: str, link_color: str = "#0369A1") -> str:
        """将纯文本安全转义并注入可点击 Wiki 词条链接。"""
        if not plain_text:
            return ""
        escaped = html.escape(plain_text, quote=False).replace("\n", "<br>")
        return self.annotate_html(escaped, link_color=link_color)
