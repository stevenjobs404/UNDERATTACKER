"""Generate a Markdown report from a project's findings and notes."""

KNOWN = ["critical", "high", "medium", "low", "info"]


def render(project, notes, findings):
    lines = [f"# {project['name']}", ""]

    meta = [
        f"**Type:** {project.get('type', '')}",
        f"**Status:** {project.get('status', '')}",
    ]
    if project.get("client"):
        meta.insert(0, f"**Client:** {project['client']}")
    if project.get("scope"):
        meta.append(f"**Scope:** {project['scope']}")
    if project.get("tags"):
        meta.append(f"**Tags:** {', '.join(project['tags'])}")
    lines.append(" | ".join(meta))
    lines.append("")
    lines.append(f"*Generated: {project.get('updated', '')}*")
    lines.append("")

    order = KNOWN + sorted(set(f.get("severity", "info") for f in findings) - set(KNOWN))
    by_sev = {s: [f for f in findings if f.get("severity", "info") == s] for s in order}

    lines.append("## Findings")
    lines.append("")
    if not findings:
        lines.append("*No findings recorded yet.*")
        lines.append("")
    for sev in order:
        items = by_sev[sev]
        if not items:
            continue
        lines.append(f"### {sev.title()}")
        lines.append("")
        for f in items:
            lines.append(f"- **[{f.get('severity', '').upper()}] {f.get('title', 'Untitled')}**")
            lines.append(f"  - Status: {f.get('status', 'open')}")
            if f.get("url"):
                lines.append(f"  - URL: {f['url']}")
            if f.get("description"):
                lines.append(f"  - {f['description']}")
            lines.append("")

    lines.append("## Notes")
    lines.append("")
    if not notes:
        lines.append("*No notes yet.*")
        lines.append("")
    else:
        for i, n in enumerate(notes, 1):
            lines.append(f"{i}. {n['text']}")
        lines.append("")

    return "\n".join(lines)
