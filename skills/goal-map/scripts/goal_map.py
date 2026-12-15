"""Maintain a local goal map and display it as text or standalone HTML."""
import argparse
import json
import re
import sqlite3
import sys
from html import escape
from pathlib import Path


OUTCOMES = ("supports", "rules-out", "obstruction", "mixed", "inconclusive")
STATES = ("open", "active", "waiting", "blocked", "set-aside")


def label(text):
    value = text.strip()
    if not value:
        raise argparse.ArgumentTypeError("supply a nonempty value")
    return value


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("map", type=Path, help="shared local .sqlite file")
    commands = parser.add_subparsers(dest="command", required=True)
    init = commands.add_parser("init")
    init.add_argument("title", type=label)
    for name in ("add", "link"):
        command = commands.add_parser(name)
        command.add_argument("parent")
        command.add_argument("relation", choices=("needs", "routes"))
        command.add_argument("node")
        if name == "add":
            command.add_argument("title", type=label)
    for name in ("work", "report", "accept"):
        command = commands.add_parser(name)
        command.add_argument("node")
        command.add_argument("--rev", required=True, type=int, help="revision from context")
        if name == "work":
            command.add_argument("state", choices=STATES)
            command.add_argument("note", type=label)
            command.add_argument("--owner", type=label)
        elif name == "report":
            command.add_argument("outcome", choices=OUTCOMES)
            command.add_argument("finding", type=label)
            command.add_argument("--source", required=True, type=label)
        else:
            command.add_argument("basis", type=label, help="what settled this goal and who or what checked it")
            command.add_argument("--source", required=True, type=label)
            command.add_argument("--via", help="accepted alternative used to meet the goal")
    commands.add_parser("next").add_argument("node", help="recommended next goal")
    commands.add_parser("context").add_argument("node", nargs="?", default="goal")
    show = commands.add_parser("show")
    show.add_argument("--html", action="store_true")
    show.add_argument("--inline", type=Path, help="write a Codex visualization fragment to a separate .html file")
    return parser.parse_args()


def new_node(title):
    return dict(label=title, state="open", rev=1, needs=[], routes=[], history=[])


def descendants(nodes, start):
    seen = set()
    stack = [start]
    while stack:
        key = stack.pop()
        if key not in seen:
            seen.add(key)
            stack.extend(nodes[key]["needs"] + nodes[key]["routes"])
    return seen


def parents(nodes, key):
    return [p for p, n in nodes.items() if key in n["needs"] or key in n["routes"]]


def reopen_consumers(nodes, key):
    """A changed required result invalidates acceptance up its dependency chain."""
    for p in parents(nodes, key):
        parent = nodes[p]
        if (key in parent["needs"] or key == parent.get("via")) and parent["state"] == "met":
            parent.update(state="open", note=f"Required goal {key} changed.", rev=parent["rev"] + 1)
            parent["history"].append(parent["note"])
            reopen_consumers(nodes, p)


