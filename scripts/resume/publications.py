"""Sync resume citations by stable IDs, keeping site-only BibTeX metadata."""
import re
import sys
from pathlib import Path

# Linked papers use their existing arXiv / DOI identifiers. The unlinked
# EMSE article is identified by its authors until it has a DOI in Overleaf.
papers = {
    "2605.20548": "chun2026agents",
    "10.1145/3846189": "chun2025multi",
    "2506.05614": "santana2025prompting",
    "Gabriel B. Lemos, Enio G. S. Junior": "lemos2027adr",
}


def parse(raw):
    raw = " ".join(raw.split())
    raw = re.sub(r"\\textbf\{([^}]+)\}", r"\1", raw)
    names, year, citation = re.fullmatch(r"(.+?) \((\d{4})\)\. (.+)", raw).groups()
    authors = []
    for name in names.split(", "):
        for surname in ("Santana Jr", "de Almeida"):
            if name.endswith(" " + surname):
                name = "{" + surname + "}, " + name[:-len(surname)].strip()
                break
        else:
            first, last = name.rsplit(" ", 1)
            name = last + ", " + first
        authors.append(name)
    linked = re.fullmatch(r"\\href\{(https://[^}]+)\}\{(.+?)\} (.+)", citation)
    if linked:
        url, title, venue = linked.groups()
    else:
        title, venue = re.split(r" (?=\\textit\{)", citation, maxsplit=1)
        url = None
    venue = re.sub(r"\\textit\{([^}]+)\}", r"\1", venue)
    if venue.startswith("(Manuscript") and venue.endswith(")"):
        venue = venue[1:-1]
    fields = dict(author=" and ".join(authors), title=title.rstrip("."), year=year,
                  journal=venue.rstrip("."))
    if url:
        fields["html"] = url
    for value in fields.values():
        if not value or re.search(r"[<>@]|\\(?![&%_])", value) or value.count("{") != value.count("}"):
            raise ValueError("Unsupported publication formatting")
    return fields


def sync(tex, bib):
    tex = re.sub(r"(?m)(?<!\\)%.*$", "", tex)
    section = tex.split(r"\begin{rSection}{Publications}", 1)[1].split(r"\end{rSection}", 1)[0]
    section = re.sub(r"\\vspace\{[^}]*\}", "", section).strip()
    seen = set()
    for raw in re.split(r"\n\s*\n", section):
        keys = [key for marker, key in papers.items() if marker in raw]
        if not keys:
            print("::warning::Unmapped Overleaf paper. Review the separate publication discovery workflow.")
            continue
        if len(keys) != 1 or keys[0] in seen:
            raise ValueError("Ambiguous publication match")
        key = keys[0]
        seen.add(key)
        fields = parse(raw)
        pattern = re.compile(r"(?ms)^@article\{" + key + r",\n(.*?)^\}")
        match, = list(pattern.finditer(bib))
        keep = [line for line in match[1].splitlines()
                if not re.match(r"\s*(author|title|year|journal|note|html)\s*=", line)]
        lines = ["@article{" + key + ","] + ["  " + k + "={" + v + "}," for k, v in fields.items()]
        bib = bib[:match.start()] + "\n".join(lines + keep + ["}"]) + bib[match.end():]
    if not seen:
        raise ValueError("No recognized entries. Check the resume publication format.")
    return bib


if __name__ == "__main__":
    target = Path("_bibliography/papers.bib")
    tex = Path(sys.argv[1]).read_text()
    updated = sync(tex, target.read_text())
    if sync(tex, updated) != updated:
        raise ValueError("Unstable publication conversion")
    target.write_text(updated)
