#!/usr/bin/env bash
# Regenerate LaTeX bodies from markdown: chapters/ -> tex/ for thesis_main.tex.
#
# The interim-report tree this script used to also serve was removed once
# "MTP 2/report/" superseded it; that report is written directly in LaTeX
# and does not go through this path.
#
# The generated files are overwritten every run -- edit the markdown, not the
# LaTeX. Unicode is mapped to LaTeX commands here so the document builds under
# pdfLaTeX without fontspec.
set -euo pipefail
cd "$(dirname "$0")/.."
SRC=chapters; OUT=tex
mkdir -p "$OUT"
for f in "$SRC"/0[1-9]_*.md; do
  pandoc "$f" -f markdown -t latex --top-level-division=chapter --natbib \
    -o "$OUT/$(basename "$f" .md).tex"
done
export SRC OUT
python3 - <<'PY'
import re, pathlib, subprocess
MATH = {"ρ":r"\rho","κ":r"\kappa","λ":r"\lambda","δ":r"\delta","₀":"_0","₁":"_1",
        "×":r"\times","≈":r"\approx","≥":r"\geq","≤":r"\leq","±":r"\pm","÷":r"\div",
        "−":"-","∈":r"\in","→":r"\rightarrow","ℝ":r"\mathbb{R}","·":r"\cdot",
        "●":r"\bullet","○":r"\circ","◐":r"\odot",
        # Chapter 7's algorithm block uses these; without them pdfLaTeX fails.
        "ε":r"\varepsilon","τ":r"\tau","←":r"\leftarrow","⊥":r"\bot","≠":r"\neq",
        "σ":r"\sigma","μ":r"\mu","θ":r"\theta","α":r"\alpha","β":r"\beta",
        # Algorithm comments in the generated chapters.
        "▷":r"\triangleright"}
# Box-drawing goes to ASCII: pdfLaTeX has no glyphs for it, and the only use
# is the pipeline diagram inside a verbatim block.
TEXT = {"§":r"\S{}","Ś":r"\'{S}","ã":r"\~{a}","─":"-","│":"|","┼":"+","┐":"+",
        "┴":"+","├":"+","└":"+","┌":"+","►":">","▼":"v","✅":r"\textbf{pass}",
        "❌":r"\textbf{fail}","➖":"--","✓":r"\checkmark","✗":"x",
        # Accented author names in the references.
        "ı\u0301":r"\'{\i}","á":r"\'{a}","é":r"\'{e}","ï":r'\"{\i}',"ı":r"\i{}"}

ALIGN = {"raggedright": "l", "centering": "c", "raggedleft": "r"}
PCOL = r">\{\\(raggedright|centering|raggedleft)\\arraybackslash\}p\{[^{}]*\\real\{[\d.]+\}[^{}]*\}"

def visible(cell):
    cell = re.sub(r"\\(?:textless|textgreater)\{\}", "<", cell)
    cell = re.sub(r"\\[a-zA-Z]+", "", cell)
    return len(" ".join(re.sub(r"[{}\\$()%]", "", cell).split()))

def natural_table(m):
    """Set a table of short cells at its natural width in a smaller font.

    Pandoc gives every long table proportional paragraph columns, which wrap
    numbers and intervals inside their cells. Tables whose cells are all short
    (the numeric ones) read better with plain l/c/r columns.
    """
    t = m.group(0)
    if r"\endlastfoot" not in t or not re.search(PCOL, t):
        return t
    rows = [r for r in re.split(r"\\\\\s*\n", t.split(r"\endlastfoot")[1])
            if "&" in r and r"\multicolumn" not in r]
    widths = {}
    for r in rows:
        for i, c in enumerate(re.split(r"(?<!\\)&", r)):
            widths[i] = max(widths.get(i, 0), visible(c))
    if not widths or sum(widths.values()) > 80 or max(widths.values()) > 50:
        return t
    cut = r"\caption" if r"\caption" in t else r"\toprule"
    head, rest = t.split(cut, 1)
    head = re.sub(PCOL, lambda g: ALIGN[g.group(1)], head)
    rest = re.sub(r"\\multicolumn\{(\d+)\}\{(@\{\})?" + PCOL + r"(@\{\})?\}",
                  lambda g: "\\multicolumn{%s}{%s%s%s}" % (g.group(1), g.group(2) or "", ALIGN[g.group(3)], g.group(4) or ""), rest)
    rest = re.sub(r"\\begin\{minipage\}\[b\]\{\\linewidth\}\\(?:raggedright|centering|raggedleft)\s*(.*?)\s*\\end\{minipage\}",
                  r"\1", rest, flags=re.S)
    size = "scriptsize" if len(widths) >= 9 else "footnotesize"
    return "{\\%s\\setlength{\\tabcolsep}{4pt}\n" % size + head + cut + rest + "}"

