"""Document sources and markdown chunking. Pure functions: no database, no model."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HALCYON_KB = ROOT / "data" / "halcyon" / "kb"
PUBLIC = ROOT / "data" / "public"
AUDIENCES = ("all", "it-staff", "security")

_HEADER = re.compile(r"<!--\s*SYNTHETIC\s*·\s*author:\s*(?P<author>[^·]+?)\s*·\s*audience:\s*(?P<aud>[\w-]+)\s*-->")
_FRONT = re.compile(r"\A---\n(.*?)\n---\n", re.S)
_SHORTCODE = re.compile(r"\{\{[<%].*?[%>]\}\}", re.S)
_HEADING = re.compile(r"^(#{1,4})\s+(.+?)\s*#*\s*$")


@dataclass(frozen=True)
class Doc:
    doc_id: str
    source: str
    title: str
    audience: str
    language: str
    license: str
    path: str
    text: str

    @property
    def content_hash(self) -> str:
        # Content only. An audience (ACL) change is applied as a metadata update, without re-embedding.
        return hashlib.sha256(f"{self.title}\n{self.text}".encode()).hexdigest()[:16]


@dataclass(frozen=True)
class Chunk:
    ord: int
    heading: str
    text: str  # what is embedded and keyword-indexed (title + heading + body)


def _lang(text: str) -> str:
    es = len(re.findall(r"\b(el|la|los|las|de|para|con|una|que|su)\b", text.lower()))
    en = len(re.findall(r"\b(the|and|to|of|for|with|your|is|on)\b", text.lower()))
    return "es" if es > en else "en"


def parse_halcyon(path: Path) -> Doc:
    raw = path.read_text()
    m = _HEADER.search(raw)
    if not m or m.group("aud") not in AUDIENCES:
        raise ValueError(f"{path.name}: missing or invalid SYNTHETIC header / audience")
    body = _HEADER.sub("", raw, count=1).strip()
    title = next((ln[2:].strip() for ln in body.splitlines() if ln.startswith("# ")), path.stem)
    return Doc(path.stem, "halcyon", title, m.group("aud"), _lang(body), "MIT (synthetic)", str(path), body)


def halcyon_docs(kb_dir: Path = HALCYON_KB) -> list[Doc]:
    return [parse_halcyon(p) for p in sorted(kb_dir.glob("KB-*.md"))]


def parse_public(path: Path, corpus: str, root: Path, license_: str, audience: str = "all") -> Doc | None:
    raw = path.read_text(errors="replace")
    title = path.stem.replace("-", " ").replace("_", " ")
    fm = _FRONT.match(raw)
    if fm:
        t = re.search(r"^title:\s*[\"']?(.+?)[\"']?\s*$", fm.group(1), re.M)
        title = t.group(1) if t else title
        raw = raw[fm.end() :]
    text = _SHORTCODE.sub("", raw)
    text = re.sub(r"<[^>\n]+>", "", text)  # inline HTML tags
    if len(text.split()) < 40:
        return None  # index pages and stubs
    rel = path.relative_to(root).with_suffix("").as_posix()
    return Doc(f"{corpus}:{rel}", corpus, title, audience, "en", license_, str(path), f"# {title}\n\n{text.strip()}")


def public_docs(public_dir: Path = PUBLIC) -> list[Doc]:
    """Public stand-in corpus fetched by scripts/fetch_public_corpus.sh (git-ignored); empty if not fetched."""
    manifest = public_dir / "MANIFEST.json"
    if not manifest.exists():
        return []
    out = []
    for corpus, meta in json.loads(manifest.read_text()).items():
        root = public_dir / corpus
        for p in sorted(root.rglob("*.md")):
            d = parse_public(p, corpus, root, meta["license"], meta.get("audience", "all"))
            if d:
                out.append(d)
    return out


def chunk(doc: Doc, max_words: int = 220, overlap: int = 40) -> list[Chunk]:
    """Split by markdown headings, then pack paragraphs up to `max_words`; long runs are cut with word overlap.
    Each chunk is prefixed with the document title and its section heading so it stands alone in retrieval."""
    sections: list[tuple[str, list[str]]] = [("", [])]
    in_code = False
    for line in doc.text.splitlines():
        if line.strip().startswith("```"):
            in_code = not in_code
        h = None if in_code else _HEADING.match(line)
        if h and h.group(2).strip() != doc.title:
            name = h.group(2).strip()
            prev, body = sections[-1]
            if prev and not any(x.strip() for x in body):  # empty parent heading: keep it as context
                sections[-1] = (f"{prev} › {name}", [])
            else:
                sections.append((name, []))
        elif not (h and len(h.group(1)) == 1):
            sections[-1][1].append(line)
    out: list[Chunk] = []
    for heading, lines in sections:
        paras = [p.strip() for p in "\n".join(lines).split("\n\n") if p.strip()]
        words: list[str] = []
        for p in paras:
            pw = p.split()
            if words and len(words) + len(pw) > max_words:
                out.append(_mk(doc, heading, words, len(out)))
                words = words[-overlap:] if len(words) > overlap else []
            words += pw
            while len(words) > max_words:
                out.append(_mk(doc, heading, words[:max_words], len(out)))
                words = words[max_words - overlap :]
        if words and (len(words) > overlap or not out or out[-1].heading != heading):
            out.append(_mk(doc, heading, words, len(out)))
    return out or [_mk(doc, "", doc.text.split()[:max_words], 0)]


def _mk(doc: Doc, heading: str, words: list[str], i: int) -> Chunk:
    prefix = doc.title + (f" — {heading}" if heading else "")
    return Chunk(i, heading, f"{prefix}\n{' '.join(words)}")
