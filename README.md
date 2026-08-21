# UNDERATTACKER

## lab — a CLI project manager for your cybersec projects

A zero-dependency (stdlib-only) command-line tool that keeps every security
project — pentests, CTFs, bug bounty, tooling, research — organized in one
searchable vault.

### Install

Run it right away without installing anything:

```bash
python3 -m lab --help
```

Or install it to get the `lab` command on your PATH:

```bash
pip install -e .
```

### Commands

| Command | What it does |
|---|---|
| `lab new <name>` | Create a project from a template |
| `lab ls` | List projects (filter with `-t`, `-s`, `-g`) |
| `lab show <slug>` | Show a project's details and counts |
| `lab note <slug> [text...]` | Add a note (or list notes) |
| `lab finding add <slug> --title ...` | Record a finding |
| `lab finding <slug>` | List findings (sorted by severity) |
| `lab status <slug> [new]` | Show or set project status |
| `lab search <query>` | Search projects, notes, and findings |
| `lab report <slug>` | Generate a Markdown report |
| `lab tag <slug> <tag> [-r]` | Add/remove a tag |
| `lab path <slug>` | Print the working directory (`cd $(lab path <slug>)`) |
| `lab types` | Show types, statuses, severities |
| `lab home` | Show the vault location |
| `lab rm <slug>` | Delete a project |

### Quick example

```bash
lab new "Acme Corp pentest" --type engagement --client Acme --scope "*.acme.com" --tag web
lab note acme-corp-pentest "Found exposed .git on the dev server"
lab finding add acme-corp-pentest --sev high --title "SQLi in login" --url https://acme.com/login --desc "login parameter is injectable"
lab report acme-corp-pentest -o report.md
```

### Interactive mode

Run `lab new` (or `lab new -i`) with no name and it walks you through every
field, showing where the vault lives. Same for `lab finding add` with no slug
or title — it prompts for severity, URL, and description.

```bash
lab new
# Project name: My CTF
# Type (engagement/ctf/bugbounty/tooling/research) [engagement]: ctf
# Client (optional):
# Tags, comma-separated (optional): web, osint
# ...
```

### Where things live

Everything is stored under `~/.lab` (the default; override with the `LAB_HOME`
env var or the `--home` flag):

```
~/.lab/
  config.json
  projects/
    <slug>/
      project.json     # metadata (name, type, client, scope, status, tags)
      notes.json       # your notes
      findings.json    # structured findings
      files/           # default working directory
```

Project types: `engagement`, `ctf`, `bugbounty`, `tooling`, `research`.
