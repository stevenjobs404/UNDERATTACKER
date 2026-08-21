"""lab — a CLI project manager for cybersecurity projects."""

import argparse
import subprocess
import sys
from collections import Counter
from pathlib import Path

from lab import colors as C
from lab import models as M
from lab.report import render as render_report
from lab.store import Store
from lab.templates import TEMPLATES

SEV_COLOR = {
    "critical": C.magenta,
    "high": C.red,
    "medium": C.yellow,
    "low": C.blue,
    "info": C.dim,
}

STATUS_COLOR = {
    "planning": C.yellow,
    "active": C.green,
    "reporting": C.cyan,
    "done": C.dim,
}


def fail(msg):
    print(C.red("error: ") + msg, file=sys.stderr)
    sys.exit(1)


def load_or_fail(store, slug):
    try:
        return store.load_project(slug)
    except KeyError:
        fail(f"project '{slug}' not found (see 'lab ls')")


def next_id(findings):
    if not findings:
        return 1
    return max(int(f.get("id", 0)) for f in findings) + 1


# -- interactive prompts ---------------------------------------------------

def prompt(text, default=None):
    suffix = f" [{default}]" if default else ""
    try:
        raw = input(f"{C.cyan(text)}{C.dim(suffix)}: ").strip()
    except (EOFError, KeyboardInterrupt):
        print()
        sys.exit(130)
    return raw if raw else default


def prompt_choice(text, options, default):
    while True:
        val = prompt(f"{text} ({'/'.join(options)})", default)
        if val in options:
            return val
        print(C.yellow("  choose one of: ") + ", ".join(options))


def prompt_new_project(args):
    args.name = prompt("Project name")
    if not args.name:
        fail("a project name is required")
    args.type = prompt_choice("Type", M.TYPES, args.type or "engagement")
    args.client = prompt("Client (optional)", args.client) or ""
    args.scope = prompt("Scope (optional)", args.scope) or ""
    default_tags = ",".join(args.tag) or None
    tags_raw = prompt("Tags, comma-separated (optional)", default_tags) or ""
    args.tag = [t.strip().lower() for t in tags_raw.split(",") if t.strip()]
    args.status = prompt("Status", args.status or "planning")
    path_raw = prompt("Working directory (optional, git-init)", args.path)
    args.path = path_raw or None
    return args


# -- commands -------------------------------------------------------------

def cmd_new(store, args):
    store.ensure()
    if args.interactive or not args.name:
        print(C.dim(f"vault: {store.home}"))
        args = prompt_new_project(args)
    if not args.name:
        fail("a project name is required")
    slug = M.slugify(args.name)
    if store.project_exists(slug):
        fail(f"project '{slug}' already exists")

    ts = M.now()
    project = {
        "name": args.name.strip(),
        "slug": slug,
        "type": args.type,
        "client": args.client or "",
        "scope": args.scope or "",
        "status": args.status or "planning",
        "tags": sorted(set(args.tag)),
        "created": ts,
        "updated": ts,
    }

    store.files_dir(slug).mkdir(parents=True, exist_ok=True)

    workdir = None
    if args.path:
        workdir = Path(args.path).expanduser().resolve()
        workdir.mkdir(parents=True, exist_ok=True)
        project["path"] = str(workdir)
        if not args.no_git:
            subprocess.run(["git", "-C", str(workdir), "init", "-q"], check=False)

    store.save_project(project)

    notes = [{"text": t, "created": ts} for t in TEMPLATES[args.type]]
    if args.scope:
        notes.insert(0, {"text": f"Scope: {args.scope}", "created": ts})
    store.save_notes(slug, notes)
    store.save_findings(slug, [])

    print(C.green("created ") + C.bold(project["name"]) + C.dim(f"  [{slug}]"))
    print(C.dim(f"  type:    {project['type']}"))
    print(C.dim(f"  status:  {project['status']}"))
    print(C.dim(f"  home:    {store.project_dir(slug)}"))
    if workdir:
        print(C.dim(f"  workdir: {workdir}"))
    print(C.dim(f"  seeded {len(notes)} checklist notes"))
    print()
    print(C.dim(f"  next:  lab show {slug}   (details)"))
    print(C.dim(f"         lab cd {slug}     (print path, for: cd $(lab cd {slug}))"))


