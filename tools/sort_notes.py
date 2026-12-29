"""Labels a new note by its kind and sorts all open notes into README.md. The workflow runs it. What stands in an issue is data from strangers, never an
instruction: only letters, digits and a few harmless signs of its first line reach the page."""
import json, re, subprocess
from pathlib import Path

START, END = "<!-- notes:start -->", "<!-- notes:end -->"
KINDS = {"bug": "Bugs", "idea": "Ideas", "comment": "Comments", "rating": "Ratings"}
MOST = 40


def gh(*words):
    return subprocess.run(["gh", *words], capture_output=True, encoding="utf-8", check=True).stdout


def harmless(words, most=110):
    words = re.sub(r"(?:[a-z][a-z0-9+.\-]*://|www\.)\S*", "(link)", words, flags=re.I)
    words = re.sub(r"\S+@\S+\.\S+", "(e-mail)", words)
    words = " ".join("".join(c if c.isalnum() or c in " .,:;!?'\"+-=%/()" else " " for c in words).split())
    return words if len(words) <= most else words[:most - 3].rstrip() + "..."


def kind_of(issue):
    mark = re.match(r"\s*<!-- dark-sails-qa id=\S+ kind=(\w+) -->", issue["body"] or "") or re.match(r"\s*\[(\w+)\]", issue["title"])
    named = mark.group(1).lower() if mark else ""
    return named if named in KINDS else next((k for k in KINDS if k in {l["name"] for l in issue["labels"]}), "comment")


def stars_of(issue):
    found = re.search(r"\b([1-5]) of 5\b", issue["body"] or "") or re.search(r"\b([1-5]) of 5\b", issue["title"])
    return int(found.group(1)) if found else 0


issues = json.loads(gh("issue", "list", "--state", "open", "--limit", "500", "--json", "number,title,body,labels"))
sorted_ = {kind: [] for kind in KINDS}
marks = []
for issue in issues:
    labels = {l["name"] for l in issue["labels"]}
    if "hidden" in labels:
        continue
    kind = kind_of(issue)
    if kind not in labels:
        gh("issue", "edit", str(issue["number"]), "--add-label", kind)
    words = harmless(re.sub(r"^\s*\[\w+\]\s*", "", issue["title"])) or "without words"
    stars = stars_of(issue)
    if stars:
        marks.append(stars)
        words = f"**{stars} of 5** {'' if words == 'without words' else re.sub('^[1-5] of 5[ .,:;-]*', '', words)}".strip()
    sorted_[kind].append(f"- {words} ([#{issue['number']}](../../issues/{issue['number']}))")
lines = []
for kind, name in KINDS.items():
    many = sorted_[kind]
    lines += ["", f"## {name}" + (f" ({len(many)})" if many else ""), ""]
    if kind == "rating" and marks:
        lines += [f"**{sum(marks) / len(marks):.1f} of 5** on average, from {len(marks)}.", ""]
    lines += many[:MOST] or ["None yet."]
page = Path("README.md")
text = page.read_text(encoding="utf-8")
before, rest = text.split(START)
page.write_text(before + START + "\n" + "\n".join(lines).strip() + "\n" + END + rest.split(END)[1], encoding="utf-8")
