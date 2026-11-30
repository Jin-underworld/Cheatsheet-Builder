# cheatsheet-builder

An agent skill for building dense, print-ready A4 exam cheatsheets as PDFs:

- 3-column pages with a dark header bar for each topic
- `formula | meaning` rows with thin row lines
- hand-drawn circuit diagrams, graphs, K-maps and gate diagrams
- automatic font sizing: the largest size that still fits your page budget

You describe what goes on the sheet. The agent reads your notes, writes a short content script and builds the PDF with the included engine.

## What's in the folder

| File | Purpose |
|---|---|
| `SKILL.md` | The skill: instructions the agent follows (Claude format, with frontmatter) |
| `AGENTS.md` | The same instructions for other coding agents that read `AGENTS.md` |
| `framework.py` | The page engine: `Sheet`, `Page`, section tables, figure boxes, layouts, font fitting |
| `schem.py` | Schematic and graph toolkit (resistors, capacitors, op amps, diodes, BJTs, sources, axes…) |
| `example.py` | A minimal working sheet. Run `python example.py` to produce `example.pdf` |
| `requirements.txt` | Python dependency (`reportlab`) |

## Add it to Claude

### Claude apps (claude.ai, desktop, mobile)

1. In **Settings → Capabilities**, turn on **Code execution and file creation** (called **Create and edit files** in newer layouts). Skills need it. On Team and Enterprise plans, an owner has to enable skills for the organization.
2. Make a ZIP whose top level is the `cheatsheet-builder` folder itself, not the files loose at the root:
   ```bash
   # run from the folder that CONTAINS cheatsheet-builder/
   zip -r cheatsheet-builder.zip cheatsheet-builder -x "*/__pycache__/*" "*.pdf" "*.png"
   ```
   On Windows: right-click the `cheatsheet-builder` folder → **Send to → Compressed (zipped) folder**.
3. Go to **Customize → Skills**, upload the ZIP and make sure the skill's toggle is on.
4. The folder name must stay `cheatsheet-builder`, matching `name:` in `SKILL.md`.

Skills you upload to your Claude account also sync to Claude Code when you sign in with the same account. Run `/skills` to see them.

### Claude Code (local install)

Copy the folder into your skills directory:

```bash
# personal (all projects)
cp -r cheatsheet-builder ~/.claude/skills/
# or project-only
cp -r cheatsheet-builder <your-project>/.claude/skills/
```

### Other agents

Agents that read `AGENTS.md` (e.g. Codex-style tools) can use the folder directly. Put it in your workspace and point the agent at `cheatsheet-builder/AGENTS.md`.

## Use it

Ask in plain language and attach or point to your notes. For example:

> Make an A4 cheatsheet for Part 1 of my circuits module from the lecture PDFs in this folder. One side only. T1: formulas with short meanings. T3: step-by-step method only. T4: circuit plus formula. Skip T2.

> Add the AC motor formulas to the bottom half of my cheatsheet, same formatting.

> Add a worked K-map example and a NAND gate diagram next to the digital section.

Tips:

- Say how much paper each part gets (sides, half sides), and what each topic needs (formulas, method steps, circuit, graph, or nothing).
- Once you like the font size and layout, say so. The agent then keeps them fixed for later additions.
- Print at **100% / Actual size**, not "Fit to page".

## Run it yourself

```bash
pip install -r requirements.txt
python example.py          # -> example.pdf
```

Fonts: the engine uses DejaVu Sans Condensed (falling back to DejaVu Sans). On Linux, install `fonts-dejavu`. Otherwise, `pip install matplotlib` (bundles DejaVu Sans), or drop the four `DejaVuSansCondensed*.ttf` files into a `fonts/` folder next to `framework.py`.