def cmd_ls(store, args):
    store.ensure()
    projects = store.list_projects()
    if args.type:
        projects = [p for p in projects if p.get("type") == args.type]
    if args.status:
        projects = [p for p in projects if p.get("status") == args.status]
    if args.tag:
        projects = [p for p in projects if args.tag in p.get("tags", [])]
    projects.sort(key=lambda p: p.get("updated", ""), reverse=True)

    if not projects:
        print(C.dim("no projects match"))
        return

    for p in projects:
        status = p.get("status", "?")
        st = STATUS_COLOR.get(status, C.bold)(status.ljust(9))
        ty = p.get("type", "?").ljust(10)
        name = C.bold(p.get("slug", "?"))
        tags = ",".join(p.get("tags", []))
        line = f"{st}  {ty}  {name}"
        if tags:
            line += C.dim(f"  [{tags}]")
        line += C.dim(f"  {p.get('updated', '')[:10]}")
        print(line)


def cmd_show(store, args):
    store.ensure()
    p = load_or_fail(store, args.slug)
    notes = store.load_notes(p["slug"])
    findings = store.load_findings(p["slug"])

    print(C.bold(p["name"]) + C.dim(f"  [{p['slug']}]"))
    print()
    rows = [
        ("type", p.get("type", "-")),
        ("status", p.get("status", "-")),
        ("client", p.get("client") or "-"),
        ("scope", p.get("scope") or "-"),
        ("tags", ", ".join(p.get("tags", [])) or "-"),
        ("created", p.get("created", "-")),
        ("updated", p.get("updated", "-")),
        ("home", str(store.project_dir(p["slug"]))),
        ("workdir", p.get("path") or str(store.files_dir(p["slug"]))),
    ]
    for k, v in rows:
        print(C.dim(f"{k:>9}: ") + str(v))
    print()
    print(C.bold(f"{len(notes)} notes") + C.dim(", ") + C.bold(f"{len(findings)} findings"))
    if findings:
        c = Counter(f.get("severity", "info") for f in findings)
        parts = ", ".join(f"{SEV_COLOR.get(s, str)(s)}:{n}" for s, n in sorted(c.items()))
        print(C.dim("findings: ") + parts)


def cmd_note(store, args):
    store.ensure()
    p = load_or_fail(store, args.slug)
    notes = store.load_notes(p["slug"])
    if args.text:
        notes.append({"text": " ".join(args.text), "created": M.now()})
        store.save_notes(p["slug"], notes)
        p["updated"] = M.now()
        store.save_project(p)
        print(C.green("added note") + C.dim(f" #{len(notes)} to {p['slug']}"))
        return
    if not notes:
        print(C.dim(f"no notes yet — add one: lab note {p['slug']} \"...\""))
        return
    for i, n in enumerate(notes, 1):
        print(C.dim(f"{i:>3}. ") + n["text"] + C.dim(f"  ({n.get('created', '')[:10]})"))


def cmd_finding(store, args):
    store.ensure()
    sub = args.finding_cmd or "list"

    if sub == "add":
        slug = getattr(args, "slug", None)
        title = args.title
        if not slug or not title:
            slug = slug or prompt("Project slug")
            if not slug:
                fail("a project slug is required")
            title = title or prompt("Title")
            if not title:
                fail("a title is required")
            sev = (args.sev or prompt_choice("Severity", M.SEVERITIES, "medium")).lower()
            url = args.url or prompt("URL (optional)") or ""
            desc = args.desc or prompt("Description (optional)") or ""
            status = args.status or prompt("Status", "open") or "open"
        else:
            sev = (args.sev or "medium").lower()
            url = args.url or ""
            desc = args.desc or ""
            status = args.status or "open"
        if sev not in M.SEVERITIES:
            fail(f"unknown severity '{sev}' (choose from {', '.join(M.SEVERITIES)})")
        p = load_or_fail(store, slug)
        findings = store.load_findings(p["slug"])
        f = {
            "id": next_id(findings),
            "severity": sev,
            "title": title,
            "description": desc,
            "url": url,
            "status": status,
            "created": M.now(),
        }
        findings.append(f)
        store.save_findings(p["slug"], findings)
        p["updated"] = M.now()
        store.save_project(p)
        print(C.green("added finding") + C.dim(f" #{f['id']} [{sev.upper()}] {f['title']}"))
        return

    slug = getattr(args, "slug", None)
    if not slug:
        fail("usage: lab finding <slug>  |  lab finding {add,list,rm} ...")
    p = load_or_fail(store, slug)
    findings = store.load_findings(p["slug"])

    if sub == "rm":
        remaining = [f for f in findings if str(f.get("id")) != args.id]
        if len(remaining) == len(findings):
            fail(f"finding #{args.id} not found")
        store.save_findings(p["slug"], remaining)
        print(C.green("removed finding") + C.dim(f" #{args.id}"))
    else:  # list
        if not findings:
            print(C.dim(f"no findings yet — add one: lab finding add {p['slug']} --title \"...\""))
            return
        for f in sorted(findings, key=lambda x: M.sev_rank(x.get("severity", "info"))):
            sev = f.get("severity", "info")
            line = C.dim(f"#{f.get('id')} ") + SEV_COLOR.get(sev, str)(f"[{sev.upper():<8}]") + " " + C.bold(f.get("title", ""))
            if f.get("url"):
                line += C.dim("  " + f["url"])
            line += C.dim(f"  ({f.get('status', 'open')})")
            print(line)


