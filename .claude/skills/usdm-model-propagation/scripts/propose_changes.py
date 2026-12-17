#!/usr/bin/env python3
"""Draft the API, CT and downstream changes that follow from a USDM UML change.

Compares the UML (USDM package of the .qea by default) at --ref (default: working tree) with
--base (default: main), then writes a Markdown "change pack":

  1. UML changes            classes and properties added, removed or changed
  2. UML hygiene            conventions the new content breaks (missing id, lowercase types, …)
  3. API drafts             -Input/-Output schemas for new classes; property and required-list
                            edits for changed classes, in JSON and in the YAML file's style
  4. CT row drafts          'DDF Entities&Attributes' rows (also written as CSV with --csv)
  5. Downstream checklist   examples, mappings, rules, IG, versions affected by the change

Read-only unless --apply is given; --apply writes the section 3 API edits into the working-tree
USDM_API.json (load + dump, byte-identical formatting) and USDM_API.yaml (text insertion), and
--set-version also sets info.version in both. CT and other files are never written.

Usage:
  python3 propose_changes.py [--repo .] [--ref REF] [--base main] [--model qea|xmi]
                             [--out FILE.md] [--csv FILE.csv] [--apply [--set-version X.Y.Z]]
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import shutil
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import usdm_lib as U  # noqa: E402

PRIM_JSON = {"string": {"type": "string"}, "boolean": {"type": "boolean"}, "integer": {"type": "integer"},
             "float": {"type": "number"}, "number": {"type": "number"},
             "date": {"type": "string", "format": "date"}, "datetime": {"type": "string", "format": "date-time"}}
CT_SHEET = "DDF Entities&Attributes"


class ApplyError(Exception):
    """An --apply edit could not be made; neither API file is written."""


def title(name: str) -> str:
    return name[:1].upper() + name[1:].lower()


def is_prim(t: str) -> bool:
    return t.lower() in PRIM_JSON


# --------------------------------------------------------------------------- inputs
class Src:
    def __init__(self, repo: Path):
        self.repo = repo
        self.tmp = Path(tempfile.mkdtemp(prefix="usdm-prop-"))

    def path(self, ref: str | None, rel: str) -> Path | None:
        if ref is None:
            p = self.repo / rel
            return p if p.exists() else None
        data = U.git_show(self.repo, ref, rel)
        if data is None:
            return None
        p = self.tmp / f"{ref.replace('/', '_')}_{Path(rel).name}"
        p.write_bytes(data)
        return p

    def model(self, ref: str | None, kind: str) -> U.Model:
        p = self.path(ref, U.QEA if kind == "qea" else U.XMI)
        return U.load_qea(p) if kind == "qea" else U.load_xmi(p)


def relationship_types(ds_path: Path | None) -> dict[tuple[str, str], tuple[str, str]]:
    """(class, role) -> (target, 'Value'|'Ref') from dataStructure.yml (line-based read)."""
    out: dict[tuple[str, str], tuple[str, str]] = {}
    if not ds_path:
        return out
    cls = attr = target = None
    for line in ds_path.read_text(encoding="utf-8").splitlines():
        m0 = re.match(r"^(\w+):\s*$", line)
        if m0:
            cls, attr, target = m0.group(1), None, None
            continue
        m4 = re.match(r"^    (\w+):\s*$", line)
        if m4:
            attr, target = m4.group(1), None
            continue
        mt = re.match(r"^      - \$ref: '#/(\w+)'", line)
        if mt and attr:
            target = mt.group(1)
            continue
        mr = re.match(r"^      Relationship Type: (\w+)", line)
        if mr and cls and attr:
            out[(cls, attr)] = (target or "", mr.group(1))
    return out


# --------------------------------------------------------------------------- diff
def diff_models(cur: U.Model, base: U.Model):
    added_cls = sorted(set(cur.classes) - set(base.classes))
    removed_cls = sorted(set(base.classes) - set(cur.classes))
    changes = []  # (class, prop, kind, old Prop|None, new Prop|None)
    for c in sorted(set(cur.classes) & set(base.classes)):
        a, b = base.classes[c], cur.classes[c]
        for p in sorted(set(a.props) | set(b.props)):
            pa, pb = a.props.get(p), b.props.get(p)
            if pa is None:
                changes.append((c, p, "added", None, pb))
            elif pb is None:
                changes.append((c, p, "removed", pa, None))
            elif (pa.type, pa.lower, pa.upper) != (pb.type, pb.lower, pb.upper):
                changes.append((c, p, "changed", pa, pb))
    cls_changes = []
    for c in sorted(set(cur.classes) & set(base.classes)):
        a, b = base.classes[c], cur.classes[c]
        if a.abstract != b.abstract or sorted(a.supers) != sorted(b.supers):
            cls_changes.append((c, a, b))
    return added_cls, removed_cls, changes, cls_changes


# --------------------------------------------------------------------------- API drafts
def rel_kind(m: U.Model, owner: str, p: U.Prop, rels, new_classes: set[str]) -> tuple[str, str]:
    """('Value'|'Ref', reason) for an association."""
    for c in [owner] + m.subclasses(owner):
        if (c, p.name) in rels:
            return rels[(c, p.name)][1], "as already published in dataStructure.yml"
    targets = p.type.split("|")
    if all(t in new_classes for t in targets):
        return "Value", "target class is new, so this association is assumed to own it"
    owned_elsewhere = {t for (c, r), (t, k) in rels.items() if k == "Value"}
    if any(t in owned_elsewhere for t in targets):
        return "Ref", "target is already owned (Value) by another class, so this is assumed to be an id reference"
    return "Value", "target is not owned elsewhere, so this association is assumed to own it"


def ref_schema(m: U.Model, t: str, io: str) -> dict:
    c = m.classes.get(t)
    if c and c.abstract:
        subs = [s for s in m.subclasses(t) if not m.classes[s].abstract]
        return {"anyOf": [{"$ref": f"#/components/schemas/{s}-{io}"} for s in subs]}
    return {"$ref": f"#/components/schemas/{t}-{io}"}


def prop_schema(m: U.Model, owner: str, p: U.Prop, io: str, kind: str) -> tuple[str, dict, bool]:
    """(api property name, JSON schema, required?) for a UML property."""
    name, req = p.name, p.required
    if p.kind == "association" and kind == "Ref":
        name = U.api_ref_name(p.name, p.many)
        base = {"type": "string"}
    elif is_prim(p.type):
        base = dict(PRIM_JSON[p.type.lower()])
        if p.name in ("id", "name") and p.required and not p.many:
            base["minLength"] = 1
    else:
        types = p.type.split("|")
        if len(types) > 1:
            base = {"anyOf": [ref_schema(m, t, io) for t in types]}
        else:
            base = ref_schema(m, types[0], io)
    is_ref_obj = "$ref" in base or ("anyOf" in base and "type" not in base)
    if p.many:
        s = {"items": base, "type": "array", "title": title(name)}
        if not p.required:
            s["default"] = []
        return name, s, p.required
    if not p.required:
        if "anyOf" in base:
            s = {"anyOf": base["anyOf"] + [{"type": "null"}]}
        else:
            s = {"anyOf": [base, {"type": "null"}]}
        if not is_ref_obj:
            s["title"] = title(name)
        return name, s, False
    s = dict(base)
    if not is_ref_obj:
        s["title"] = title(name)
    return name, s, req


def class_schema(m: U.Model, cname: str, io: str, rels, new_classes) -> dict:
    props, required = {}, []
    allp = m.all_props(cname)
    if "id" in allp:
        props["id"] = {"type": "string", "minLength": 1, "title": "Id"}
        required.append("id")
    props["extensionAttributes"] = {"items": {"$ref": f"#/components/schemas/ExtensionAttribute-{io}"},
                                    "type": "array", "title": "Extensionattributes", "default": []}
    for p in allp.values():
        if p.name == "id":
            continue
        kind = rel_kind(m, cname, p, rels, new_classes)[0] if p.kind == "association" else ""
        n, s, req = prop_schema(m, cname, p, io, kind)
        props[n] = s
        if req:
            required.append(n)
    props["instanceType"] = {"type": "string", "enum": [cname], "const": cname, "title": "Instancetype"}
    required.append("instanceType")
    return {"properties": props, "type": "object", "required": required, "title": cname}


# --------------------------------------------------------------------------- YAML emitter
_PLAIN = re.compile(r"^[A-Za-z_][\w .\-/()]*$")


def y_scalar(v) -> str:
    if v is True:
        return "true"
    if v is False:
        return "false"
    if v is None:
        return "null"
    if isinstance(v, (int, float)):
        return str(v)
    s = str(v)
    if _PLAIN.match(s) and s.lower() not in ("true", "false", "null", "yes", "no", "on", "off"):
        return s
    return "'" + s.replace("'", "''") + "'"


def to_yaml(obj, indent: int = 0) -> list[str]:
    """YAML in the style of USDM_API.yaml: 2-space indent, list items at the key's indent."""
    pad = " " * indent
    out = []
    for k, v in obj.items():
        key = y_scalar(k) if not re.match(r"^\$?[\w\-]+$", str(k)) else str(k)
        if isinstance(v, dict):
            out.append(f"{pad}{key}:")
            out += to_yaml(v, indent + 2)
        elif isinstance(v, list):
            if not v:
                out.append(f"{pad}{key}: []")
                continue
            out.append(f"{pad}{key}:")
            for item in v:
                if isinstance(item, dict):
                    sub = to_yaml(item, indent + 2)
                    sub[0] = pad + "- " + sub[0].lstrip()
                    out += sub
                else:
                    out.append(f"{pad}- {y_scalar(item)}")
        else:
            out.append(f"{pad}{key}: {y_scalar(v)}")
    return out


