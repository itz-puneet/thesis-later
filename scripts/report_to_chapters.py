#!/usr/bin/env python3
"""Regenerate the thesis draft chapters (chapters/*.md) from the MTP 2 report.

The report in "MTP 2/report/main.tex" holds the complete, current text of the
thesis. This script splits it into one markdown file per chapter, so that the
existing draft tooling keeps working: scripts/build_thesis.sh builds
Thesis_Draft.pdf from chapters/, and scripts/md_to_tex.sh feeds thesis_main.tex.
Edit the report, then run this script; do not edit chapters/ by hand.

Usage (from the repository root):
    python scripts/report_to_chapters.py --aux path/to/main.aux [--tectonic path]

--aux      the .aux file of a LaTeX build of the report (tectonic
           --keep-intermediates), used for the numbers of chapters, sections,
           figures, tables, equations and algorithms.
--tectonic a LaTeX engine used to draw the report's TikZ figures as PNG; only
           needed when reports/figures/fig_tikz_*.png are missing or --redraw
           is given.
"""
from __future__ import annotations
import argparse
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / 'MTP 2' / 'report'
FIGS = ROOT / 'reports' / 'figures'
CHAPTERS = ROOT / 'chapters'
NAMES = ['01_introduction', '02_literature_review', '03_gaps_objectives_questions', '04_dataset',
         '05_methodology', '06_label_quality_and_impact', '07_mechanism', '08_noise_aware_learning',
         '09_conclusion']
TIKZ_PREAMBLE = r"""\documentclass[border=4pt]{standalone}
\usepackage[T1]{fontenc}
\usepackage{mathptmx}
\usepackage{amsmath}
\usepackage{setspace}
\usepackage{xcolor}
\usepackage{tikz}
\usetikzlibrary{positioning,arrows.meta,shapes.geometric}
\newcommand{\rhoz}{\rho_0}
\newcommand{\rhoo}{\rho_1}
\begin{document}
"""


def braced(s, i):
    """Return (content, end) of the {...} group starting at s[i] == '{'."""
    assert s[i] == '{', s[i:i + 20]
    depth = 0
    for j in range(i, len(s)):
        if s[j] == '{' and s[j - 1] != '\\':
            depth += 1
        elif s[j] == '}' and s[j - 1] != '\\':
            depth -= 1
            if depth == 0:
                return s[i + 1:j], j + 1
    raise ValueError('unbalanced braces')


def labels(aux):
    out = {}
    for m in re.finditer(r'\\newlabel\{([^}]*)\}\{\{([^}]*)\}', Path(aux).read_text()):
        out[m.group(1)] = m.group(2)
    return out


def bib_numbers(tex):
    body = tex[tex.index(r'\begin{thebibliography}'):]
    keys = re.findall(r'\\bibitem\{([^}]*)\}', body)
    return {k: i + 1 for i, k in enumerate(keys)}


def replace_refs(s, lab, bib):
    s = re.sub(r'\\ref\{([^}]*)\}', lambda m: lab[m.group(1)], s)

    def cite(m):
        nums = sorted(bib[k.strip()] for k in m.group(1).split(','))
        return '[' + ', '.join(map(str, nums)) + ']'
    s = re.sub(r'\\cite\{([^}]*)\}', cite, s)
    return s.replace(r'\rhoz', r'\rho_0').replace(r'\rhoo', r'\rho_1')


def png_for(name, tectonic, redraw, tikz=None):
    target = FIGS / f'{name}.png'
    if target.exists() and not redraw:
        return target.name
    FIGS.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as d:
        if tikz is None:
            pdf = REPORT / 'figures' / f'{name}.pdf'
            if not pdf.exists():
                raise FileNotFoundError(pdf)
        else:
            if not tectonic:
                raise SystemExit(f'--tectonic is needed to draw {name}')
            src = Path(d) / 'fig.tex'
            src.write_text(TIKZ_PREAMBLE + tikz + '\n\\end{document}\n')
            subprocess.run([tectonic, '-X', 'compile', '--outdir', d, str(src)], check=True,
                           capture_output=True)
            pdf = Path(d) / 'fig.pdf'
        subprocess.run(['pdftoppm', '-png', '-r', '200', '-singlefile', str(pdf), str(target.with_suffix(''))],
                       check=True)
    return target.name


