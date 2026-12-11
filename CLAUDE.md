# Fires project

A personal project to detect wildfires from satellite imagery, inspired by Satellites On Fire (Argentina). The goal is something simple that works end to end, improved in each round. It doesn't need to be state of the art.

## Phases

1. **Research and planning.** Prompt: `prompts/phase1_research_prompt.md`. Output goes in `research/`.
2. **Implementation.** Built from `research/10_phase2_plan.md` (prompt still to be written).

## Status

- [x] Phase 1 prompt written
- [x] Phase 1 run: research, judge rounds, synthesis (finished 2026-12-11; 2 judge rounds, average 4.48; start with `research/00_executive_summary.md`)
- [ ] Setup checklist done (`research/09_setup_checklist.md`)
- [ ] Phase 2 prompt written
- [ ] MVP v1 working

Update this list when a step is finished.

## Constraints

- **Target region:** Argentina. Training region (decided in Phase 1): GOES-East imagery of southern South America, centred on Argentina, with VIIRS weak labels (`research/08_regional_context.md` §1.8).
- **Laptop:** Windows 11 Home, i5-8250U, 8 GB RAM, about 143 GB free disk.
  - The GPU (MX150, about 2 GB VRAM) can't train models. Training runs in the cloud (Colab or Kaggle).
  - Crop or chunk satellite data to stay within 8 GB of RAM.
- **Budget:** close to zero. Use free data and free tiers.
- **Time:** a few hours a week for now. Keep tasks small and finishable in one short session.
- **Experience:**
  - basic Python
  - basic ML (random forests and other classic models, no deep learning)
  - no experience with satellite data or GIS, but eager to learn

  Builds with heavy AI help. Explain things in plain language, and don't assume prior knowledge of satellite or GIS concepts.

## Conventions

- Language: Python (no R).
- Cite sources for factual claims about data, sensors and methods.
- Never commit API keys or credentials. Keep them in a `.env` file that is excluded from git.
