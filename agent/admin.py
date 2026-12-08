"""
Local admin panel for the portfolio.

    python agent/admin.py

Opens http://127.0.0.1:8787 — edit every section of profile.json in a form,
rebuild the site, preview it, and publish to GitHub, all from the browser.

Why local: publishing needs a file tree and your git credentials. A hosted page
would have to hold a GitHub token in the browser, which is not worth the risk.

No dependencies beyond the standard library.
"""

from __future__ import annotations

import base64
import json
import secrets
import subprocess
import sys
import tempfile
import threading
import webbrowser
from datetime import datetime
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
AGENT = ROOT / "agent"
PROFILE_PATH = AGENT / "profile.json"
CONFIG = json.loads((AGENT / "config.json").read_text(encoding="utf-8"))

HOST, PORT = "127.0.0.1", 8787
STARTED = datetime.now().strftime("%d/%m/%Y %H:%M")
PENDING: dict = {}


def load_token() -> str:
    """Reuse the token across restarts so an open tab keeps working."""
    token_file = AGENT / ".admin-token"
    try:
        existing = token_file.read_text(encoding="utf-8").strip()
        if len(existing) >= 20:
            return existing
    except OSError:
        pass
    token = secrets.token_urlsafe(18)
    try:
        token_file.write_text(token, encoding="utf-8")
    except OSError:
        pass
    return token


TOKEN = load_token()


# ------------------------------------------------------------------ helpers --

def run(cmd: list[str], timeout: int = 180) -> tuple[bool, str]:
    try:
        done = subprocess.run(
            cmd, cwd=str(ROOT), capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=timeout,
        )
        output = (done.stdout or "") + (done.stderr or "")
        return done.returncode == 0, output.strip()
    except subprocess.TimeoutExpired:
        return False, "timed out"


def build() -> tuple[bool, str]:
    ok_site, out_site = run([sys.executable, str(AGENT / "build.py"), "--strict"])
    return ok_site, out_site


def publish(message: str) -> tuple[bool, str]:
    ok, out = run([sys.executable, str(AGENT / "sync.py"), "--push", "--message", message], timeout=300)
    return ok, out


def parse_resume(path: Path) -> tuple[bool, str, dict | None]:
    sys.path.insert(0, str(AGENT))
    import parse_resume as pr  # noqa: WPS433  (local import, same folder)

    try:
        text = pr.read_resume(path)
    except SystemExit as err:
        return False, str(err), None
    proposal = pr.parse(text)
    missing = [k for k in ("summary", "experience", "education", "certifications") if not proposal.get(k)]
    if missing:
        return False, f"could not parse: {', '.join(missing)}", None
    current = json.loads(PROFILE_PATH.read_text(encoding="utf-8"))
    updated = pr.merge(current, proposal)
    return True, "", {"proposal": proposal, "updated": updated, "current": current}


# --------------------------------------------------------------------- page --