def update(data, args):
    nodes = data["nodes"]
    key = args.node
    if args.command == "next":
        if nodes[key]["state"] in ("met", "set-aside", "blocked", "waiting"):
            raise ValueError("choose a live next step")
        data["next"] = key
        return
    if args.command in ("add", "link"):
        parent = nodes[args.parent]
        if args.command == "add":
            if key in nodes or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*", key):
                raise ValueError("choose a unique ID starting with a letter, using letters, digits, - or _")
            nodes[key] = new_node(args.title)
        if args.parent in descendants(nodes, key):
            raise ValueError(f"{args.parent} is already reachable from {key}; choose a different child")
        if key in parent["needs"] + parent["routes"]:
            if key in parent[args.relation]:
                return
            raise ValueError("this child already has a different relationship")
        parent[args.relation].append(key)
        parent["rev"] += 1
        if args.relation == "needs" and parent["state"] == "met" and nodes[key]["state"] != "met":
            parent.update(state="open", note=f"New requirement: {key}")
            parent["history"].append(parent["note"])
            reopen_consumers(nodes, args.parent)
        return
    node = nodes[key]
    if args.rev != node["rev"]:
        raise ValueError(f"{key} changed (revision {node['rev']}). Read context before updating.")
    if args.command in ("report", "accept") and not (args.map.resolve().parent / args.source).is_file():
        raise ValueError("the evidence path must identify an existing file")
    old = node["state"]
    if args.command == "work":
        if args.state in ("active", "waiting") and not args.owner:
            raise ValueError("name the agent working or the person/authority awaited with --owner")
        node.update(state=args.state, note=args.note, owner=args.owner)
        event = f"{args.state}: {args.note}"
        if args.owner:
            event += f" ({args.owner})"
    elif args.command == "report":
        node.update(state="reported", owner=None, note=args.finding,
                    outcome=dict(kind=args.outcome, finding=args.finding), source=args.source)
        event = f"{args.outcome}: {args.finding} [{args.source}]"
        data["last"] = key
    else:
        missing = [k for k in node["needs"] if nodes[k]["state"] != "met"]
        if missing:
            raise ValueError("unmet required goals: " + ", ".join(missing))
        if args.via and (args.via not in node["routes"] or nodes[args.via]["state"] != "met"):
            raise ValueError("--via must name a met alternative of this goal")
        node.update(state="met", owner=None, note=args.basis,
                    outcome=dict(kind="supports", finding=args.basis), source=args.source, via=args.via)
        event = f"Met: {args.basis} [{args.source}]"
        if args.via:
            event += f" via {args.via}"
        data["last"] = key
    node["rev"] += 1
    node["history"].append(event)
    if data.get("next") == key and node["state"] not in ("open", "active"):
        data.pop("next")
    if old == "met" and node["state"] != "met":
        reopen_consumers(nodes, key)


def context(nodes, key):
    node = nodes[key]
    # Show ancestors and their immediate children, including alternative routes.
    ancestors = {key}
    stack = [key]
    while stack:
        for p in parents(nodes, stack.pop()):
            if p not in ancestors:
                ancestors.add(p)
                stack.append(p)
    for k, n in nodes.items():
        if k in ancestors or ancestors.intersection(parents(nodes, k)):
            print(f"{k} [r{n['rev']}, {n['state']}] {n['label']}")
            for field in ("needs", "routes"):
                if n[field]:
                    print(f"  {field}: {', '.join(n[field])}")
            if n.get("owner"):
                print("  owner:", n["owner"])
            if n.get("note"):
                print(" ", n["note"])
    for event in node["history"]:
        print("  -", event)


TREE_STYLE = """
#goal-map { position:relative; overflow-wrap:anywhere }
#goal-map .tree { border-inline-start:2px solid var(--border); margin-inline-start:1em; padding-inline-start:.55em }
#goal-map > .tree { margin:0; padding-inline-start:1.7em }
#goal-map summary { display:list-item; padding:.18em 0 }
#goal-map .plain { padding:.18em 0 }
#goal-map .state { font-weight:500; margin-inline-end:.35em }
#goal-map .supports, #goal-map .met { color:var(--green) }
#goal-map .rules-out, #goal-map .obstruction { color:var(--red) }
#goal-map .mixed, #goal-map .next { color:var(--blue) }
#goal-map .last, #goal-map .inconclusive, #goal-map .set-aside { color:var(--muted-foreground) }
#goal-map .state svg { display:inline-block; width:1em; height:1em; vertical-align:-.12em }
#goal-map .pins { position:absolute; inset-inline-start:.35em; display:flex; flex-direction:column; margin-top:.48em }
#goal-map .pins span { display:flex; align-items:center; justify-content:center; height:1.3em; width:1em }
#goal-map .pins svg { width:1em; height:1em }
#goal-map .row:has(> .branch[open]) > .pins .inside { display:none }
#goal-map .pins:has(span + span) { margin-top:.16em }
#goal-map .pins:has(span + span) span { height:.86em }
#goal-map .row:has(> .branch[open]) > .pins:has(.inside) span:not(.inside) { height:1.8em }
#goal-map .split[open] > summary { float:inline-start; margin-inline-end:.25em }
#goal-map .split[open] > summary .fold { display:none }
#goal-map .tree, #goal-map .notes { clear:both }
#goal-map .notes { margin:0 0 .35em 1.3em }
#goal-map .notes ol { padding-inline-start:1.4em; margin:0 }
#goal-map .row:target > details > summary { text-decoration:underline }
@media (max-width:480px) {
  #goal-map .split[open] > summary { float:none }
  #goal-map .split[open] > details { margin-inline-start:1em }
  #goal-map .tree .tree { margin-inline-start:.45em }
}
@media (pointer:coarse) { #goal-map summary { min-height:44px } }
"""