# --------------------------------------------------------------------------- CT drafts
def ct_role(p: U.Prop) -> str:
    if p.kind == "association":
        return "Relationship"
    return "Attribute" if is_prim(p.type) else "Complex Datatype Relationship"


def ct_rows_for(m: U.Model, entity: str, props: list[tuple[U.Prop, str | None]], with_entity: bool):
    rows = []
    if with_entity:
        c = m.classes[entity]
        rows.append({"Entity Name": entity, "Role": "Entity",
                     "Inherited From": c.supers[0] if c.supers else "",
                     "Logical Data Model Name": entity, "NCI C-code": "TBD", "CT Item Preferred Name": "TBD",
                     "Synonym(s)": "", "Definition": "TBD", "Has Value List": "N/A", "Codelist URL": ""})
    for p, inherited in props:
        if p.name == "id":
            continue
        role = ct_role(p)
        if role == "Relationship":
            tgt = " and ".join(p.type.split("|"))
            rows.append({"Entity Name": entity, "Role": role, "Inherited From": inherited or "",
                         "Logical Data Model Name": p.name, "NCI C-code": "", "CT Item Preferred Name": "",
                         "Synonym(s)": "",
                         "Definition": f"A USDM relationship between the {entity} and {tgt} classes which "
                                       f"identifies the {'set of ' if p.many else ''}<describe> associated with "
                                       f"the <{entity} in words>.",
                         "Has Value List": "N/A", "Codelist URL": ""})
        else:
            coded = p.type in ("Code", "AliasCode")
            rows.append({"Entity Name": entity, "Role": role, "Inherited From": inherited or "",
                         "Logical Data Model Name": p.name, "NCI C-code": "TBD", "CT Item Preferred Name": "TBD",
                         "Synonym(s)": "", "Definition": "TBD",
                         "Has Value List": "Y (<codelist C-code>)" if coded else "N",
                         "Codelist URL": "TBD" if coded else ""})
    return rows