def algorithm_block(body):
    """Turn an algorithmic environment into a markdown line block."""
    caption, _ = braced(body, body.index(r'\caption') + len(r'\caption'))
    algo = body[body.index(r'\begin{algorithmic}'):body.index(r'\end{algorithmic}')]
    algo = re.sub(r'\\begin\{algorithmic\}(\[\d+\])?', '', algo)
    lines, indent, i, current = [], 0, 0, ''
    keywords = {r'\EndFor': 'end for', r'\EndWhile': 'end while', r'\EndIf': 'end if', r'\Else': 'else'}

    def flush():
        nonlocal current
        if current.strip():
            lines.append('\u00a0' * (4 * indent) + ' '.join(current.split()))
        current = ''
    while i < len(algo):
        if algo.startswith(r'\State', i):
            flush()
            i += len(r'\State')
        elif algo.startswith(r'\Require', i):
            flush()
            current = '**Input:** '
            i += len(r'\Require')
        elif any(algo.startswith(k, i) for k in (r'\For{', r'\While{', r'\If{')):
            flush()
            kind = algo[i + 1:algo.index('{', i)]
            cond, i = braced(algo, algo.index('{', i))
            word = {'For': ('for', 'do'), 'While': ('while', 'do'), 'If': ('if', 'then')}[kind]
            lines.append('\u00a0' * (4 * indent) + f'**{word[0]}** {cond.strip()} **{word[1]}**')
            indent += 1
        elif any(algo.startswith(k, i) for k in keywords):
            flush()
            k = next(k for k in keywords if algo.startswith(k, i))
            if k == r'\Else':
                lines.append('\u00a0' * (4 * (indent - 1)) + '**else**')
            else:
                indent -= 1
                lines.append('\u00a0' * (4 * indent) + f'**{keywords[k]}**')
            i += len(k)
        elif algo.startswith(r'\Comment{', i):
            text, i = braced(algo, i + len(r'\Comment'))
            current += f' \u25b7 *{text.strip()}*'
        else:
            current += algo[i]
            i += 1
    flush()
    return caption, lines


def preprocess(s, lab, tectonic, redraw, algos):
    # Figures: number the caption, draw TikZ pictures, point to PNG files.
    def figure(m):
        body = m.group(0)
        key = re.search(r'\\label\{(fig:[^}]*)\}', body).group(1)
        if r'\begin{tikzpicture}' in body:
            tikz = body[body.index(r'\begin{tikzpicture}'):body.index(r'\end{tikzpicture}') + len(r'\end{tikzpicture}')]
            name = png_for('fig_tikz_' + key.split(':')[1].replace('-', '_'), tectonic, redraw, tikz)
            body = body.replace(tikz, r'\includegraphics{' + name + '}')
        else:
            body = re.sub(r'\\includegraphics(\[[^]]*\])?\{([^}]*)\}',
                          lambda g: r'\includegraphics{' + png_for(g.group(2), tectonic, redraw) + '}', body)
        return body.replace(r'\caption{', r'\caption{Figure ' + lab[key] + ': ', 1)
    s = re.sub(r'\\begin\{figure\}.*?\\end\{figure\}', figure, s, flags=re.S)

    def table(m):
        body = m.group(0)
        key = re.search(r'\\label\{(tab:[^}]*)\}', body).group(1)
        body = body.replace(r'\resizebox{\linewidth}{!}{%', '').replace(r'\end{tabular}}', r'\end{tabular}')
        # Pandoc does not read @{} inside a \multicolumn column spec.
        body = re.sub(r'(\\multicolumn\{\d+\})\{@\{\}(\w)@?\{?\}?\}', r'\1{\2}', body)
        body = body.replace(r'\caption{', r'\caption{Table ' + lab[key] + ': ', 1)
        # A second tabular in the same float becomes its own table without a
        # caption, so that pandoc does not repeat the caption.
        parts = body.split(r'\end{tabular}')
        if len(parts) > 2:
            head = parts[0] + r'\end{tabular}' + '\n\\end{table}\n'
            rest = [r'\begin{table}' + p[p.index(r'\begin{tabular}'):] + r'\end{tabular}' + '\n\\end{table}\n'
                    for p in parts[1:-1]]
            body = head + ''.join(rest)
        return body
    s = re.sub(r'\\begin\{table\}.*?\\end\{table\}', table, s, flags=re.S)

    def equation(m):
        body = m.group(1)
        key = re.search(r'\\label\{([^}]*)\}', body)
        if key:
            body = body.replace(key.group(0), '').strip() + r' \qquad(' + lab[key.group(1)] + ')'
        body = re.sub(r'\n\s*\n', '\n', body)
        return '\\begin{equation*}' + body + '\\end{equation*}'
    s = re.sub(r'\\begin\{equation\}(.*?)\\end\{equation\}', equation, s, flags=re.S)

    def algorithm(m):
        body = m.group(0)
        key = re.search(r'\\label\{(alg:[^}]*)\}', body).group(1)
        caption, lines = algorithm_block(body)
        algos.append((f'Algorithm {lab[key]}: {caption}', lines))
        return f'\n\nALGOBLOCK{len(algos) - 1}\n\n'
    s = re.sub(r'\\begin\{algorithm\}.*?\\end\{algorithm\}', algorithm, s, flags=re.S)
    s = re.sub(r'\\cmidrule(\([^)]*\))?\{[^}]*\}', '', s)
    return re.sub(r'\\paragraph\{([^}]*)\}', r'\\textbf{\1}', s)


