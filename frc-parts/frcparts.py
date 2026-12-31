#!/usr/bin/env python3
"""Search the FRC parts catalog, download CAD from each manufacturer's own site, and get it ready to place.

Needs Python 3.8 or later and nothing else.

  python frcparts.py add WCP-0940 REV-11-1850 --into robot/project
                                                put real parts into a 3D Builds design, colored and with mounting points
  python frcparts.py add @drivebase @electronics --into robot/project
                                                swerve, motors, tube; controller, power hub, radio, breaker, battery
  python frcparts.py search kraken x60          find parts by words
  python frcparts.py search bearing --brand rev --category bearings
  python frcparts.py show WCP-0940              everything known about one part
  python frcparts.py get WCP-0940 REV-21-1650   download CAD into ./cad, colored, for any CAD tool
  python frcparts.py list                       categories and how many parts each has
  python frcparts.py check --brand andymark     test download links

Add --json to search, show, get and list for output that a program or an AI agent can read.
"""
import argparse
import concurrent.futures
import html
import io
import json
import re
import shutil
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
AGENT = "Mozilla/5.0 (compatible; frc-parts-library/1.0)"
CAD_ENDINGS = (".step", ".stp", ".x_t", ".x_b", ".sldprt", ".sldasm", ".igs", ".iges", ".stl", ".3mf")
MAX_BYTES = 400 * 1024 * 1024


# Parts that nearly every robot has. `add @drivebase` puts all of a group into the design at once.
GROUPS = {
    "@drivebase": ["sds-mk5n-a", "sds-mk5n-b", "WCP-0940", "WCP-0941", "WCP-1025", "WCP-1903", "WCP-1904"],
    "@electronics": ["systemcore", "REV-11-1850", "vh-109-v1.5", "am-0282", "WCP-1492", "am-3583", "ctre-pigeon-2-0"],
}


def load():
    with open(HERE / "catalog.json", encoding="utf-8") as f:
        return json.load(f)["parts"]


def norm(s):
    return re.sub(r"[^a-z0-9.]+", "", s.lower())


def numbers(part):
    return [s["part_number"] for s in part["sources"] if s.get("part_number")]


def find(parts, key):
    """One part by its id or by any manufacturer's part number."""
    k = norm(key)
    for p in parts:
        if norm(p["id"]) == k:
            return p
    for p in parts:
        if any(norm(n) == k for n in numbers(p)):
            return p
    return None


def same_number(parts, key, chosen):
    """Ids of other parts that carry the same part number, such as other lengths of one spacer."""
    k = norm(key)
    if norm(chosen["id"]) != k and k not in map(norm, numbers(chosen)):
        return []
    return [p["id"] for p in parts if p is not chosen and any(norm(n) == k for n in numbers(p))]


def matches(p, args):
    text = " ".join([p["id"], p["name"], p["category"], p["group"], p.get("also", "")]
                    + [s["manufacturer"] + " " + s.get("part_number", "") for s in p["sources"]]).lower()
    if getattr(args, "brand", None):
        want = norm(args.brand)
        short = {"wcp": "westcoastproducts", "rev": "revrobotics", "am": "andymark", "ttb": "thethriftybot",
                 "thriftybot": "thethriftybot", "ctre": "crosstheroadelectronics", "ctr": "crosstheroadelectronics",
                 "sds": "swervedrivespecialties", "swyft": "swyftrobotics"}.get(want, want)
        if not any(short in norm(s["manufacturer"]) for s in p["sources"]):
            return False
    if getattr(args, "category", None) and norm(args.category) not in norm(p["category"]):
        return False
    if getattr(args, "has_cad", False) and not cad_of(p):
        return False
    return all(w.lower() in text for w in getattr(args, "words", []))


def cad_of(p):
    """The sources that have a file to download."""
    return [s for s in p["sources"] if s.get("cad_url") and s.get("cad_kind") != "folder"]


def line(p):
    have = "manufacturer's CAD" if cad_of(p) else "no file to download"
    return f"{p['id']:<34} {p['name']}  [{have}]"