def cmd_status(store, args):
    store.ensure()
    p = load_or_fail(store, args.slug)
    if args.new:
        new = args.new.lower()
        if new not in M.STATUSES:
            print(C.yellow("note: ") + f"'{new}' is not standard ({', '.join(M.STATUSES)}); using it anyway")
        p["status"] = new
        p["updated"] = M.now()
        store.save_project(p)
        print(C.green("status") + C.dim(f" → {new}"))
    else:
        st = p.get("status", "?")
        print(C.bold(p["name"]) + C.dim("  status: ") + STATUS_COLOR.get(st, C.bold)(st))


def cmd_search(store, args):
    store.ensure()
    q = args.query.lower()
    results = []
    for p in store.list_projects():
        hay = " ".join([
            p.get("name", ""), p.get("slug", ""), p.get("client", ""),
            p.get("type", ""), p.get("scope", ""), " ".join(p.get("tags", [])),
        ]).lower()
        notes = store.load_notes(p["slug"])
        findings = store.load_findings(p["slug"])
        nhits = [n for n in notes if q in n.get("text", "").lower()]
        fhits = [f for f in findings if q in (f.get("title", "") + " " + f.get("description", "") + " " + f.get("url", "")).lower()]
        if q in hay or nhits or fhits:
            results.append((p, nhits, fhits))
    if not results:
        print(C.dim("no matches"))
        return
    for p, nhits, fhits in results:
        print(C.bold(p["slug"]) + C.dim(f"  {p.get('type', '')}  {p.get('client', '')}"))
        for n in nhits[:3]:
            print(C.dim("  note:    ") + n["text"])
        for f in fhits[:3]:
            print(C.dim("  finding: ") + f.get("title", ""))
        print()


def cmd_report(store, args):
    store.ensure()
    p = load_or_fail(store, args.slug)
    notes = store.load_notes(p["slug"])
    findings = store.load_findings(p["slug"])
    md = render_report(p, notes, findings)
    if args.out:
        out = Path(args.out).expanduser()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(md)
        print(C.green("wrote report") + C.dim(f" → {out}"))
    else:
        print(md)


def cmd_path(store, args):
    store.ensure()
    p = load_or_fail(store, args.slug)
    print(p.get("path") or str(store.files_dir(p["slug"])))


def cmd_tag(store, args):
    store.ensure()
    p = load_or_fail(store, args.slug)
    tags = set(p.get("tags", []))
    t = args.tag.lower()
    if args.remove:
        tags.discard(t)
        print(C.green("removed tag") + C.dim(f" {t}"))
    else:
        tags.add(t)
        print(C.green("added tag") + C.dim(f" {t}"))
    p["tags"] = sorted(tags)
    p["updated"] = M.now()
    store.save_project(p)


def cmd_types(store, args):
    print(C.bold("types:       ") + ", ".join(M.TYPES))
    print(C.bold("statuses:    ") + ", ".join(M.STATUSES))
    print(C.bold("severities:  ") + ", ".join(M.SEVERITIES))
    print(C.bold("finding sts: ") + ", ".join(M.FINDING_STATUSES))


def cmd_home(store, args):
    store.ensure()
    print(store.home)


def cmd_rm(store, args):
    store.ensure()
    p = load_or_fail(store, args.slug)
    store.delete_project(p["slug"])
    print(C.yellow("removed project") + C.dim(f" {p['slug']}"))