def number_headings(chunk, n):
    sec = sub = 0
    out = []
    for line in chunk.split('\n'):
        m = re.match(r'\\(section|subsection)\{(.*)', line)
        if m:
            if m.group(1) == 'section':
                sec, sub = sec + 1, 0
                line = f'\\section{{{n}.{sec} ' + m.group(2)
            else:
                sub += 1
                line = f'\\subsection{{{n}.{sec}.{sub} ' + m.group(2)
        out.append(line)
    return '\n'.join(out)


def to_markdown(latex):
    # Pipe tables where possible: they render on GitHub, and pandoc can wrap
    # their cells. Tables with merged cells fall back to grid tables.
    fmt = 'markdown-raw_attribute-simple_tables-multiline_tables'
    p = subprocess.run(['pandoc', '-f', 'latex', '-t', fmt, '--wrap=none'],
                       input=latex, text=True, capture_output=True, check=True)
    return widen_pipe_tables(p.stdout)


def widen_pipe_tables(md):
    """Set the dashes under a pipe table header from the length of its cells.

    Pandoc reads the relative column widths of a long pipe table from the
    dashes under its header, so this keeps wide text columns wide and stops
    the LaTeX tables from running off the page.
    """
    lines = md.split('\n')
    i = 0
    while i < len(lines):
        if not lines[i].startswith('|'):
            i += 1
            continue
        j = i
        while j < len(lines) and lines[j].startswith('|'):
            j += 1
        rows = [[c.strip() for c in l.strip().strip('|').split('|')] for l in lines[i:j]]
        sep = next((k for k, r in enumerate(rows) if r and all(re.fullmatch(r':?-+:?', c) for c in r)), None)
        if sep is not None:
            body = [r for k, r in enumerate(rows) if k != sep]
            width = []
            for c in range(len(rows[sep])):
                col = [r[c] for r in body if c < len(r)]
                longest = max([3] + [len(x) for x in col])
                word = max([3] + [len(w) for x in col for w in x.split()])
                # Square root, so that a long text column does not squeeze a
                # short label column below the width of its longest word.
                width.append(max(word + 2, round(4 * longest ** 0.5)))
            cells = []
            for c, w in zip(rows[sep], width):
                cells.append((':' if c.startswith(':') else '') + '-' * w + (':' if c.endswith(':') and len(c) > 1 else ''))
            lines[i + sep] = '|' + '|'.join(cells) + '|'
        i = j
    return '\n'.join(lines)