def ask(url, limit=MAX_BYTES, tries=3):
    """Get a URL. Returns (bytes, final url, content type)."""
    parts = urllib.parse.urlsplit(url)
    url = urllib.parse.urlunsplit(parts._replace(path=urllib.parse.quote(urllib.parse.unquote(parts.path))))
    for n in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": AGENT})
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read(limit)
                return data, r.geturl(), r.headers.get("Content-Type", "")
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or n == tries - 1:
                raise
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if n == tries - 1:
                raise
        time.sleep(2 * (n + 1))


def ending(data):
    """What kind of CAD file this is, by its first bytes, or None if it isn't one."""
    head = data[:4096]
    if b"ISO-10303-21" in head:
        return ".step"
    if head[:2] == b"PK":
        return ".zip"
    if b"PARASOLID" in head or b"**ABCDEFGHIJKLMNOPQRSTUVWXYZ" in head:
        return ".x_t"
    if head[:8] == b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1":
        return ".sldprt"
    return None


def fetch(url, limit=MAX_BYTES):
    data, final, kind = ask(url, limit)
    if ending(data) is None and "drive.google.com" in url:
        # Google asks for a click when a file is too large for its virus scan.
        m = re.search(r"[?&]id=([\w-]+)", url)
        page = data[:20000].decode("utf-8", "replace")
        if m and "download" in page:
            fields = dict(re.findall(r'name="(\w+)" value="([^"]*)"', page))
            fields.update(id=m[1], export="download", confirm=fields.get("confirm", "t"))
            query = urllib.parse.urlencode({k: html.unescape(v) for k, v in fields.items()})
            data, final, kind = ask("https://drive.usercontent.google.com/download?" + query, limit)
    return data


def safe(name):
    return re.sub(r"[^\w.\- ]+", "_", name).strip(" .") or "part"


def save(p, out, key=""):
    """Download one part. Returns a dict that says what happened.

    A part can have equal numbers from several manufacturers. The number that was asked for comes first.
    """
    res = {"id": p["id"], "name": p["name"], "files": [], "from": None, "note": None, "url": None}
    notes = []
    order = [s for s in p["sources"] if s.get("cad_url")]
    order.sort(key=lambda s: norm(s.get("part_number", "")) != norm(key))
    asked = [s["manufacturer"] for s in p["sources"] if key and norm(s.get("part_number", "")) == norm(key)]
    for s in order:
        if s["cad_kind"] == "folder":
            notes.append(f"{s['manufacturer']} keeps this in a shared folder. Open it in a browser: {s['cad_url']}")
            continue
        number = s.get("part_number", "")
        # Several sizes can share one part number. Those are saved under their own ids.
        own = norm(number) == norm(p["id"]) or s is not p["sources"][0]
        stem = safe(number if number and own else p["id"])
        old = [f for f in out.glob(glob_safe(stem) + ".*") if f.suffix.lower() in CAD_ENDINGS] if out.exists() else []
        if old:
            res.update(files=[str(f) for f in old], **{"from": s["manufacturer"]}, note="already here", url=s["cad_url"])
            return res
        try:
            data = fetch(s["cad_url"])
        except Exception as e:
            notes.append(f"{s['manufacturer']}: {e}")
            continue
        end = ending(data)
        if end is None:
            notes.append(f"{s['manufacturer']}'s link did not give a CAD file: {s['cad_url']}")
            continue
        out.mkdir(parents=True, exist_ok=True)
        if end == ".zip":
            res["files"] = unzip(data, out, stem)
            if not res["files"]:
                notes.append(f"{s['manufacturer']}'s zip has no CAD file in it: {s['cad_url']}")
                continue
        else:
            f = out / (stem + end)
            f.write_bytes(data)
            res["files"] = [str(f)]
        res["from"] = s["manufacturer"]
        res["url"] = s["cad_url"]
        if asked and s["manufacturer"] not in asked:
            notes.append(f"This is {s['manufacturer']}'s equal part, {number}")
        res["note"] = "; ".join(notes + [s["note"]] if s.get("note") else notes) or None
        return res
    pages = [s["page"] for s in p["sources"] if s.get("page")]
    for s in p["sources"]:  # a file that the user put there by hand
        stem = safe(s.get("part_number") or p["id"])
        own = [f for f in out.glob(glob_safe(stem) + ".*") if f.suffix.lower() in CAD_ENDINGS] if out.exists() else []
        if own:
            res.update(files=[str(f) for f in own], **{"from": s["manufacturer"]}, note="from the file you put there")
            return res
    if not notes:
        notes.append("No CAD link in the catalog." + (" Try the product page: " + pages[0] if pages else ""))
    res["note"] = "; ".join(notes)
    return res


