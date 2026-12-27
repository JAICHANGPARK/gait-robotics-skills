# Contributing to Gait Robotics Full-Stack Suite

Thank you for helping improve open-source engineering skills for clinical gait-rehabilitation and lightweight assistive robotics!

## Core Engineering Rules

1. **Zero External Core Dependencies (`uv`-Managed)**
   - Run all Python scripts and tests via **`uv run python`** (anchored to root `.python-version` `3.12` and `pyproject.toml`, `[tool.uv] package = false`).
   - Core Python scripts under `skills/*/scripts/` must use **Python 3 standard library only** (`dependencies = []`). Optional stacks (`mujoco`, `build123d`, `scikit-rf`) live under `[project.optional-dependencies]` (`uv run --extra sim|cad|rf python ...`).
   - TypeScript scripts must use **Bun built-ins only**.
2. **SI Units & REP-103 Coordinate Convention**
   - Use SI units (`m`, `kg`, `s`, `rad`, `Nm`, `A`, `V`, `W`) internally; convert degrees only at UI/display boundaries.
   - Follow right-handed **REP-103 Z-up** (`+X` forward, `+Y` left, `+Z` up) with explicit hanging `-Z` leg joint signs.
3. **Verified Evidence Only**
   - Cite only verified peer-reviewed papers, textbooks, and international standards (IEC, ISO, IPC). **Never fabricate DOIs or PMIDs.**
4. **Safety Invariants (`rules/AGENTS.md`)**
   - Keep all control, PCB, battery, harness, and E-Stop safety envelopes intact (`IEC 80601-2-78`, `IEC 60601-1`, `IEC 62133-2`, `IPC-2221`, `ISO 13482`, `ISO 14971`).
   - Preserve the research/prototyping disclaimer in new skills and docs.
5. **No Secrets or Local Paths**
   - Never commit API keys, tokens, OS junk (`.DS_Store`, `__pycache__`), or machine-specific absolute paths.

## Local Verification Before Opening a PR

```bash
# 1. Byte-compile all Python files via uv
uv run python -m compileall -q skills

# 2. Run all 26 skill unit-test suites (470 tests)
for d in skills/*/scripts; do
  uv run python -m unittest discover -s "$d" -p "test_*.py" -v
done

# 3. Run the TypeScript bridge test
bun run skills/gait-robotics-algorithms/scripts/gait_control_bridge.ts --test
```

## Pull Request Checklist

- [ ] Every new or updated script has unit tests and runs cleanly via `uv run python` with zero external core dependencies.
- [ ] All Markdown relative links resolve to existing files.
- [ ] Version numbers and skill counts match across `pyproject.toml`, `plugin.json`, `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`, `.codex-plugin/plugin.json`, `README.md`, `README.ko.md`, `README.ja.md`, `README.zh.md`, and `docs/SKILLS-SPECIFICATION.md`.
- [ ] CI workflow (`.github/workflows/ci.yml`) passes.