def clean(s):
    s = re.sub(r"\\begin\{center\}\s*\\rule\{0\.5\\linewidth\}\{0\.5pt\}\s*\\end\{center\}\s*","",s)
    s = s.replace("{../reports/figures/", "{reports/figures/")
    s = re.sub(r"\\pandocbounded\{\\includegraphics\[keepaspectratio,alt=\{.*?\}\]\{(.*?)\}\}",
               lambda m: f"\\includegraphics[width=\\linewidth,keepaspectratio]{{{m.group(1)}}}",
               s, flags=re.S)
    s = re.sub(r"\\includegraphics\[width=\\linewidth,keepaspectratio\]\{(.*?)\}",
               lambda m: m.group(0) + f"\n\\label{{fig:{pathlib.Path(m.group(1)).stem}}}", s)
    # The markdown carries its own numbers for the HTML draft; LaTeX numbers
    # chapters, sections and captions itself, so drop the written ones.
    s = re.sub(r"\\chapter\{Chapter \d+: ", r"\\chapter{", s)
    s = re.sub(r"\\((?:sub)*section)\{\d+(?:\.\d+)+ ", r"\\\1{", s)
    s = re.sub(r"\\caption\{(?:Figure|Table) \d+\.\d+: ", r"\\caption{", s)
    # longtable steps the table counter even without a caption; undo that.
    s = re.sub(r"\\begin\{longtable\}.*?\\end\{longtable\}",
               lambda m: m.group(0) if r"\caption" in m.group(0)
               else "\\addtocounter{table}{-1}\n" + m.group(0), s, flags=re.S)
    s = re.sub(r"\\begin\{longtable\}.*?\\end\{longtable\}", natural_table, s, flags=re.S)
    s = s.replace(r"\chapter{References}",
                  r"\chapter*{References}\addcontentsline{toc}{chapter}{References}")
    for u,t in MATH.items(): s = s.replace(u, f"\\ensuremath{{{t}}}")
    for u,t in TEXT.items(): s = s.replace(u, t)
    return s

import os
OUT = os.environ.get("OUT", "tex"); SRC = os.environ.get("SRC", "chapters")
for p in sorted(pathlib.Path(OUT).glob("0[1-9]*.tex")):
    p.write_text(clean(p.read_text()))

src = pathlib.Path(f"{SRC}/00_front_matter.md").read_text()
# Split the front matter on its section headings. The trailing section is
# optional, so an absent end marker means "to the end of the file" rather
# than an error -- the two trees do not carry identical front matter.
for name, start, end in [("00_abstract", "## Abstract", "## Abbreviations"),
                         ("00_abbreviations", "## Abbreviations", None)]:
    if start not in src:
        continue
    a = src.index(start)
    b = src.index(end) if (end and end in src) else len(src)
    md = src[a:b].replace(start, "").strip().rstrip("-").strip()
    out = subprocess.run(["pandoc","-f","markdown","-t","latex"],
                         input=md, text=True, capture_output=True).stdout
    pathlib.Path(f"{OUT}/{name}.tex").write_text(clean(out))

bad = {p.name: sum(1 for c in p.read_text() if ord(c) > 127)
       for p in pathlib.Path(OUT).glob("*.tex")}
left = {k: v for k, v in bad.items() if v}
print(f"regenerated {OUT}/ ;", "non-ASCII remaining:", left if left else "none")
PY