def glob_safe(s):
    return re.sub(r"([*?\[])", r"[\1]", s)


def unzip(data, out, stem):
    files = []
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        good = [i for i in z.infolist() if not i.is_dir() and i.filename.lower().endswith(CAD_ENDINGS)
                and "__MACOSX" not in i.filename and i.file_size <= MAX_BYTES]
        for i in good:
            # Only the file's own name is used, so nothing can land outside the folder.
            name = safe(Path(i.filename.replace("\\", "/")).name)
            f = out / (f"{stem}{Path(name).suffix.lower()}" if len(good) == 1 else f"{stem} {name}")
            with z.open(i) as src, open(f, "wb") as dst:
                shutil.copyfileobj(src, dst)
            files.append(str(f))
    return files


def cmd_search(args, parts):
    hits = [p for p in parts if matches(p, args)]
    if args.json:
        print(json.dumps(hits[:args.limit], indent=1, ensure_ascii=False))
    else:
        for p in hits[:args.limit]:
            print(line(p))
        if len(hits) > args.limit:
            print(f"... and {len(hits) - args.limit} more. Add words, or --limit {len(hits)}.")
        if not hits:
            print("Nothing found. Try fewer words, or: python frcparts.py list")
    return 0 if hits else 1


def cmd_show(args, parts):
    p = find(parts, args.part)
    if not p:
        print(f"Not in the catalog: {args.part}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(p, indent=1, ensure_ascii=False))
        return 0
    print(f"{p['name']}\n  id        {p['id']}\n  category  {p['category']}, {p['group']}")
    for s in p["sources"]:
        print(f"  {s['manufacturer']} {s.get('part_number', '')}".rstrip())
        for k, label in (("cad_url", "CAD"), ("page", "page"), ("note", "note")):
            if s.get(k):
                print(f"    {label:<5} {s[k]}")
    return 0


def with_colors(r, fits):
    """Give a file that was just downloaded its colors, in place. Shapes stay as they are."""
    import ready
    files, notes = [], []
    for f in map(Path, r["files"]):
        files.append(str(f))
        if f.suffix.lower() not in (".step", ".stp", ".x_t"):
            continue
        fit = fits.get(r["url"])
        if fit and len(r["files"]) > 1 and f.stat().st_size != fit["bytes"]:
            fit = None  # another file from the same zip
        text, colors, more = ready.step_text(f, fit, r["name"], r["from"])
        if f.suffix.lower() == ".x_t":
            f = f.with_suffix(".step")
            files.append(str(f))
        f.write_text(text, encoding="latin-1", newline="\n")
        notes += ["Colors: " + colors] + more
    r.update(files=files, note="; ".join(filter(None, [r["note"]] + notes)) or None)
    return r


def cmd_get(args, parts):
    import ready
    fits = ready.fits()
    results, bad, todo, others = [], 0, [], {}
    for key in args.parts:
        p = find(parts, key)
        if p:
            todo.append((p, key))
            others[p["id"]] = same_number(parts, key, p)
        else:
            bad += 1
            results.append({"id": key, "files": [], "from": None, "note": "not in the catalog"})
    out = Path(args.out)

    def one(t):
        r = save(t[0], out, t[1])
        if not r["files"] or args.plain or r["note"] == "already here":
            return r
        try:
            return with_colors(r, fits)
        except Exception as e:
            r["note"] = "; ".join(filter(None, [r["note"], f"Not colored: {type(e).__name__}: {e}"]))
            return r
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        for r in pool.map(one, todo):
            if others[r["id"]]:
                also = "The same part number also covers: " + ", ".join(others[r["id"]])
                r["note"] = "; ".join(filter(None, [r["note"], also]))
            results.append(r)
            bad += not r["files"]
    if args.json:
        print(json.dumps(results, indent=1, ensure_ascii=False))
    else:
        for r in results:
            if r["files"]:
                print(f"{r['id']}: {', '.join(r['files'])}  (from {r['from']})")
            else:
                print(f"{r['id']}: no file")
            if r["note"]:
                print(f"    {r['note']}")
    return 1 if bad else 0


def cmd_add(args, parts):
    """Put parts into a 3D Builds design: the manufacturer's file, colored, with named mounting points."""
    import part_colors
    import ready
    into = Path(args.into)
    cad = Path(args.cad) if args.cad else into.resolve().parent / "cad"
    fits, todo, results = ready.fits(), [], []
    for key in dict.fromkeys(k for part in args.parts for k in GROUPS.get(part.lower(), [part])):
        p = find(parts, key)
        if p:
            todo.append((p, key))
        else:
            results.append({"id": key, "ready": False, "note": "not in the catalog"})

    def one(t):
        p, key = t
        r = save(p, cad / "original", key)
        res = {"id": p["id"], "name": p["name"], "ready": False, "from": r["from"], "note": r["note"]}
        good = [f for f in r["files"] if Path(f).suffix.lower() in (".step", ".stp", ".x_t")]
        if not good:
            if r["files"]:
                res["note"] = "Only a kind of file that can't be opened here: " + ", ".join(r["files"])
            return res
        path = Path(max(good, key=lambda f: Path(f).stat().st_size))
        fit = fits.get(r["url"])
        source = next(s for s in p["sources"] if s.get("cad_url") == r["url"] and s["manufacturer"] == r["from"])
        number = source.get("part_number") or p["id"]
        # Sizes that share one number keep their own ids.
        name = ready.slug(number if norm(number) == norm(p["id"]) or not same_number(parts, number, p) else p["id"])
        text, colors, notes = ready.step_text(path, fit, p["name"], r["from"])
        step = cad / (name + ".step")
        step.write_text(text, encoding="latin-1", newline="\n")
        into.mkdir(parents=True, exist_ok=True)
        title = p["name"] + (f" ({number})" if source.get("part_number") else "")
        if fit and fit.get("stock"):
            color = fit["stock"].get("color") or part_colors.usual(p["name"], r["from"])
            text, more = ready.stock(title, number, r["from"], step.name, fit["stock"], color)
            use = into / (name + ".part.txt")
            res.update(use=f'part("{name}.part", length: 300 mm)', **more)
        else:
            text = ready.assembly(title, r["from"], step.name, fit, colors)
            use = into / (name + ".asm.txt")
            res["use"] = f'assembly("{name}.asm")'
            res["mounts"] = ready.told(fit)
            if fit:
                res["size_mm"] = [round(b - a, 2) for a, b in zip(*fit["box"])]
                res["box_mm"] = fit["box"]
                a = fit.get("axis") or {}
                res.update({k + "_mm": a[k] for k in ("od", "bores", "hex_bore", "hex") if a.get(k)})
                n = 0
                for h in fit.get("holes") or []:
                    res.setdefault("holes", {})["%g mm" % h["d"]] = f"hole_{n + 1} to hole_{n + len(h['at'])}"
                    n += len(h["at"])
        use.write_text(text, encoding="utf-8", newline="\n")
        res.update(ready=True, step=str(step), file=str(use), colors=colors,
                   note="; ".join(filter(None, [r["note"] if r["note"] != "already here" else None] + notes)) or None)
        if not fit:
            res["note"] = "; ".join(filter(None, [res["note"], "Not measured yet, so it has no named mounting points"]))
        return res

    def safe_one(t):
        try:
            return one(t)
        except Exception as e:
            return {"id": t[0]["id"], "name": t[0]["name"], "ready": False, "note": f"{type(e).__name__}: {e}"}
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        results += pool.map(safe_one, todo)
    steps = [str(Path(r["step"]).resolve()) for r in results if r["ready"]]
    missing = [r["id"] for r in results if not r["ready"]]
    if args.json:
        print(json.dumps({"parts": results, "import_these": steps, "missing": missing}, indent=1, ensure_ascii=False))
    else:
        for r in results:
            print(f"{r['id']}: {r['use'] if r['ready'] else 'NOT READY'}")
            for k in ("size_mm", "stock_mm", "od_mm", "bores_mm", "hex_bore_mm", "mounts", "holes", "note"):
                if r.get(k):
                    v = r[k]
                    print(f"    {k}: " + ("; ".join(f"{a} = {b}" for a, b in v.items()) if isinstance(v, dict) else str(v)))
        if steps:
            print("\nNow run imports.add on the design folder with:\n" + json.dumps({"files": steps}))
            print('If the design already has an older file of the same name, import that one again with '
                  '"replaces": {"file": "NAME.step", "as": "revision"}')
        if missing:
            print("\nNo file for: " + ", ".join(missing))
    return 1 if missing else 0


def cmd_list(args, parts):
    tree = {}
    for p in parts:
        tree.setdefault(p["category"], {}).setdefault(p["group"], 0)
        tree[p["category"]][p["group"]] += 1
    if args.json:
        print(json.dumps(tree, indent=1, ensure_ascii=False))
    else:
        for c, groups in tree.items():
            print(f"{c} ({sum(groups.values())})")
            if args.groups:
                for g, n in groups.items():
                    print(f"    {g} ({n})")
    return 0


def cmd_check(args, parts):
    """Ask for the start of each file, a few at a time, so no manufacturer's site is loaded heavily."""
    seen, todo = set(), []
    for p in parts:
        if not matches(p, args):
            continue
        for s in p["sources"]:
            u = s.get("cad_url")
            if u and u not in seen and s["cad_kind"] != "folder" and (not args.brand or matches({**p, "sources": [s]}, args)):
                seen.add(u)
                todo.append((s["manufacturer"], s.get("part_number") or p["id"], u))

    def one(t):
        try:
            return t, ending(fetch(t[2], 65536)) is not None, ""
        except Exception as e:
            return t, False, str(e)
    ok = 0
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        for t, good, why in pool.map(one, todo):
            ok += good
            if not good:
                print(f"FAILED {t[0]} {t[1]} {t[2]} {why}".rstrip(), flush=True)
    print(f"{ok} of {len(todo)} links gave a CAD file.")
    return 0 if ok == len(todo) else 1


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = a.add_subparsers(dest="cmd", required=True)

    def filters(s, words=True):
        if words:
            s.add_argument("words", nargs="*", help="words that must all appear")
        s.add_argument("--brand", help="such as wcp, rev, andymark, thriftybot, ctre, sds, swyft")
        s.add_argument("--category", help="part of a category's name, such as gears")

    s = sub.add_parser("search", help="find parts by words")
    filters(s)
    s.add_argument("--has-cad", action="store_true", help="only parts with a file to download")
    s.add_argument("--limit", type=int, default=40)
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("show", help="everything known about one part")
    s.add_argument("part")
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("get", help="download CAD")
    s.add_argument("parts", nargs="+", help="part numbers or ids")
    s.add_argument("-o", "--out", default="cad", help="folder (default: cad)")
    s.add_argument("--plain", action="store_true", help="leave each file exactly as the manufacturer has it, without colors")
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("add", help="put parts into a 3D Builds design, colored and ready to place")
    s.add_argument("parts", nargs="+", help="part numbers or ids, or a group: " + ", ".join(GROUPS))
    s.add_argument("--into", required=True, help="the design's folder, the one with main.asm.txt")
    s.add_argument("--cad", help="folder for the STEP files (default: cad, beside the design's folder)")
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("list", help="categories")
    s.add_argument("--groups", action="store_true")
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("check", help="test download links")
    filters(s)
    args = a.parse_args()
    return globals()["cmd_" + args.cmd](args, load())


if __name__ == "__main__":
    try:
        sys.exit(main())
    except BrokenPipeError:
        sys.exit(0)
    except KeyboardInterrupt:
        sys.exit(130)
