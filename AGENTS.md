# DF AI Overseer — Agent Operating Contract

This repository runs an auditable experiment: can an AI independently choose an embark site and sustain a Dwarf Fortress settlement while consulting the Dwarf Fortress Wiki through Coppermind?

## Non-negotiable experiment rules

- The AI owns every game decision from world/site selection onward. Human corrective input invalidates the run.
- Use only information visible through the normal game UI plus Dwarf Fortress Wiki knowledge retrieved through Coppermind or approved wiki domains.
- Do not use DFHack, memory inspection, save editing, hidden game-state APIs, cheats, or scripted build orders that bypass model judgment.
- A poor embark choice is a legitimate failure. Do not restart, reload, or silently repair it.
- Every model decision, screenshot, executed action, and error must be written to the run audit trail.
- Prefer the smallest reversible action batch. Re-observe after any action that changes screens or opens a menu.
- Never send input unless the foreground window is the configured Dwarf Fortress window.
- Never activate, foreground, or reclaim the game window automatically. If focus is lost, pause without capture/input and resume only after the user foregrounds the same verified game process.
- Stop immediately when the run directory contains a `STOP` file.

## Coppermind protocol

At the start of a decision, search Coppermind for relevant operational knowledge. If required knowledge is absent, search only the approved Dwarf Fortress Wiki domains, save a concise source-attributed operational summary to Coppermind, and then apply it. Do not treat remembered model lore as authoritative when the wiki can resolve the question.

Save durable lessons, UI discoveries, and corrected misconceptions. Do not save transient fortress state as wiki knowledge; transient state belongs in the run ledger.

## Interaction discipline

- Coordinates are normalized to the captured game client: `(0,0)` is its top-left and `(1,1)` its bottom-right.
- Click the center of a visible target and describe that target in the decision.
- Do not guess through uncertain dialogs. Inspect, query knowledge if needed, then act.
- Keep the game paused while planning whenever the UI permits it.
- Never dismiss warnings without reading them.

## Verification

Run `py -m pytest` after code changes. Run `py -m dfai doctor` before a live session. A live session must be visibly recorded and must begin with `py -m dfai run --live`.
