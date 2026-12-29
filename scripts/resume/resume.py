"""Validate extracted PDF text and turn this resume.cls project's sections into Jekyll data."""
import html
import re
import sys
from pathlib import Path
import yaml


def check(text):
    normalized = " ".join(text.split())
    expected = ["YONG JIN (JINA) CHUN", "chunyj@uci.edu", "chunyj.github.io",
                "Google Scholar", "SUMMARY", "EDUCATION", "WORK EXPERIENCES",
                "PUBLICATIONS", "SKILLS", "PROJECTS", "PROFESSIONAL SERVICE",
                "AWARDS AND HONORS", "STUDENT MENTOR"]
    offset = 0
    for field in expected:
        index = normalized.find(field, offset)
        if index < 0:
            raise ValueError(f"Missing or out of order: {field}")
        offset = index + len(field)
    if re.search(r"[#§ï\x7f-\x9f\ue000-\uf8ff\ufffd]", normalized.split("SUMMARY")[0]):
        raise ValueError("Unexpected icon or encoding in contact information")
    for keyword in ["Microsoft Research", "PhD Research Intern", "Software Engineering",
                    "University of California, Irvine", "Python", "PyTorch"]:
        if keyword not in normalized:
            raise ValueError(f"Missing extracted term: {keyword}")
    if len(normalized) < 4000 or "\ufffd" in normalized:
        raise ValueError("Incomplete or incorrectly encoded PDF")
    print("PDF text passed contact, section order, length and keyword checks.")


def clean(raw):
    raw = re.sub(r"\\href\{[^}]+\}", "", raw)
    raw = re.sub(r"\\(?:bf|em|textbf|textit)\b", "", raw)
    raw = raw.replace(r"\&", "&").replace(r"\%", "%").replace(r"\_", "_")
    raw = raw.replace(r"\hfill", " · ").replace(r"\\", " ")
    if "\\" in raw:
        raise ValueError("Unsupported TeX command in CV entry. Review the converter.")
    return html.escape(" ".join(raw.replace("{", "").replace("}", "").split()), quote=False)


def convert(tex, current):
    tex = re.sub(r"(?m)(?<!\\)%.*$", "", tex)
    tex = re.sub(r"\\vspace\{[^}]*\}", "", tex)
    parts = re.findall(r"\\begin\{rSection\}\{([^}]+)\}(.*?)\\end\{rSection\}", tex, re.S)
    sections = dict(parts)
    if len(parts) != len(sections) or set(sections) != {
        "Summary", "Education", "Work Experiences", "Publications", "Skills",
        "Projects", "Professional Service", "Awards and Honors", "Student Mentor"
    }:
        raise ValueError("Section structure changed. Review the converter before publishing.")
    general = current[0]
    if general["title"] != "General Information":
        raise ValueError("Unexpected CV schema")
    fields = {"Full Name": r"\\name\{([^}]+)\}", "Email": r"mailto:([^}]+)"}
    for field in general["contents"]:
        if field["name"] in fields:
            field["value"] = clean(re.search(fields[field["name"]], tex)[1])
    result = [general]
    names = {"Work Experiences": "Experience", "Student Mentor": "Mentorship"}
    for name, body in parts:
        if name in ("Summary", "Publications"):
            # The existing website has its own biography and bibliography.
            continue
        entries = []
        if name in ("Work Experiences", "Projects"):
            blocks = body.split(r"\end{itemize}")
            if blocks.pop().strip():
                raise ValueError("Unparsed final item")
            for block in blocks:
                header, bullets = block.split(r"\begin{itemize}")
                items = [clean(b) for b in bullets.split(r"\item") if b.strip()]
                if not items:
                    raise ValueError("Empty experience or project")
                if name == "Projects":
                    url = re.search(r"\\href\{(https://[^}]+)\}", header)[1]
                    entry = dict(title=clean(header), items=items,
                                 linkitems=[dict(link=html.escape(url), linkname="GitHub")])
                    for link in re.findall(r"\\href\{(https://[^}]+)\}", bullets):
                        entry["linkitems"].append(dict(link=html.escape(link), linkname="Demo"))
                else:
                    top, bottom = header.split(r"\\", 1)
                    role, date = top.split(r"\hfill")
                    entry = dict(title=clean(role).rstrip(","), year=clean(date),
                                 institution=clean(bottom), items=items)
                entries.append(entry)
        else:
            for block in re.split(r"(?m)(?=^\{\\bf\s)", body):
                if not block.strip():
                    continue
                if name == "Professional Service":
                    role, date = block.split(r"{\em")
                    entry = dict(title=clean(role.replace(r"\hfill", "")), year=clean(date))
                elif name == "Skills":
                    title, items = block.split(r"\\", 1)
                    entry = dict(title=clean(title), items=[clean(items)])
                else:
                    first, *rest = block.split(r"\\")
                    title, date = first.split(r"\hfill")
                    entry = dict(title=clean(title), year=clean(date))
                    if name == "Education":
                        entry["title"], entry["institution"] = map(str.strip, entry["title"].split(", ", 1))
                    else:
                        entry["institution"] = clean(rest.pop(0))
                    if rest:
                        entry["items"] = [clean(x) for x in rest if x.strip()]
                entries.append(entry)
        if not entries:
            raise ValueError("Empty section " + name)
        result.append(dict(title=names.get(name, name),
                           type="nested_list" if name == "Skills" else "time_table", contents=entries))
    return result


if __name__ == "__main__":
    check(Path(sys.argv[2]).read_text())
    target = Path("_data/cv.yml")
    data = convert(Path(sys.argv[1]).read_text(), yaml.safe_load(target.read_text()))
    target.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False, width=160))