INLINE_STATE = """<script>
(() => {
  const root = document.getElementById('goal-map');
  const rows = Array.from(root.querySelectorAll('details'));
  function restore(state) {
    const flags = state?.privateContent?.branches;
    if (Array.isArray(flags) && flags.length === rows.length)
      rows.forEach((row, i) => row.open = !!flags[i]);
  }
  restore(window.openai?.widgetState);
  window.addEventListener('openai:set_globals', e => restore(e.detail?.globals?.widgetState));
  root.addEventListener('click', e => {
    if (e.target.closest('summary') && rows.length < 2000)
      setTimeout(() => window.openai?.setWidgetState?.({
        privateContent: {branches: rows.map(row => row.open)}
      })?.catch(() => {}), 0);
  });
})();
</script>"""


def html_view(data, folder, inline=False):
    shown = set()
    icons = {"supports": ("thumbs-up", "✓"), "rules-out": ("thumbs-down", "✕"),
             "obstruction": ("triangle-alert", "!"), "mixed": ("scale", "±"),
             "inconclusive": ("circle-help", "?"), "last": ("history", "M2 3v6h6 M3 9a9 9 0 1 1 1 8 M12 6v6l4 2"),
             "next": ("arrow-right", "M3 12h17 M13 5l7 7-7 7")}

    def icon(kind, label, extra=""):
        name, symbol = icons[kind]
        if inline:
            symbol = f'<i data-lucide="{name}" aria-hidden="true"></i>'
        elif kind in ("last", "next"):
            symbol = ('<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
                      f'stroke-width="2" stroke-linecap="round"><path d="{symbol}"/></svg>')
        hint = "data-tooltip" if inline else "title"
        return f'<span class="{kind}{extra}" role="img" aria-label="{label}" {hint}="{label}">{symbol}</span>'

    def disclosure(heading, content, attributes=""):
        return (f'<details{attributes}><summary class="cursor-interaction">{heading}</summary>'
                f'{content}</details>')

    def branch(key, relation):
        node = data["nodes"][key]
        title = escape(node["label"])
        anchor = "node-" + escape(key)
        if key in shown:
            return f'<div class="plain">{relation} · <a href="#{anchor}">{title}</a> (shared)</div>', set()
        shown.add(key)
        # Bubble markers up the rendered tree, without duplicating shared branches.
        children = []
        nested = set()
        for field, label in (("needs", "Requires"), ("routes", "Route")):
            for child in node[field]:
                child_html, markers = branch(child, label)
                children.append(child_html)
                nested.update(markers)
        own = {field for field in ("last", "next") if data.get(field) == key}
        pins = ""
        for field, label in (("last", "Last completed step"), ("next", "Recommended next step")):
            if field in own:
                pins += icon(field, label)
            elif field in nested:
                pins += icon(field, label + " inside this branch", " inside")
        if pins:
            pins = f'<div class="pins text-small">{pins}</div>'

        state = node["state"]
        status = f'{relation} · {escape(state)}'
        history = "".join(f"<li>{escape(event)}</li>" for event in node["history"])
        notes = f"<ol>{history}</ol>" if history else ""
        if state in ("reported", "met"):
            kind = node["outcome"]["kind"]
            status += " " + icon(kind, kind.replace("-", " "))
            if not inline:
                uri = (folder / node["source"]).resolve().as_uri()
                notes += f'<a href="{escape(uri)}">Evidence</a>'
            if node.get("via"):
                via = escape(node["via"])
                notes += f' <a href="#node-{via}">Selected route</a>'
        status = f'<span class="state text-small {escape(state)}">{status}</span>'
        if node.get("owner"):
            title += f' · {escape(node["owner"])}'
        if notes:
            notes = f'<div class="notes text-small">{notes}</div>'
        if children:
            tree = '<div class="tree">' + "".join(children) + "</div>"
            if notes:
                heading = status + f'<span class="fold">{title}</span>'
                body = disclosure(heading, disclosure(title, notes) + tree, ' class="branch split" open')
            else:
                body = disclosure(status + title, tree, ' class="branch" open')
        elif notes:
            body = disclosure(status + title, notes)
        else:
            body = f'<div class="plain">{status}{title}</div>'
        return f'<div class="row" id="{anchor}">{pins}{body}</div>', own | nested

    tree, _ = branch("goal", "Goal")
    fragment = f'<div id="goal-map"><style>{TREE_STYLE}</style><div class="tree">{tree}</div></div>'
    if inline:
        return fragment + INLINE_STATE
    return """<!doctype html>
<html lang="en"><meta charset="utf-8"><title>Goal map</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
:root { color-scheme:light dark; --border:color-mix(in srgb, CanvasText 24%, Canvas);
  --green:light-dark(#087551,#41cf9c); --red:light-dark(#b42e38,#ff8787);
  --blue:light-dark(#1262c3,#62acff); --muted-foreground:light-dark(#646573,#aaa9b6) }
body { font:15px/1.45 system-ui; max-width:64rem; margin:1rem auto; padding:0 1rem }
.text-small { font-size:13px }
summary { cursor:pointer }
</style><main>""" + fragment + "</main></html>"


