"""Minimal JSON-schema check for the subset Atlas uses in structured outputs (type, enum, anyOf, properties,
required, additionalProperties, items). Structured outputs should always conform; this is the gateway's own check, so a
mismatch is caught and halts a paid run instead of flowing downstream."""

from __future__ import annotations

TYPES = {
    "object": dict,
    "array": list,
    "string": str,
    "integer": int,
    "number": (int, float),
    "boolean": bool,
    "null": type(None),
}


def errors(value, schema: dict, path: str = "$") -> list[str]:
    out: list[str] = []
    if "anyOf" in schema:
        if any(not errors(value, s, path) for s in schema["anyOf"]):
            return []
        return [f"{path}: matches none of anyOf"]
    t = schema.get("type")
    if t:
        allowed = t if isinstance(t, list) else [t]
        ok = any(
            isinstance(value, TYPES[x]) and not (x in ("integer", "number") and isinstance(value, bool))
            for x in allowed
        )
        if not ok:
            return [f"{path}: expected {t}, got {type(value).__name__}"]
    if "enum" in schema and value not in schema["enum"]:
        out.append(f"{path}: {value!r} not in enum")
    if isinstance(value, dict):
        props = schema.get("properties", {})
        out += [f"{path}: missing {k}" for k in schema.get("required", []) if k not in value]
        if schema.get("additionalProperties") is False:
            out += [f"{path}: unexpected {k}" for k in value if k not in props]
        for k, v in value.items():
            if k in props:
                out += errors(v, props[k], f"{path}.{k}")
    if isinstance(value, list) and "items" in schema:
        for i, v in enumerate(value):
            out += errors(v, schema["items"], f"{path}[{i}]")
    return out
