"""Filesystem-backed storage for lab's project vault.

Everything lives under one directory (default ``~/.lab``, overridable with
``LAB_HOME``)::

    <home>/
      config.json
      projects/
        <slug>/
          project.json     # metadata
          notes.json       # list of notes
          findings.json    # list of findings
          files/           # default working directory for the project
"""

import json
import os
import shutil
from pathlib import Path


class Store:
    def __init__(self, home=None):
        raw = home or os.environ.get("LAB_HOME") or "~/.lab"
        self.home = Path(raw).expanduser().resolve()
        self.projects_dir = self.home / "projects"
        self.config_path = self.home / "config.json"

    def ensure(self):
        self.projects_dir.mkdir(parents=True, exist_ok=True)
        if not self.config_path.exists():
            self.config_path.write_text(json.dumps({"version": 1}, indent=2) + "\n")

    # -- project metadata -------------------------------------------------
    def project_dir(self, slug):
        return self.projects_dir / slug

    def files_dir(self, slug):
        return self.project_dir(slug) / "files"

    def _meta_path(self, slug):
        return self.project_dir(slug) / "project.json"

    def project_exists(self, slug):
        return self._meta_path(slug).exists()

    def load_project(self, slug):
        if not self.project_exists(slug):
            raise KeyError(slug)
        return json.loads(self._meta_path(slug).read_text())

    def save_project(self, project):
        path = self._meta_path(project["slug"])
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(project, indent=2) + "\n")

    def list_projects(self):
        out = []
        if not self.projects_dir.exists():
            return out
        for d in sorted(self.projects_dir.iterdir()):
            meta = d / "project.json"
            if meta.exists():
                try:
                    out.append(json.loads(meta.read_text()))
                except json.JSONDecodeError:
                    continue
        return out

    def delete_project(self, slug):
        shutil.rmtree(self.project_dir(slug))

    # -- notes ------------------------------------------------------------
    def _notes_path(self, slug):
        return self.project_dir(slug) / "notes.json"

    def load_notes(self, slug):
        p = self._notes_path(slug)
        return json.loads(p.read_text()) if p.exists() else []

    def save_notes(self, slug, notes):
        p = self._notes_path(slug)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(notes, indent=2) + "\n")

    # -- findings ---------------------------------------------------------
    def _findings_path(self, slug):
        return self.project_dir(slug) / "findings.json"

    def load_findings(self, slug):
        p = self._findings_path(slug)
        return json.loads(p.read_text()) if p.exists() else []

    def save_findings(self, slug, findings):
        p = self._findings_path(slug)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(findings, indent=2) + "\n")