def show(data, path, html, inline):
    nodes = data["nodes"]
    for key, node in nodes.items():
        owner = f" ({node['owner']})" if node.get("owner") else ""
        print(f"{key} [r{node['rev']}, {node['state']}]{owner} {node['label']}")
        if node.get("note"):
            print("  ", node["note"])
    for field in ("last", "next"):
        if data.get(field):
            key = data[field]
            print(f"{field.capitalize()} · {key} · {nodes[key]['label']}")
    if inline and (inline.suffix != ".html" or inline.resolve() == path.with_suffix(".html")):
        raise ValueError("choose a separate .html file for the inline view")
    if html:
        output = path.with_suffix(".html")
        output.write_text(html_view(data, path.parent), encoding="utf-8")
        print(output)
    if inline:
        inline.write_text(html_view(data, path.parent, inline=True), encoding="utf-8")
        print(inline)


def main():
    args = arguments()
    path = args.map.resolve()
    if path.suffix != ".sqlite":
        raise ValueError("choose a .sqlite map file")
    if args.command == "init":
        path.parent.mkdir(parents=True, exist_ok=True)
    elif not path.is_file():
        raise ValueError("map does not exist")
    with sqlite3.connect(path, timeout=20) as db:
        db.execute("BEGIN IMMEDIATE")
        if args.command == "init":
            db.execute("CREATE TABLE goal_map (id INTEGER PRIMARY KEY CHECK(id=1), data TEXT NOT NULL)")
            data = {"nodes": {"goal": new_node(args.title)}}
            db.execute("INSERT INTO goal_map VALUES (1, ?)", (json.dumps(data),))
        else:
            data = json.loads(db.execute("SELECT data FROM goal_map WHERE id=1").fetchone()[0])
            if args.command == "show":
                return show(data, path, args.html, args.inline)
            if args.command == "context":
                return context(data["nodes"], args.node)
            update(data, args)
            db.execute("UPDATE goal_map SET data=? WHERE id=1", (json.dumps(data),))
        print(path)
        context(data["nodes"], getattr(args, "node", "goal"))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError, sqlite3.Error) as error:
        sys.exit(f"Goal map: {error}")