def ct_last_row(ct_path: Path | None) -> dict[str, int]:
    """Entity -> the last 'Row #' (or sheet row) of its block, to say where new rows go."""
    if not ct_path:
        return {}
    rows = U.read_xlsx(ct_path, [CT_SHEET])[CT_SHEET]
    h = U.header_index(rows[0])
    last: dict[str, int] = {}
    for i, row in enumerate(rows[1:], start=2):
        e = U.cell(row, h.get("Entity Name", 1))
        if e:
            last[e] = i
    return last


# --------------------------------------------------------------------------- downstream
def example_usage(repo: Path, ref: str | None, classes: set[str]) -> dict[str, dict[str, int]]:
    out: dict[str, dict[str, int]] = {}
    if ref is None:
        files = sorted((repo / "Documents/Examples").rglob("*.json"))
        items = [(str(f.relative_to(repo)), f.read_text(encoding="utf-8", errors="ignore")) for f in files]
    else:
        names = U.git(repo, "ls-tree", "-r", "--name-only", ref, "Documents/Examples").splitlines()
        items = [(n, (U.git_show(repo, ref, n) or b"").decode("utf-8", "ignore")) for n in names if n.endswith(".json")]
    for name, text in items:
        for c in classes:
            n = len(re.findall(rf'"instanceType"\s*:\s*"{re.escape(c)}"', text))
            if n:
                out.setdefault(name, {})[c] = n
    return out


# --------------------------------------------------------------------------- apply
@dataclass
class Edit:
    """One API edit, applied identically to the JSON and the YAML file.

    op: new_schema / del_schema / set_prop / del_prop. For property edits, `uml` holds the UML
    property as it was and as it is now: the API property is found under any name either can have
    (`x`, `xId`, `xIds`, `<singular>Id`, …), so a rename (Value↔Ref, 1↔many) removes the old name.
    `others` are the class's other UML properties; their API properties are never removed.
    `note` says why the edit exists when section 3's per-change listing does not already show it."""
    schema: str
    op: str
    name: str | None = None
    body: dict | None = None
    req: bool = False
    uml: list = field(default_factory=list)
    others: list = field(default_factory=list)
    note: str = ""


def declaring(m: U.Model, cname: str, pname: str) -> str:
    """The class in cname's ancestry that declares pname."""
    c = m.classes.get(cname)
    if not c or pname in c.props:
        return cname
    for s in c.supers:
        if pname in m.all_props(s):
            return declaring(m, s, pname)
    return cname


def _concrete(m: U.Model, c: str) -> bool:
    return c in m.classes and not m.classes[c].abstract


def _ref_targets(m: U.Model, t: str) -> tuple:
    """The schemas a $ref to class t resolves to (its concrete subclasses when abstract)."""
    if t not in m.classes:
        return ()
    return tuple(sorted(s for s in m.subclasses(t) if not m.classes[s].abstract)) if m.classes[t].abstract else (t,)


def api_edits(cur: U.Model, base: U.Model, changes, rels) -> list[Edit]:
    """The API edits that turn the base model's schemas into the current model's.

    Works per concrete class on all (own + inherited) properties, so it covers new and removed
    classes, classes that become abstract or concrete, superclass changes, and properties whose
    type is an abstract class that gained or lost concrete subclasses (its anyOf list changes)."""
    new_set = set(cur.classes) - set(base.classes)
    covered = {(t, p) for c, p, *_ in changes for t in cur.concrete_for(c)}
    retargeted = {t for t in set(cur.classes) & set(base.classes) if _ref_targets(cur, t) != _ref_targets(base, t)}
    edits: list[Edit] = []
    for t in sorted(set(base.classes) | set(cur.classes)):
        was, now = _concrete(base, t), _concrete(cur, t)
        if now and not was:
            note = "" if t in new_set else "class is now concrete"
            for io in ("Input", "Output"):
                edits.append(Edit(f"{t}-{io}", "new_schema", body=class_schema(cur, t, io, rels, new_set), note=note))
            continue
        if was and not now:
            note = "class removed from the UML" if t not in cur.classes else "class is now abstract"
            for io in ("Input", "Output"):
                edits.append(Edit(f"{t}-{io}", "del_schema", note=note))
            continue
        if not now:
            continue
        a, b = base.all_props(t), cur.all_props(t)
        for pn in sorted(set(a) | set(b)):
            pa, pb = a.get(pn), b.get(pn)
            others = [p for n, p in b.items() if n != pn]
            if pb is None:
                note = "" if (t, pn) in covered else "no longer inherited"
                for io in ("Input", "Output"):
                    edits.append(Edit(f"{t}-{io}", "del_prop", name=pn, uml=[pa], others=others, note=note))
                continue
            if pa is not None and (pa.type, pa.lower, pa.upper, pa.kind) == (pb.type, pb.lower, pb.upper, pb.kind):
                if pb.kind != "association" or not set(pb.type.split("|")) & retargeted:
                    continue
                note = "a target class gained or lost concrete subclasses"
            elif (t, pn) in covered:
                note = ""
            else:
                note = "now inherited" if pa is None else "inherited property changed"
            k = rel_kind(cur, declaring(cur, t, pn), pb, rels, new_set)[0] if pb.kind == "association" else ""
            for io in ("Input", "Output"):
                n, s, req = prop_schema(cur, t, pb, io, k)
                edits.append(Edit(f"{t}-{io}", "set_prop", name=n, body=s, req=req,
                                  uml=[p for p in (pa, pb) if p is not None], others=others, note=note))
    return edits