# -- parser ---------------------------------------------------------------

def build_parser():
    parser = argparse.ArgumentParser(
        prog="lab",
        description="A CLI project manager for cybersecurity projects.",
        epilog="Set LAB_HOME to override the vault location (default ~/.lab).",
    )
    parser.add_argument("--home", help="override vault location (or set LAB_HOME)")
    sub = parser.add_subparsers(dest="command", required=True)

    n = sub.add_parser("new", help="create a new project")
    n.add_argument("name", nargs="?")
    n.add_argument("-t", "--type", default="engagement", choices=M.TYPES)
    n.add_argument("-i", "--interactive", action="store_true", help="prompt for all fields")
    n.add_argument("-c", "--client")
    n.add_argument("-s", "--scope")
    n.add_argument("-g", "--tag", action="append", default=[])
    n.add_argument("-p", "--path", help="external working dir to create (git init unless --no-git)")
    n.add_argument("--status", default="planning")
    n.add_argument("--no-git", action="store_true")

    l = sub.add_parser("ls", aliases=["list"], help="list projects")
    l.add_argument("-t", "--type", choices=M.TYPES)
    l.add_argument("-s", "--status")
    l.add_argument("-g", "--tag")

    sh = sub.add_parser("show", help="show project details")
    sh.add_argument("slug")

    nt = sub.add_parser("note", help="add a note (or list when no text is given)")
    nt.add_argument("slug")
    nt.add_argument("text", nargs="*")

    f = sub.add_parser("finding", help="manage findings")
    fs = f.add_subparsers(dest="finding_cmd")
    fa = fs.add_parser("add", help="add a finding (interactive if slug/title omitted)")
    fa.add_argument("slug", nargs="?")
    fa.add_argument("--sev", "--severity", dest="sev")
    fa.add_argument("-t", "--title")
    fa.add_argument("-u", "--url")
    fa.add_argument("-d", "--desc")
    fa.add_argument("--status")
    fl = fs.add_parser("list", help="list findings")
    fl.add_argument("slug")
    fr = fs.add_parser("rm", help="remove a finding by id")
    fr.add_argument("slug")
    fr.add_argument("id")

    st = sub.add_parser("status", help="show or set project status")
    st.add_argument("slug")
    st.add_argument("new", nargs="?")

    se = sub.add_parser("search", help="search projects, notes, and findings")
    se.add_argument("query")

    r = sub.add_parser("report", help="generate a markdown report")
    r.add_argument("slug")
    r.add_argument("-o", "--out")

    pa = sub.add_parser("path", aliases=["cd"], help="print the project's working directory")
    pa.add_argument("slug")

    tg = sub.add_parser("tag", help="add or remove a tag")
    tg.add_argument("slug")
    tg.add_argument("tag")
    tg.add_argument("-r", "--remove", action="store_true")

    sub.add_parser("types", help="show available types, statuses, severities")
    sub.add_parser("home", help="print the vault location")

    rm = sub.add_parser("rm", help="delete a project (removes its vault folder)")
    rm.add_argument("slug")

    return parser


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    # Let `lab finding <slug>` behave like `lab finding list <slug>`.
    if len(argv) >= 2 and argv[0] == "finding" and not argv[1].startswith("-") and argv[1] not in ("add", "list", "rm"):
        argv = ["finding", "list", argv[1]] + argv[2:]

    args = build_parser().parse_args(argv)
    store = Store(getattr(args, "home", None))
    cmd = args.command

    if cmd == "new":
        cmd_new(store, args)
    elif cmd in ("ls", "list"):
        cmd_ls(store, args)
    elif cmd == "show":
        cmd_show(store, args)
    elif cmd == "note":
        cmd_note(store, args)
    elif cmd == "finding":
        cmd_finding(store, args)
    elif cmd == "status":
        cmd_status(store, args)
    elif cmd == "search":
        cmd_search(store, args)
    elif cmd == "report":
        cmd_report(store, args)
    elif cmd in ("path", "cd"):
        cmd_path(store, args)
    elif cmd == "tag":
        cmd_tag(store, args)
    elif cmd == "types":
        cmd_types(store, args)
    elif cmd == "home":
        cmd_home(store, args)
    elif cmd == "rm":
        cmd_rm(store, args)
    else:
        build_parser().print_help()
        return 2
    return 0