def finish(md, algos):
    for i, (caption, lines) in enumerate(algos):
        caption = ' '.join(caption.replace('~', ' ').split())
        block = f'**{caption}**\n\n' + '\n'.join('| ' + l.replace('~', ' ') for l in lines)
        md = md.replace(f'ALGOBLOCK{i}', block)
    # Figures as markdown images, so that both the HTML and the LaTeX route keep them.
    md = re.sub(r'<figure id="([^"]*)"[^>]*>\s*<img src="([^"]*)"[^>]*/>\s*<figcaption>(.*?)</figcaption>\s*</figure>',
                lambda m: f'![{m.group(3)}]({m.group(2)}){{#{m.group(1)}}}', md, flags=re.S)
    # Display maths without environment wrappers, which MathML cannot read.
    md = md.replace('$$\\begin{equation*}', '$$').replace('\\end{equation*}$$', '$$')
    md = md.replace('\\begin{align}', '\\begin{aligned}').replace('\\end{align}', '\\end{aligned}')
    return md


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--aux', required=True)
    ap.add_argument('--tectonic')
    ap.add_argument('--redraw', action='store_true')
    a = ap.parse_args()
    tex = (REPORT / 'main.tex').read_text(encoding='utf-8')
    lab, bib = labels(a.aux), bib_numbers(tex)

    # Front matter: title, abstract and abbreviations.
    abstract = tex[tex.index(r'\chapter*{Abstract}') + len(r'\chapter*{Abstract}'):tex.index(r'{\singlespacing')]
    abstract = abstract.replace(r'\addcontentsline{toc}{chapter}{Abstract}', '')
    abbrev = tex[tex.index(r'\begin{tabular}{@{}ll@{}}'):tex.index(r'\end{tabular}', tex.index(r'\chapter*{List of Abbreviations}')) + len(r'\end{tabular}')]
    rows = [r.strip() for r in abbrev.split(r'\\') if '&' in r]
    rows = [r.replace(r'\begin{tabular}{@{}ll@{}}', '').strip() for r in rows]
    abbrev_md = '| Abbreviation | Meaning |\n|---|---|\n' + '\n'.join(
        '| ' + ' | '.join(to_markdown(c.strip()).strip() for c in r.split('&')) + ' |' for r in rows)
    front = ('# Label Noise in Just-In-Time Software Defect Prediction\n\n'
             'M.Tech thesis draft. Puneet Deshwani (2025MCS013), supervised by Dr. Santosh Singh Rathore, '
             'Department of Computer Science and Engineering, ABV-IIITM Gwalior.\n\n'
             'This draft is generated from the report in `MTP 2/report/` by `scripts/report_to_chapters.py`.\n\n'
             '## Abstract\n\n' + to_markdown(replace_refs(abstract, lab, bib)).strip() + '\n\n'
             '## Abbreviations\n\n' + abbrev_md + '\n')
    CHAPTERS.mkdir(exist_ok=True)
    for old in CHAPTERS.glob('0*.md'):
        old.unlink()
    (CHAPTERS / '00_front_matter.md').write_text(front, encoding='utf-8')

    # Chapters.
    start = tex.index(r'\chapter{Introduction}')
    end = tex.index('% ------------------------------------------------------------- references')
    body = tex[start:end]
    parts = re.split(r'(?=\\chapter\{)', body)
    parts = [p for p in parts if p.startswith(r'\chapter{')]
    if len(parts) != len(NAMES):
        raise ValueError(f'expected {len(NAMES)} chapters, found {len(parts)}')
    for n, (part, name) in enumerate(zip(parts, NAMES), 1):
        algos = []
        title, k = braced(part, len(r'\chapter'))
        chunk = f'\\chapter{{Chapter {n}: {title}}}' + part[k:]
        chunk = number_headings(chunk, n)
        chunk = preprocess(replace_refs(chunk, lab, bib), lab, a.tectonic, a.redraw, algos)
        md = finish(to_markdown(chunk), algos)
        md = re.sub(r'%\s*=+\s*\n', '', md)
        (CHAPTERS / f'{name}.md').write_text(md, encoding='utf-8')
        print('wrote', name)

    # References, appended to the last chapter.
    bibtex = tex[tex.index(r'\begin{thebibliography}'):tex.index(r'\end{thebibliography}')]
    items = re.split(r'\\bibitem\{[^}]*\}', bibtex)[1:]
    refs = '\n\n# References\n\n' + '\n\n'.join(
        f'[{i}] ' + to_markdown(item.strip()).strip().replace('\n', ' ') for i, item in enumerate(items, 1))
    with open(CHAPTERS / f'{NAMES[-1]}.md', 'a', encoding='utf-8') as f:
        f.write(refs + '\n')
    print('appended', len(items), 'references')


if __name__ == '__main__':
    main()