def resolve_drops(e: Edit, keys) -> list[str]:
    """The existing API property names (among `keys`) that this edit replaces or removes."""
    keys = list(keys)
    protected = {U.api_name_for(o, keys) for o in e.others} - {None}
    out: list[str] = []
    cands = [c for p in e.uml for c in U.api_name_candidates(p)] + ([e.name] if e.name else [])
    for c in cands:
        if c in keys and c not in protected and c not in out:
            out.append(c)
    return out


def anchor_after(keys: list[str], drops: list[str], default: str = "instanceType") -> str | None:
    """Key to insert in front of: the one after the first dropped key (so a replaced property keeps
    its place), else `default`; None means append."""
    idx = [i for i, k in enumerate(keys) if k in drops]
    if idx:
        return next((k for k in keys[idx[0] + 1:] if k not in drops), None)
    return default if default in keys else None


def _refs(obj, out: dict[str, list[str]], path: str = ""):
    """$ref value -> the JSON paths it appears at."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == "$ref" and isinstance(v, str):
                out.setdefault(v, []).append(path)
            else:
                _refs(v, out, f"{path}.{k}" if path else k)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            _refs(v, out, f"{path}[{i}]")


def apply_json(raw: str, edits: list[Edit], version: str | None) -> tuple[str, list[str]]:
    """The edited USDM_API.json text (load + dump, the file's own formatting) and a log."""
    d = json.loads(raw)
    S = d["components"]["schemas"]
    log = []
    for e in edits:
        if e.op == "new_schema":
            if e.schema in S:
                log.append(f"JSON: `{e.schema}` already exists; left unchanged")
                continue
            S[e.schema] = e.body
            log.append(f"JSON: added schema `{e.schema}`")
            continue
        if e.op == "del_schema":
            log.append(f"JSON: removed schema `{e.schema}`" if S.pop(e.schema, None) is not None
                       else f"JSON: schema `{e.schema}` not found; nothing to remove")
            continue
        if e.schema not in S:
            log.append(f"JSON: schema `{e.schema}` not found; skipped `{e.name}`")
            continue
        sch = S[e.schema]
        props = sch.get("properties", {})
        drops = resolve_drops(e, props)
        if e.op == "del_prop":
            if not drops:
                log.append(f"JSON: `{e.schema}` has no property for UML `{e.name}`; nothing removed")
                continue
            for n in drops:
                props.pop(n)
                if n in sch.get("required", []):
                    sch["required"].remove(n)
            log.append(f"JSON: removed `{e.schema}.{'`, `'.join(drops)}`")
            continue
        anchor = anchor_after(list(props), drops)
        items = [(k, v) for k, v in props.items() if k not in drops]
        pos = next((i for i, (k, _) in enumerate(items) if k == anchor), len(items))
        items.insert(pos, (e.name, e.body))
        sch["properties"] = dict(items)
        if "required" in sch:
            req = sch["required"]
            ranchor = anchor_after(req, drops)
            new_req = [x for x in req if x not in drops]
            if e.req:
                new_req.insert(next((i for i, x in enumerate(new_req) if x == ranchor), len(new_req)), e.name)
            sch["required"] = new_req
        elif e.req:
            sch["required"] = [e.name]
        gone = [n for n in drops if n != e.name]
        log.append(f"JSON: set `{e.schema}.{e.name}`" + (" (required)" if e.req else "") +
                   (f", replacing `{'`, `'.join(gone)}`" if gone else ""))
    d["components"]["schemas"] = dict(sorted(S.items()))
    if version:
        d["info"]["version"] = version
        log.append(f"JSON: info.version = {version}")
    refs: dict[str, list[str]] = {}
    _refs(d, refs)
    for ref, where in sorted(refs.items()):
        if ref.startswith("#/components/schemas/") and ref.rsplit("/", 1)[1] not in S:
            log.append(f"WARNING: `{ref}` no longer exists but is still referenced at "
                       + ", ".join(f"`{w}`" for w in where) + "; fix by hand in both API files")
    out = json.dumps(d, indent=2)
    return out + ("\n" if raw.endswith("\n") else ""), log


def _block(lines: list[str], start: int, indent: int) -> int:
    """Index after the YAML block that starts at `start` (a key at `indent`)."""
    i = start + 1
    while i < len(lines):
        ln = lines[i]
        if ln.strip() and (len(ln) - len(ln.lstrip(" "))) <= indent and not ln.lstrip().startswith("- ") \
                or (ln.strip() and (len(ln) - len(ln.lstrip(" "))) < indent):
            break
        i += 1
    return i


_YPROP = re.compile(r"^        ('[^']*'|\"[^\"]*\"|[^\s:'\"\-][^:]*):")


def apply_yaml(text: str, edits: list[Edit], version: str | None) -> tuple[str, list[str]]:
    """The edited USDM_API.yaml text (line edits in the file's own style) and a log.
    Raises ApplyError when the file's layout is not the one expected."""
    lines = text.split("\n")
    log = []
    if "  schemas:" not in lines:
        raise ApplyError("USDM_API.yaml has no `  schemas:` line (components/schemas at 2-space indent)")
    sch_start = lines.index("  schemas:")

    def find_schema(name):
        for i in range(sch_start + 1, _block(lines, sch_start, 2)):
            if re.match(rf"^    ['\"]?{re.escape(name)}['\"]?:\s*$", lines[i]):
                return i
        return None

    def section(s, key):
        """(key line, end, inline-empty?) of `      key:` in the schema at line s; (None, schema end, False)."""
        e = _block(lines, s, 4)
        for i in range(s + 1, e):
            if lines[i] == f"      {key}:":
                return i, _block(lines, i, 6), False
            if re.match(rf"^      {key}:\s*(\[\]|\{{\}})\s*$", lines[i]):
                return i, i + 1, True
        return None, e, False

    def prop_keys(s):
        p, pe, _ = section(s, "properties")
        if p is None:
            return []
        return [(m.group(1).strip("'\""), i) for i in range(p + 1, pe) if (m := _YPROP.match(lines[i]))]

    def req_items(s):
        rq, re_, _ = section(s, "required")
        if rq is None:
            return []
        return [(lines[i][8:].strip().strip("'\""), i) for i in range(rq + 1, re_) if lines[i].startswith("      - ")]

    def drop(s, n):
        i = next((i for k, i in prop_keys(s) if k == n), None)
        if i is not None:
            del lines[i:_block(lines, i, 8)]
        j = next((j for k, j in req_items(s) if k == n), None)
        if j is not None:
            del lines[j]

    for e in edits:
        if e.op == "new_schema":
            if find_schema(e.schema) is not None:
                log.append(f"YAML: `{e.schema}` already exists; left unchanged")
                continue
            end = _block(lines, sch_start, 2)
            names = [(i, m.group(1)) for i in range(sch_start + 1, end)
                     if (m := re.match(r"^    ['\"]?([^'\":\s][^'\":]*)['\"]?:\s*$", lines[i]))]
            at = next((i for i, n in names if n > e.schema), end)
            lines[at:at] = to_yaml({e.schema: e.body}, 4)
            log.append(f"YAML: added schema `{e.schema}`")
            continue
        s = find_schema(e.schema)
        if e.op == "del_schema":
            if s is None:
                log.append(f"YAML: schema `{e.schema}` not found; nothing to remove")
            else:
                del lines[s:_block(lines, s, 4)]
                log.append(f"YAML: removed schema `{e.schema}`")
            continue
        if s is None:
            log.append(f"YAML: schema `{e.schema}` not found; skipped `{e.name}`")
            continue
        keys = [k for k, _ in prop_keys(s)]
        drops = resolve_drops(e, keys)
        if e.op == "del_prop":
            if not drops:
                log.append(f"YAML: `{e.schema}` has no property for UML `{e.name}`; nothing removed")
                continue
            for n in drops:
                drop(s, n)
            log.append(f"YAML: removed `{e.schema}.{'`, `'.join(drops)}`")
            continue
        anchor = anchor_after(keys, drops)
        ranchor = anchor_after([k for k, _ in req_items(s)], drops)
        for n in drops:
            drop(s, n)
        p, _, inline = section(s, "properties")
        if p is None:
            lines.insert(s + 1, "      properties:")
        elif inline:
            lines[p] = "      properties:"
        at = next((i for k, i in prop_keys(s) if k == anchor), None) if anchor else None
        if at is None:
            at = section(s, "properties")[1]
        lines[at:at] = to_yaml({e.name: e.body}, 8)
        if e.req:
            rq, re_, inline = section(s, "required")
            if rq is None:
                lines[re_:re_] = ["      required:", f"      - {y_scalar(e.name)}"]
            else:
                if inline:
                    lines[rq] = "      required:"
                at = next((i for k, i in req_items(s) if k == ranchor), None) if ranchor else None
                lines.insert(at if at is not None else section(s, "required")[1], f"      - {y_scalar(e.name)}")
        gone = [n for n in drops if n != e.name]
        log.append(f"YAML: set `{e.schema}.{e.name}`" + (" (required)" if e.req else "") +
                   (f", replacing `{'`, `'.join(gone)}`" if gone else ""))
    if version:
        for i, ln in enumerate(lines):
            if ln == "info:":
                for j in range(i + 1, len(lines)):
                    if re.match(r"^  version:", lines[j]):
                        lines[j] = f"  version: {version}"
                        log.append(f"YAML: info.version = {version}")
                        break
                    if lines[j] and not lines[j].startswith(" "):
                        break
                break
    return "\n".join(lines), log


def apply_api(repo: Path, tmp: Path, edits: list[Edit], version: str | None) -> list[str]:
    """Apply the edits to both API files, or to neither: both texts are built in memory and checked
    to agree (schemas, properties, required lists of every schema touched) before either is written."""
    jp, yp = repo / U.API_JSON, repo / U.API_YAML
    try:
        jtext, jlog = apply_json(jp.read_text(encoding="utf-8"), edits, version)
        ytext, ylog = apply_yaml(yp.read_text(encoding="utf-8"), edits, version)
    except ApplyError as e:
        raise ApplyError(f"{e}. Neither USDM_API.json nor USDM_API.yaml was changed.") from None
    except Exception as e:  # noqa: BLE001 - any failure must leave both files untouched
        raise ApplyError(f"{type(e).__name__}: {e}. Neither USDM_API.json nor USDM_API.yaml was changed.") from e
    probe = tmp / "USDM_API.applied.yaml"
    probe.write_text(ytext, encoding="utf-8")
    js, ys = U.api_schema_props(json.loads(jtext)), U.yaml_schemas(probe)
    bad = []
    for sch in sorted({e.schema for e in edits}):
        if (sch in js) != (sch in ys):
            bad.append(f"`{sch}` exists in {'JSON' if sch in js else 'YAML'} only")
        elif sch in js and js[sch] != ys[sch]:
            bad.append(f"`{sch}` properties/required differ (JSON {sorted(js[sch]['props'])} "
                       f"req {sorted(js[sch]['required'])}; YAML {sorted(ys[sch]['props'])} "
                       f"req {sorted(ys[sch]['required'])})")
    if bad:
        raise ApplyError("the edited JSON and YAML would not agree: " + "; ".join(bad) +
                         ". Neither USDM_API.json nor USDM_API.yaml was changed.")
    jp.write_text(jtext, encoding="utf-8")
    yp.write_text(ytext, encoding="utf-8")
    return jlog + ylog


# --------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", default=".")
    ap.add_argument("--ref", help="model to propose changes for (default: working tree)")
    ap.add_argument("--base", default="main", help="previous release to diff against (default: main)")
    ap.add_argument("--model", choices=["qea", "xmi"], default="qea")
    ap.add_argument("--out", help="write the Markdown change pack here (default: stdout)")
    ap.add_argument("--csv", help="also write the CT row drafts as CSV (columns of 'DDF Entities&Attributes')")
    ap.add_argument("--apply", action="store_true",
                    help="write the section 3 API edits into the working-tree USDM_API.json and USDM_API.yaml")
    ap.add_argument("--set-version", help="with --apply, also set info.version in both API files (e.g. 4.1.0)")
    args = ap.parse_args()
    if args.apply and args.ref:
        sys.exit("--apply edits the working tree; run it without --ref")

    repo = Path(args.repo).resolve()
    src = Src(repo)
    try:
        cur, base = src.model(args.ref, args.model), src.model(args.base, args.model)
        rels = relationship_types(src.path(args.ref, U.DATA_STRUCTURE))
        ct_last = ct_last_row(src.path(args.ref, U.CT))
        added, removed, changes, cls_changes = diff_models(cur, base)
        new_set = set(added)
        edits = api_edits(cur, base, changes, rels)
        L: list[str] = []
        w = L.append
        label = args.ref or "working tree"
        w(f"# USDM change pack: `{label}` vs `{args.base}`\n")
        w(f"UML source: `.{args.model}`. Generated drafts: every `TBD` and `<…>` needs a person (C-codes, "
          "definitions, codelists, wording). " +
          ("The section 3 API edits were applied to the working tree (see the end)." if args.apply
           else "Nothing in the repository was changed.") + "\n")

        # 1 ------------------------------------------------------------------
        w("## 1. UML changes\n")
        if not (added or removed or changes or cls_changes):
            w("No differences in the USDM package.\n")
        for c in added:
            k = cur.classes[c]
            w(f"- **New class `{c}`**" + (" (abstract)" if k.abstract else "") +
              (f", specialises {k.supers}" if k.supers else ""))
            for p in k.props.values():
                w(f"  - `{p.name}`: {p.type} {p.card} ({p.kind})")
        for c in removed:
            w(f"- **Removed class `{c}`**")
        for c, prop, kind, old, new in changes:
            if kind == "added":
                w(f"- `{c}.{prop}` added: {new.type} {new.card} ({new.kind})")
            elif kind == "removed":
                w(f"- `{c}.{prop}` removed (was {old.type} {old.card})")
            else:
                w(f"- `{c}.{prop}` changed: {old.type} {old.card} → {new.type} {new.card}")
        for c, a, b in cls_changes:
            w(f"- `{c}` class change: abstract {a.abstract}→{b.abstract}, supers {a.supers}→{b.supers}")
        w("")

        # 2 ------------------------------------------------------------------
        w("## 2. UML hygiene\n")
        hyg = 0
        no_id = sorted(n for n, c in base.classes.items() if not c.abstract and "id" not in base.all_props(n))
        for c in added:
            k = cur.classes[c]
            if not k.abstract and "id" not in cur.all_props(c):
                w(f"- `{c}` has no `id`. " + (f"Every concrete class in `{args.base}` has `id` (own or inherited) "
                  "and every API schema requires it." if not no_id else
                  f"Concrete classes without one in `{args.base}`: {', '.join(no_id)}; confirm which pattern applies."))
                hyg += 1
        touched = [(c, p) for c in added for p in cur.classes[c].props.values()] + \
                  [(c, new) for c, _, kind, _, new in changes if new is not None]
        for c, p in touched:
            if p.kind == "attribute" and is_prim(p.type) and p.type != p.type[:1].upper() + p.type[1:]:
                w(f"- `{c}.{p.name}` uses type `{p.type}`; the model convention is `{p.type[:1].upper() + p.type[1:]}`.")
                hyg += 1
        for c, prop, kind, old, new in changes:
            if kind == "added" and new.required:
                concrete = cur.concrete_for(c)
                w(f"- `{c}.{prop}` is required ({new.card}). Every existing `{', '.join(concrete)}` instance "
                  f"(including the examples) becomes invalid: a breaking change unless it is made optional.")
                hyg += 1
            if kind == "changed" and old.type != new.type and old.type in ("Code", "AliasCode"):
                w(f"- `{c}.{prop}` changed from {old.type} to {new.type}: it can no longer be validated against "
                  "a codelist. Confirm that is intended.")
                hyg += 1
        if not hyg:
            w("No issues found.")
        w("")

        # 3 ------------------------------------------------------------------
        w("## 3. API drafts (`USDM_API.json` and `USDM_API.yaml`)\n")
        w("Make every edit in both files. Each class has an `-Input` and an `-Output` schema; they differ only "
          "in the `-Input`/`-Output` suffix of `$ref`s.\n")
        assoc_notes = []
        for c in added:
            if cur.classes[c].abstract:
                w(f"### `{c}` (abstract): no schema; its properties go on each concrete subclass\n")
                continue
            for io in ("Input", "Output"):
                sch = class_schema(cur, c, io, rels, new_set)
                w(f"### New schema `{c}-{io}`\n")
                w("```json")
                w(f'"{c}-{io}": ' + json.dumps(sch, indent=2))
                w("```\n")
                w("YAML (under `components: schemas:`, alphabetical position):\n")
                w("```yaml")
                L.extend(to_yaml({f"{c}-{io}": sch}, 4))
                w("```\n")
            for p in cur.all_props(c).values():
                if p.kind == "association":
                    k, why = rel_kind(cur, c, p, rels, new_set)
                    assoc_notes.append(f"`{c}.{p.name}` → **{k}** ({why})")
        by_class: dict[str, list] = {}
        for c, prop, kind, old, new in changes:
            by_class.setdefault(c, []).append((prop, kind, old, new))
        for c, items in by_class.items():
            targets = cur.concrete_for(c)
            w(f"### Changes to `{c}`" + (f" (apply to {', '.join(f'`{t}`' for t in targets)})"
                                         if targets != [c] else "") + "\n")
            for prop, kind, old, new in items:
                if kind == "removed":
                    names = ", ".join(f"`{x}`" for x in U.api_name_candidates(old))
                    w(f"- Remove the API property for `{prop}` (named {names} depending on its form; also its "
                      "`required` entry) in every `-Input`/`-Output` schema above.")
                    continue
                k = rel_kind(cur, c, new, rels, new_set) if new.kind == "association" else ("", "")
                if new.kind == "association":
                    assoc_notes.append(f"`{c}.{prop}` → **{k[0]}** ({k[1]})")
                for io in ("Input", "Output"):
                    n, s, req = prop_schema(cur, c, new, io, k[0])
                    old_names = [x for x in U.api_name_candidates(old) if x != n] if old is not None else []
                    w(f"- `-{io}`: {'set' if kind == 'changed' else 'add'} property `{n}`"
                      + ("; add to `required`" if req else "; not required")
                      + (f"; remove the old property if it is named one of {', '.join(f'`{x}`' for x in old_names)}"
                         if old_names else "") + ":")
                    w("  ```json")
                    w("  " + json.dumps({n: s}))
                    w("  ```")
                    w("  ```yaml")
                    L.extend("  " + line for line in to_yaml({n: s}, 0))
                    w("  ```")
            w("")
        extra = [e for e in edits if e.note]
        if extra:
            w("### Removed classes, class changes and inherited properties\n")
            w("Edits that follow from removed classes, abstract/concrete or superclass changes, or a change "
              "in the concrete subclasses an `anyOf` lists:\n")
            for e in extra:
                if e.op == "new_schema":
                    w(f"- Add schema `{e.schema}` ({e.note}):")
                    w("  ```json")
                    w("  " + json.dumps({e.schema: e.body}))
                    w("  ```")
                elif e.op == "del_schema":
                    w(f"- Remove schema `{e.schema}` ({e.note}), and every `$ref` to it")
                elif e.op == "del_prop":
                    w(f"- `{e.schema}`: remove the API property for `{e.name}` and its `required` entry ({e.note})")
                else:
                    w(f"- `{e.schema}`: set property `{e.name}`" + ("; add to `required`" if e.req else "; not required")
                      + f" ({e.note}):")
                    w("  ```json")
                    w("  " + json.dumps({e.name: e.body}))
                    w("  ```")
            w("")
        if assoc_notes:
            w("### Association form: confirm each\n")
            w("The UML does not say whether an association is an owned object (**Value**: nested schema) or an "
              "id reference (**Ref**: `<role>Id` / `<role>Ids` string). The drafts above assume:\n")
            for n in assoc_notes:
                w(f"- {n}")
            w("")
        w("Also bump `info.version` in both API files to the release version.\n")

        # 4 ------------------------------------------------------------------
        w("## 4. CT row drafts (`USDM_CT.xlsx`, sheet `DDF Entities&Attributes`)\n")
        w("Conventions: no row for `id`; primitives are `Attribute`; Code/Quantity/… typed attributes are "
          "`Complex Datatype Relationship`; class associations are `Relationship` (no C-code, templated "
          "definition, `N/A`). Subclasses repeat inherited rows with `Inherited From` set. Every row must come "
          "after its entity's `Entity` row, or DDF-RA-Tools stops with KeyError.\n")
        all_rows = []
        for c in added:
            k = cur.classes[c]
            if k.abstract:
                continue
            props = []
            for p in cur.all_props(c).values():
                owner = next((s for s in k.supers if p.name in cur.all_props(s)), None)
                props.append((p, owner))
            all_rows += ct_rows_for(cur, c, props, True)
        for c, items in by_class.items():
            for t in cur.concrete_for(c):
                props = [(new, c if t != c else None) for _, kind, _, new in items if kind in ("added",)]
                rows = ct_rows_for(cur, t, props, False)
                if rows:
                    where = f"after sheet row {ct_last[t]}" if t in ct_last else "after its Entity row"
                    w(f"- `{t}`: add {len(rows)} row(s) {where} (end of the `{t}` block)")
                all_rows += rows
            for prop, kind, old, new in items:
                if kind == "removed":
                    w(f"- Remove the `{prop}` rows for {', '.join(cur.concrete_for(c)) or c}")
                elif kind == "changed":
                    w(f"- Review the `{prop}` rows for {', '.join(cur.concrete_for(c)) or c} "
                      f"(Role / Has Value List may change: {old.type} {old.card} → {new.type} {new.card})")
        cols = ["Entity Name", "Role", "Inherited From", "Logical Data Model Name", "NCI C-code",
                "CT Item Preferred Name", "Synonym(s)", "Definition", "Has Value List", "Codelist URL"]
        if all_rows:
            w("")
            w("| " + " | ".join(cols) + " |")
            w("|" + " -- |" * len(cols))
            for row in all_rows:
                w("| " + " | ".join(str(row[c]).replace("|", "\\|") for c in cols) + " |")
            w("")
            w("For each coded attribute, add the codelist to `DDF valid value sets` if it is a new DDF "
              "codelist, and record the change in `USDM_CT_Changes.xlsx`. Candidate C-codes and "
              "definitions can be looked up in the NCI Thesaurus (EVS Explore).\n")
        if args.csv and all_rows:
            with open(args.csv, "w", newline="", encoding="utf-8") as f:
                wr = csv.DictWriter(f, fieldnames=cols)
                wr.writeheader()
                wr.writerows(all_rows)
            w(f"CT drafts also written to `{args.csv}`.\n")

        # 5 ------------------------------------------------------------------
        w("## 5. Downstream checklist\n")
        affected = set(added) | set(by_class)
        concrete_aff = set()
        for c in affected:
            concrete_aff |= set(cur.concrete_for(c)) | {c}
        owners = {c for c, k in cur.classes.items() for p in k.props.values()
                  if p.kind == "association" and set(p.type.split("|")) & set(added)}
        concrete_aff |= {s for o in owners for s in cur.concrete_for(o)}
        usage = example_usage(repo, args.ref, concrete_aff)
        w("- [ ] Export `USDM_UML.xmi` (and PNG views) from EA; set the `USDM` diagram version")
        w("- [ ] Apply section 3 to `USDM_API.json` and `USDM_API.yaml`; bump `info.version`")
        w("- [ ] Apply section 4 to `USDM_CT.xlsx`; log in `USDM_CT_Changes.xlsx`")
        w("- [ ] Run the `usdm-release-check` skill, push, let CI regenerate, pull, confirm `alignment.csv` is header-only")
        w("- [ ] CORE rules: run the `usdm-core-rules-audit` skill with `--base " + args.base +
          "`; add codelist rules for new coded attributes; record in `USDM_CORE_Rules_Changes.xlsx`")
        if usage:
            w("- [ ] Example files that contain affected classes (update them and `usdmVersion`):")
            for f, cs in sorted(usage.items()):
                w(f"  - `{f}`: " + ", ".join(f"{c} ×{n}" for c, n in sorted(cs.items())))
        else:
            w("- [ ] Example files: none contain the affected classes; update `usdmVersion` only")
        w("- [ ] `Documents/Mappings/*.xlsx`: map M11 / ClinicalTrials.gov / CTIS / SDTM fields to the new content")
        w("- [ ] Informative model diagram (`Documents/DDF USDM Model Informative.*`)")
        w("- [ ] Implementation Guide (`Deliverables/IG/USDM-IG.pdf`)")
        if args.apply:
            try:
                log = apply_api(repo, src.tmp, edits, args.set_version)
            except ApplyError as e:
                sys.exit(f"--apply failed: {e}")
            w("\n## Applied to the working tree\n")
            L.extend(f"- {x}" for x in log)
        text = "\n".join(L) + "\n"
    finally:
        shutil.rmtree(src.tmp, ignore_errors=True)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"wrote {args.out}")
    else:
        print(text)


if __name__ == "__main__":
    main()