PAGE = r"""<!doctype html>
<html lang="en" data-theme="dark">
<head>
<meta charset="utf-8">
<title>Portfolio admin</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
  :root{
    --bg:#0a1412; --panel:#0f1d19; --panel2:#13241f; --line:#1d302a; --line2:#2b453c;
    --ink:#eef6f2; --ink2:#a9bcb5; --muted:#7f948d; --accent:#34d399; --accent2:#059669;
    --danger:#f87171; --radius:12px;
  }
  *{box-sizing:border-box}
  body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.55 "Segoe UI",system-ui,sans-serif}
  button,input,textarea,select{font:inherit;color:inherit}
  a{color:var(--accent)}
  header{position:sticky;top:0;z-index:5;display:flex;align-items:center;gap:12px;
    padding:12px 20px;background:rgba(10,20,18,.92);border-bottom:1px solid var(--line);backdrop-filter:blur(10px)}
  .brand{display:flex;align-items:center;gap:10px;font-weight:600}
  .mark{display:grid;place-items:center;width:30px;height:30px;border-radius:8px;background:var(--ink);color:var(--bg);
    font:600 12px ui-monospace,monospace}
  .brand small{display:block;font:500 10px ui-monospace,monospace;letter-spacing:.12em;color:var(--muted);text-transform:uppercase}
  .spacer{flex:1}
  .btn{display:inline-flex;align-items:center;gap:7px;padding:8px 13px;border-radius:9px;border:1px solid var(--line2);
    background:var(--panel);cursor:pointer;font-size:13px;text-decoration:none;white-space:nowrap}
  .btn:hover{border-color:var(--accent);color:var(--accent)}
  .btn.primary{background:var(--accent2);border-color:var(--accent2);color:#03130e;font-weight:600}
  .btn.primary:hover{background:var(--accent);border-color:var(--accent);color:#03130e}
  .btn.ghost{background:transparent}
  .btn:disabled{opacity:.5;cursor:not-allowed}
  .pill{font:500 11px ui-monospace,monospace;padding:3px 9px;border-radius:99px;border:1px solid var(--line2);color:var(--muted)}
  .pill.ok{color:var(--accent);border-color:rgba(52,211,153,.4)}
  .pill.err{color:var(--danger);border-color:rgba(248,113,113,.4)}
  main{display:grid;grid-template-columns:220px minmax(0,1fr);min-height:calc(100vh - 56px)}
  nav{border-right:1px solid var(--line);padding:14px 10px;background:var(--panel)}
  nav button{display:block;width:100%;text-align:left;padding:9px 12px;margin-bottom:2px;border:0;border-radius:8px;
    background:transparent;color:var(--ink2);cursor:pointer;font-size:13px}
  nav button:hover{background:var(--panel2);color:var(--ink)}
  nav button.active{background:var(--panel2);color:var(--accent);font-weight:600}
  section{padding:22px 26px 90px;max-width:900px}
  h2{margin:0 0 4px;font-size:19px;letter-spacing:-.01em}
  .hint{margin:0 0 18px;color:var(--muted);font-size:12.5px}
  label{display:block;margin:14px 0 5px;font:500 11px ui-monospace,monospace;letter-spacing:.08em;
    text-transform:uppercase;color:var(--muted)}
  input[type=text],input[type=email],input[type=url],textarea,select{width:100%;padding:9px 11px;border-radius:9px;
    border:1px solid var(--line2);background:var(--panel);outline:none}
  input:focus,textarea:focus,select:focus{border-color:var(--accent);box-shadow:0 0 0 3px rgba(52,211,153,.12)}
  textarea{min-height:90px;resize:vertical;line-height:1.6}
  input:disabled{opacity:.55;cursor:not-allowed}
  .check{display:flex;align-items:center;gap:8px;margin:9px 0 0;font:500 12.5px "Segoe UI",system-ui,sans-serif;
    letter-spacing:0;text-transform:none;color:var(--ink2);cursor:pointer}
  .check input{width:auto;accent-color:var(--accent);cursor:pointer}
  .date3{display:flex;gap:6px}
  .date3 input{width:58px;text-align:center;padding:8px 4px}
  .date3 input.y{width:78px}
  .grid2{display:grid;grid-template-columns:1fr 1fr;gap:0 16px}
  .card{border:1px solid var(--line);border-radius:var(--radius);padding:14px 16px;margin:14px 0;background:var(--panel)}
  .card-head{display:flex;align-items:center;gap:8px;margin-bottom:6px}
  .card-head b{font-size:13px;font-weight:600;color:var(--ink2)}
  .card-head .btn{padding:4px 9px;font-size:11px}
  .row{display:flex;gap:8px;align-items:center}
  .muted{color:var(--muted);font-size:12px}
  .bar{position:fixed;left:220px;right:0;bottom:0;display:flex;gap:10px;align-items:center;padding:12px 26px;
    border-top:1px solid var(--line);background:rgba(10,20,18,.96);backdrop-filter:blur(8px)}
  .bar .status{font:500 11px ui-monospace,monospace;color:var(--muted)}
  pre{white-space:pre-wrap;background:#07110e;border:1px solid var(--line);border-radius:10px;padding:12px;
    max-height:240px;overflow:auto;font:12px/1.5 ui-monospace,Consolas,monospace;color:var(--ink2)}
  pre.err{color:#fca5a5;border-color:rgba(248,113,113,.35)}
  .drop{border:1px dashed var(--line2);border-radius:12px;padding:22px;text-align:center;color:var(--muted)}
  .drop.drag{border-color:var(--accent);color:var(--accent)}
  .sub{margin:26px 0 6px;font-size:14px;font-weight:600;color:var(--ink)}
  .toast{position:fixed;right:20px;bottom:70px;padding:10px 14px;border-radius:9px;background:var(--panel2);
    border:1px solid var(--line2);font-size:13px;display:none;max-width:420px}
  .toast.show{display:block}
  .toast.err{border-color:rgba(248,113,113,.5);color:#fecaca}
  .toast.ok{border-color:rgba(52,211,153,.5);color:#bbf7d0}
</style>
</head>
<body>
<header>
  <div class="brand"><span class="mark">KI</span><span>Portfolio admin<small>profile.json → site + README</small></span></div>
  <span class="spacer"></span>
  <span class="pill" title="when this panel was started">started __STARTED__</span>
  <span class="pill" id="status">ready</span>
  <a class="btn ghost" href="/site/" target="_blank" title="Open the built page">Preview site</a>
  <button class="btn" id="rebuild" title="Regenerate index.html + README from the files on disk (no save)">Rebuild</button>
  <button class="btn primary" id="publish" title="Save, rebuild, commit and push to both repos">Publish to GitHub</button>
</header>

<main>
  <nav id="nav"></nav>
  <section id="panel"></section>
</main>

<div class="bar">
  <button class="btn primary" id="save" title="Write profile.json and rebuild the site + README">Save changes</button>
  <span class="status" id="dirty">no unsaved changes</span>
  <span class="spacer"></span>
  <span class="status" id="where"></span>
</div>

<div class="toast" id="toast"></div>

<script>
const TOKEN = "__TOKEN__";
let state = null;
let active = "identity";
let dirty = false;

const SECTIONS = [
  ["identity", "Identity", "Name, role, availability, contact links."],
  ["summary", "Summary", "The hero paragraph. Also used as the README summary."],
  ["about", "About", "One paragraph per blank line."],
  ["experience", "Experience", "Roles and bullets."],
  ["education", "Education", "Degrees."],
  ["certifications", "Certifications", "Name, issuer, year."],
  ["skills", "Skills", "Groups shown on the site."],
  ["focus", "Focus (README)", "Four bullets on the GitHub profile."],
  ["projects", "Projects (README)", "Project list on the GitHub profile."],
  ["resume", "Resume upload", "Parse a new CV and preview the change."]
];

const ICONS = ["code", "chart", "layers", "database", "pie", "sigma"];

function el(tag, attrs = {}, ...kids) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === "class") node.className = v;
    else if (k.startsWith("on")) node.addEventListener(k.slice(2), v);
    else node.setAttribute(k, v);
  }
  for (const kid of kids.flat()) {
    if (kid == null) continue;
    node.append(kid.nodeType ? kid : document.createTextNode(kid));
  }
  return node;
}

function field(labelText, value, onChange, type = "text") {
  const input = type === "textarea"
    ? el("textarea", {})
    : el("input", { type });
  input.value = value ?? "";
  input.addEventListener("input", () => { onChange(input.value); markDirty(); });
  return el("div", {}, el("label", {}, labelText), input);
}

function listField(labelText, values, onChange) {
  return field(labelText + "  (one per line)", (values || []).join("\n"),
    v => onChange(v.split("\n").map(s => s.trim()).filter(Boolean)), "textarea");
}

function card(title, children, onRemove) {
  const head = el("div", { class: "card-head" }, el("b", {}, title));
  if (onRemove) head.append(el("span", { class: "spacer" }), el("button", { class: "btn", onclick: onRemove }, "Remove"));
  return el("div", { class: "card" }, head, children);
}

function render() {
  const nav = document.getElementById("nav");
  nav.replaceChildren(...SECTIONS.map(([key, label]) =>
    el("button", { class: key === active ? "active" : "", onclick: () => { active = key; render(); } }, label)));
  const panel = document.getElementById("panel");
  panel.replaceChildren();
  const meta = SECTIONS.find(s => s[0] === active);
  panel.append(el("h2", {}, meta[1]), el("p", { class: "hint" }, meta[2]));
  ({ identity: viewIdentity, summary: viewSummary, about: viewAbout, experience: viewExperience,
     education: viewEducation, certifications: viewCertifications, skills: viewSkills,
     focus: viewFocus, projects: viewProjects, resume: viewResume })[active](panel);
}

function numbered(list, onChange, factory, label) {
  const wrap = el("div", {});
  list.forEach((item, index) => {
    wrap.append(card(label + " " + (index + 1), factory(item, index),
      () => { list.splice(index, 1); onChange(list); render(); }));
  });
  const add = el("button", { class: "btn", onclick: () => {
    list.push({}); onChange(list); render();
  } }, "+ Add " + label.toLowerCase());
  wrap.append(add);
  return wrap;
}

function viewIdentity(panel) {
  const id = state.identity;
  const set = (key) => (v) => { id[key] = v; };
  const pairs = [
    ["Name", "name"], ["Title", "title"], ["Subtitle", "subtitle"], ["Availability", "availability"],
    ["Location", "location"], ["Email", "email"], ["Phone", "phone"], ["Phone link", "phone_href"],
    ["GitHub URL", "github"], ["LinkedIn URL", "linkedin"], ["Portfolio URL", "portfolio"]
  ];
  const grid = el("div", { class: "grid2" });
  pairs.forEach(([label, key]) => grid.append(field(label, id[key], set(key))));
  panel.append(grid);
}

function viewSummary(panel) {
  panel.append(field("Hero summary", state.summary, v => state.summary = v, "textarea"));
}

function viewAbout(panel) {
  const ta = field("About paragraphs", (state.about || []).join("\n\n"),
    v => state.about = v.split(/\n\s*\n/).map(s => s.trim()).filter(Boolean), "textarea");
  ta.querySelector("textarea").style.minHeight = "190px";
  panel.append(ta, el("p", { class: "muted" }, "Separate paragraphs with a blank line."));
}

function dateField(labelText, value, onChange, disabled = false) {
  const [year, month, day] = (value || "").split("-");
  const dd = el("input", { type: "text", inputmode: "numeric", maxlength: "2", placeholder: "dd" });
  const mm = el("input", { type: "text", inputmode: "numeric", maxlength: "2", placeholder: "mm" });
  const yyyy = el("input", { type: "text", inputmode: "numeric", maxlength: "4", placeholder: "yyyy", class: "y" });
  dd.value = day || ""; mm.value = month || ""; yyyy.value = year || "";

  const controls = [dd, mm, yyyy];
  controls.forEach(input => { input.disabled = disabled; });

  const hint = el("span", { class: "muted", style: "margin-left:8px" }, "");
  const pad = v => String(v || "").padStart(2, "0");
  const paint = () => {
    const full = dd.value && mm.value && yyyy.value.length === 4;
    hint.textContent = full ? `${pad(dd.value)}/${pad(mm.value)}/${yyyy.value}` : "dd/mm/yyyy";
    if (full) onChange(`${yyyy.value}-${pad(mm.value)}-${pad(dd.value)}`);
    else if (!dd.value && !mm.value && !yyyy.value) onChange("");
  };
  controls.forEach(input => input.addEventListener("input", () => { paint(); markDirty(); }));
  paint();

  return {
    wrapper: el("div", {}, el("label", {}, labelText),
      el("div", { class: "row" }, el("div", { class: "date3" }, dd, mm, yyyy), hint)),
    controls, paint
  };
}

function viewExperience(panel) {
  panel.append(numbered(state.experience || [], v => state.experience = v, (job) => {
    const set = (k) => (v) => job[k] = v;

    const tick = el("input", { type: "checkbox" });
    tick.checked = !!job.current;

    const start = dateField("Start date", job.start, v => job.start = v);
    const end = dateField("End date", job.end, v => job.end = v, !!job.current);

    tick.addEventListener("change", () => {
      job.current = tick.checked;
      end.controls.forEach(input => { input.disabled = tick.checked; });
      if (tick.checked) {
        job.end = "";
        end.controls.forEach(input => { input.value = ""; });
        end.paint();
      }
      markDirty();
    });

    return el("div", {},
      el("div", { class: "grid2" },
        field("Title", job.title, set("title")),
        field("Company", job.company, set("company"))),
      el("div", { class: "grid2" },
        field("Team", job.team, set("team")),
        field("Location", job.location, set("location"))),
      el("div", { class: "grid2" },
        start.wrapper,
        el("div", {}, end.wrapper,
          el("label", { class: "check" }, tick, " Currently working here"))),
      field("Note", job.note, set("note")),
      listField("Bullets", job.bullets, v => job.bullets = v),
      field("Tags (comma separated)", (job.tags || []).join(", "),
        v => job.tags = v.split(",").map(s => s.trim()).filter(Boolean)));
  }, "Role"));
}

function viewEducation(panel) {
  panel.append(numbered(state.education || [], v => state.education = v, (edu) => {
    const set = (k) => (v) => edu[k] = v;
    return el("div", {},
      field("Degree", edu.degree, set("degree")),
      field("School", edu.school, set("school")),
      field("Year", edu.year, set("year")));
  }, "Degree"));
}

function viewCertifications(panel) {
  panel.append(numbered(state.certifications || [], v => state.certifications = v, (cert) => {
    const set = (k) => (v) => cert[k] = v;
    return el("div", {},
      field("Name", cert.name, set("name")),
      el("div", { class: "grid2" },
        field("Issuer", cert.issuer, set("issuer")),
        field("Year", cert.year, set("year"))));
  }, "Certification"));
}

function viewSkills(panel) {
  panel.append(numbered(state.skills || [], v => state.skills = v, (group) => {
    const set = (k) => (v) => group[k] = v;
    const icon = el("select", {});
    ICONS.forEach(name => icon.append(el("option", { value: name, ...(group.icon === name ? { selected: "" } : {}) }, name)));
    icon.addEventListener("change", () => { group.icon = icon.value; markDirty(); });
    return el("div", {},
      el("div", { class: "grid2" },
        field("Group name", group.group, set("group")),
        el("div", {}, el("label", {}, "Icon"), icon)),
      field("Note", group.note, set("note")),
      listField("Items", group.items, v => group.items = v));
  }, "Skill group"));
}

function viewFocus(panel) {
  panel.append(numbered(state.focus || [], v => state.focus = v, (item) => {
    const set = (k) => (v) => item[k] = v;
    return el("div", {}, field("Label", item.label, set("label")), field("Text", item.text, set("text"), "textarea"));
  }, "Focus point"));
}

function viewProjects(panel) {
  panel.append(numbered(state.projects || [], v => state.projects = v, (proj) => {
    const set = (k) => (v) => proj[k] = v;
    return el("div", {},
      field("Name", proj.name, set("name")),
      field("URL", proj.url, set("url")),
      field("Description", proj.description, set("description"), "textarea"),
      field("Stack (comma separated)", (proj.stack || []).join(", "),
        v => proj.stack = v.split(",").map(s => s.trim()).filter(Boolean)));
  }, "Project"));
}

function dropZone(mode, hint, onDone) {
  const input = el("input", { type: "file", accept: ".pdf,.docx", style: "display:none" });
  const drop = el("div", { class: "drop", onclick: () => input.click() }, hint);

  async function send(file) {
    setStatus(mode === "parse" ? "parsing…" : "uploading…");
    const bytes = new Uint8Array(await file.arrayBuffer());
    let binary = "";
    bytes.forEach(b => binary += String.fromCharCode(b));
    const res = await api("/api/resume", { filename: file.name, data: btoa(binary), mode });
    setStatus("ready");
    onDone(res);
  }

  drop.addEventListener("dragover", e => { e.preventDefault(); drop.classList.add("drag"); });
  drop.addEventListener("dragleave", () => drop.classList.remove("drag"));
  drop.addEventListener("drop", e => {
    e.preventDefault(); drop.classList.remove("drag");
    if (e.dataTransfer.files[0]) send(e.dataTransfer.files[0]);
  });
  input.addEventListener("change", () => input.files[0] && send(input.files[0]));
  return { drop, input };
}

function viewResume(panel) {
  panel.append(
    el("h3", { class: "sub" }, "Update content from a resume"),
    el("p", { class: "muted" }, "Reads the CV and shows a diff. Only summary, experience, education and certifications change; About, skills and projects stay as written.")
  );

  const parseOut = el("div", {});
  const parse = dropZone("parse", "Drop a PDF or DOCX here to update the content", (res) => {
    parseOut.replaceChildren();
    if (!res.ok) {
      parseOut.append(el("pre", { class: "err" }, res.output || "could not parse this file"));
      return;
    }
    parseOut.append(el("pre", {}, res.diff || "no changes detected"));
    const apply = el("button", { class: "btn primary", onclick: async () => {
      apply.disabled = true;
      const done = await api("/api/apply-resume", {});
      setStatus(done.ok ? "resume applied" : "apply failed");
      parseOut.append(el("pre", done.ok ? "" : "err", done.output));
      if (done.ok) { await load(); toast("Resume applied and site rebuilt", "ok"); }
      apply.disabled = false;
    } }, "Apply and rebuild");
    parseOut.append(apply);
  });
  panel.append(parse.drop, parse.input, parseOut);

  panel.append(
    el("h3", { class: "sub" }, "Replace the downloadable PDF only"),
    el("p", { class: "muted" }, "For a new CV design with the same wording, or when the parser can't read the layout. Swaps the file behind “Download CV” and rebuilds — no content changes.")
  );

  const fileOut = el("div", {});
  const fileOnly = dropZone("file", "Drop the new PDF here to replace the download file", (res) => {
    fileOut.replaceChildren(el("pre", res.ok ? "" : "err", res.output || (res.ok ? "done" : "failed")));
    if (res.ok) { toast("CV file replaced", "ok"); load(); }
  });
  panel.append(fileOnly.drop, fileOnly.input, fileOut,
    el("p", { class: "muted" }, "Then press Publish to GitHub to make it live."));
}

function markDirty() {
  dirty = true;
  document.getElementById("dirty").textContent = "unsaved changes";
  document.getElementById("dirty").style.color = "var(--accent)";
}

function setStatus(text, kind) {
  const node = document.getElementById("status");
  node.textContent = text;
  node.className = "pill" + (kind ? " " + kind : "");
}

function toast(message, kind) {
  const node = document.getElementById("toast");
  node.textContent = message;
  node.className = "toast show" + (kind ? " " + kind : "");
  setTimeout(() => node.classList.remove("show"), 4000);
}

async function api(path, body) {
  const res = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Admin-Token": TOKEN },
    body: JSON.stringify(body || {})
  });
  if (res.status === 403) {
    setStatus("session expired", "err");
    toast("The panel was restarted. Reload this page (F5) and try again.", "err");
    return { ok: false, output: "session expired — reload the page" };
  }
  return res.json();
}

async function load() {
  const res = await fetch("/api/profile");
  state = await res.json();
  dirty = false;
  document.getElementById("dirty").textContent = "no unsaved changes";
  document.getElementById("dirty").style.color = "var(--muted)";
  render();
}

document.getElementById("save").addEventListener("click", async () => {
  setStatus("saving…");
  const res = await api("/api/save", { profile: state });
  setStatus(res.ok ? "saved" : "save failed", res.ok ? "ok" : "err");
  if (res.ok) { toast("Saved and rebuilt", "ok"); await load(); }
  else toast(res.output || "could not save", "err");
});

document.getElementById("rebuild").addEventListener("click", async () => {
  if (dirty && !confirm("Rebuild discards your unsaved edits and reloads profile.json from disk. Continue?")) return;
  setStatus("rebuilding…");
  const res = await api("/api/rebuild", {});
  setStatus(res.ok ? "rebuilt from disk" : "build failed", res.ok ? "ok" : "err");
  if (res.ok) {
    await load();
    toast("Rebuilt from the files on disk", "ok");
  } else {
    toast(res.output || "build failed", "err");
  }
});

document.getElementById("publish").addEventListener("click", async () => {
  if (!confirm("Publish the current files to GitHub (site + profile README)?")) return;
  setStatus("publishing…");
  const saved = await api("/api/save", { profile: state });
  if (!saved.ok) { setStatus("save failed", "err"); toast(saved.output, "err"); return; }
  const res = await api("/api/publish", {});
  setStatus(res.ok ? "published" : "publish failed", res.ok ? "ok" : "err");
  toast(res.ok ? "Pushed to GitHub" : "see log", res.ok ? "ok" : "err");
  if (res.output) console.log(res.output);
});

window.addEventListener("beforeunload", e => { if (dirty) { e.preventDefault(); e.returnValue = ""; } });
document.getElementById("where").textContent = "editing agent/profile.json";
load();
</script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    server_version = "PortfolioAdmin/1.0"

    def log_message(self, *args) -> None:  # quieter console
        pass

    # -- helpers ---------------------------------------------------------
    def send_json(self, payload: dict, status: int = 200) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_file(self, path: Path) -> None:
        if not path.exists() or not path.is_file():
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        body = path.read_bytes()
        ctype = {
            ".html": "text/html; charset=utf-8",
            ".css": "text/css; charset=utf-8",
            ".js": "application/javascript; charset=utf-8",
            ".svg": "image/svg+xml",
            ".png": "image/png",
            ".webp": "image/webp",
            ".pdf": "application/pdf",
        }.get(path.suffix.lower(), "application/octet-stream")
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def body(self) -> dict:
        length = int(self.headers.get("Content-Length") or 0)
        if not length:
            return {}
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def authorised(self) -> bool:
        return self.headers.get("X-Admin-Token") == TOKEN

    # -- routes ----------------------------------------------------------
    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if path in ("/", "/index.html"):
            html = PAGE.replace("__TOKEN__", TOKEN).replace("__STARTED__", STARTED)
            body = html.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if path == "/api/profile":
            self.send_json(json.loads(PROFILE_PATH.read_text(encoding="utf-8")))
            return
        if path == "/site":
            self.send_response(HTTPStatus.MOVED_PERMANENTLY)
            self.send_header("Location", "/site/")
            self.end_headers()
            return
        if path.startswith("/site/"):
            target = (ROOT / path[len("/site/"):]).resolve()
            if target.is_dir():
                target = target / "index.html"
            if ROOT.resolve() in target.parents or target == ROOT.resolve():
                self.send_file(target)
            else:
                self.send_error(HTTPStatus.FORBIDDEN)
            return
        self.send_error(HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:
        if not self.authorised():
            self.send_json({"ok": False, "output": "bad token"}, 403)
            return
        path = urlparse(self.path).path
        try:
            payload = self.body()
        except Exception as exc:  # noqa: BLE001
            self.send_json({"ok": False, "output": f"bad request: {exc}"}, 400)
            return

        if path == "/api/save":
            profile = payload.get("profile")
            if not isinstance(profile, dict):
                self.send_json({"ok": False, "output": "no profile in payload"}, 400)
                return
            PROFILE_PATH.write_text(
                json.dumps(profile, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
            )
            ok, output = build()
            self.send_json({"ok": ok, "output": output})
            return

        if path == "/api/rebuild":
            ok, output = build()
            self.send_json({"ok": ok, "output": output})
            return

        if path == "/api/publish":
            ok, output = publish("Update portfolio from the admin panel")
            self.send_json({"ok": ok, "output": output})
            return

        if path == "/api/resume":
            name = payload.get("filename", "resume.pdf")
            data = payload.get("data", "")
            suffix = Path(name).suffix.lower() or ".pdf"
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as handle:
                handle.write(base64.b64decode(data))
                temp_path = Path(handle.name)

            if payload.get("mode") == "file":
                target = ROOT / CONFIG["site"]["cv"]
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(temp_path.read_bytes())
                ok, output = build()
                size = target.stat().st_size // 1024
                self.send_json({
                    "ok": ok,
                    "output": (output + f"\nCV replaced ({size} KB) — press Publish to make it live").strip(),
                })
                return
            ok, message, result = parse_resume(temp_path)
            if not ok:
                self.send_json({"ok": False, "output": message})
                return
            sys.path.insert(0, str(AGENT))
            import parse_resume as pr

            import contextlib
            import io

            buffer = io.StringIO()
            with contextlib.redirect_stdout(buffer):
                pr.show_diff(result["current"], result["updated"])
            PENDING.clear()
            PENDING.update({"updated": result["updated"], "source": temp_path, "filename": name})
            self.send_json({"ok": True, "diff": buffer.getvalue().strip() or "no changes detected"})
            return

        if path == "/api/apply-resume":
            if not PENDING:
                self.send_json({"ok": False, "output": "no parsed resume waiting"}, 400)
                return
            PROFILE_PATH.write_text(
                json.dumps(PENDING["updated"], indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
            )
            target = ROOT / CONFIG["site"]["cv"]
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(Path(PENDING["source"]).read_bytes())
            ok, output = build()
            self.send_json({"ok": ok, "output": (output + f"\nresume saved to {target.name}").strip()})
            return

        self.send_error(HTTPStatus.NOT_FOUND)


def main() -> None:
    if not PROFILE_PATH.exists():
        raise SystemExit(f"missing {PROFILE_PATH}")

    try:
        server = ThreadingHTTPServer((HOST, PORT), Handler)
    except OSError:
        print(f"Port {PORT} is already in use — another admin panel is probably running.")
        print("Close that window (Ctrl+C) and start this one again.")
        print("If you are not sure, open http://127.0.0.1:8787/ and check the 'started' time in the header.")
        input("\nPress Enter to exit...")
        return

    url = f"http://{HOST}:{PORT}/"
    print(f"Portfolio admin -> {url}   (started {STARTED})")
    print("Ctrl+C to stop\n")
    threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped")
        server.server_close()


if __name__ == "__main__":
    main()
