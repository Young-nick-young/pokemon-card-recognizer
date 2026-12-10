"""Single configuration for recognition build packages and public routing."""
import json
import re
from pathlib import Path

def load_routing_registry(root=None):
    root = Path(root) if root is not None else Path(__file__).resolve().parent
    entries = json.loads((root / "schema_v1_builds.json").read_text(encoding="utf-8"))["sets"]
    if not isinstance(entries,list) or not entries:
        raise ValueError("Empty routing registry")
    ids, packages, order, aliases = set(), set(), set(), {}
    for e in entries:
        sid, package = e.get("setId"), e.get("package")
        position, names = e.get("routeOrder"), e.get("aliases")
        if not isinstance(sid,str) or not re.fullmatch(r"[a-z0-9]+(?:[._-][a-z0-9]+)*",sid) or sid in ids:
            raise ValueError("Invalid or duplicate set identity")
        if not isinstance(package,str) or not re.fullmatch(r"sets/[A-Za-z_][A-Za-z0-9_]*",package) or package in packages:
            raise ValueError("Invalid or duplicate set package")
        if type(position) is not int or position < 0 or position in order:
            raise ValueError("Invalid or duplicate route order")
        if type(e.get("expectedRecords")) is not int or e["expectedRecords"] < 1:
            raise ValueError("Invalid catalogue count")
        if not isinstance(names,list) or sid not in names:
            raise ValueError("Missing canonical alias")
        for alias in names:
            if not isinstance(alias,str) or not re.fullmatch(r"[a-z0-9]+(?:[._-][a-z0-9]+)*",alias) or alias in aliases:
                raise ValueError("Invalid or duplicate alias")
            aliases[alias]=sid
        ids.add(sid); packages.add(package); order.add(position)
    if order != set(range(len(entries))):
        raise ValueError("Route order must be contiguous")
    return sorted(entries,key=lambda e:e["routeOrder"]), aliases
