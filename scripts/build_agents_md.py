#!/usr/bin/env python3
"""Build AGENTS.md fallback files from the skills/ folder.

Usage (run from the pack root, the folder that contains skills/):
  python3 scripts/build_agents_md.py            # writes AGENTS.md (index) and .rails-skills/ (full copies)
  python3 scripts/build_agents_md.py --full     # writes one AGENTS.md with every skill inlined
  python3 scripts/build_agents_md.py --out DIR  # write into DIR instead of the current folder

No dependencies beyond Python 3. The generated files are plain Markdown.
"""
import argparse, os, re, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
PACK = os.path.dirname(HERE)
SKILLS = os.path.join(PACK, "skills")
MARK_START = "<!-- rails-pro-skills:start -->"
MARK_END = "<!-- rails-pro-skills:end -->"


def parse(path):
    text = open(path, encoding="utf-8").read()
    meta, body = {}, text
    if text.startswith("---"):
        _, fm, body = text.split("---", 2)
        for line in fm.strip().splitlines():
            if ":" in line and not line.startswith(" "):
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip().strip('"')
    return meta, body.strip()


def load():
    out = []
    for name in sorted(os.listdir(SKILLS)):
        p = os.path.join(SKILLS, name, "SKILL.md")
        if os.path.isfile(p):
            meta, body = parse(p)
            extras = sorted(f for f in os.listdir(os.path.join(SKILLS, name)) if f != "SKILL.md")
            out.append((name, meta.get("description", ""), body, extras))
    return out


def demote(body, levels=2):
    """Push headings down so skill sections nest under the file's own headings; skip code fences."""
    lines, fence = [], False
    for line in body.splitlines():
        if line.lstrip().startswith("```"):
            fence = not fence
        if not fence and re.match(r"^#{1,6} ", line):
            line = "#" * levels + line
        lines.append(line)
    return "\n".join(lines)


def index_file(skills):
    L = [MARK_START, "# Rails Pro Skills (index for agents that do not read SKILL.md)", "",
         "This Rails project has a set of task playbooks (\"skills\") in `.rails-skills/`.",
         "Before starting a task, check the table below. If one skill matches the task, **read that file first**",
         "and follow it. If it links to helper files in the same folder, read those too when the skill says so.",
         "Read only the skills you need, so the context stays small. If the project has its own conventions,",
         "the project's conventions win where they conflict with a skill.", "",
         "| Skill | When to use it | File |", "|---|---|---|"]
    for name, desc, _, _ in skills:
        when = desc.split(" Use when ")
        use = ("Use when " + when[1]) if len(when) > 1 else desc
        L.append(f"| `{name}` | {use.replace('|', '/')} | `.rails-skills/{name}/SKILL.md` |")
    L += ["", "If you cannot open files on demand, ask the user to paste the relevant skill, or use the single-file",
          "version built with `--full`.", MARK_END, ""]
    return "\n".join(L)


def full_file(skills):
    L = [MARK_START, "# Rails Pro Skills (all skills in one file)", "",
         "Each section below is one task playbook. Use only the section that matches the current task.", ""]
    for name, desc, body, extras in skills:
        L += [f"## {name}", "", f"_{desc}_", ""]
        if extras:
            L += ["Helper files: " + ", ".join(f"`{e}`" for e in extras) + f" (in `.rails-skills/{name}/`).", ""]
        L += [demote(body), ""]
    L += [MARK_END, ""]
    return "\n".join(L)


def merge_or_write(path, block):
    """Replace a previous generated block, append to an existing file, or create the file."""
    if os.path.exists(path):
        old = open(path, encoding="utf-8").read()
        if MARK_START in old and MARK_END in old:
            pre = old.split(MARK_START)[0]
            post = old.split(MARK_END, 1)[1]
            new = pre + block.rstrip("\n") + "\n" + post.lstrip("\n")
        else:
            new = old.rstrip("\n") + "\n\n" + block
        if new != old:
            shutil.copy2(path, path + ".bak")
        open(path, "w", encoding="utf-8").write(new)
        print(f"updated {path} (previous version saved as {os.path.basename(path)}.bak)")
    else:
        open(path, "w", encoding="utf-8").write(block)
        print(f"created {path}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--full", action="store_true", help="inline every skill into AGENTS.md")
    ap.add_argument("--out", default=".", help="target folder (default: current folder)")
    a = ap.parse_args()
    skills = load()
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    dest = os.path.join(out, ".rails-skills")
    if os.path.abspath(SKILLS) != dest:
        if os.path.exists(dest):
            shutil.rmtree(dest)
        shutil.copytree(SKILLS, dest)
    print(f"copied {len(skills)} skills to {dest}")
    merge_or_write(os.path.join(out, "AGENTS.md"), full_file(skills) if a.full else index_file(skills))


if __name__ == "__main__":
    main()
