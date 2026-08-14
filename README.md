# DF AI Overseer

An auditable, non-training approach to autonomous Dwarf Fortress play.

The controller captures the visible Dwarf Fortress window, sends the screenshot and run ledger to an authenticated Codex CLI session, receives a schema-validated action batch, verifies that Dwarf Fortress is still the foreground target, executes the inputs, and records the result. Codex can search a project-specific Coppermind collection and, when needed, the current Dwarf Fortress Wiki.

No Gym environment, behavior cloning, local tensors, DFHack, save inspection, or hidden game-state access is used.

## Current status

- Codex CLI runtime: verified with the existing authenticated account.
- Coppermind: installed at `E:\VS Code Projects\coppermind`; this project selects a separate `dwarf-fortress-ai` collection.
- FFmpeg: installed and used for the visual audit recording.
- Dwarf Fortress: discovered and verified at D:\Steam\steamapps\common\Dwarf Fortress\Dwarf Fortress.exe; title and executable-identity guards pass.

## Setup

1. Install Dwarf Fortress for Windows.
2. Copy `config.example.toml` to `config.toml` and adjust `executable` if auto-discovery does not find it.
3. From PowerShell in this repository:

```powershell
py -m pip install -e .
py -m pytest
py -m dfai doctor
py -m dfai seed-wiki
```

The project uses Codex CLI account authentication by default, so a separate API key is not required.

## First safe checks

Dwarf Fortress must be foreground for captures and input. If you alt-tab, the bot pauses without capturing or sending input; it never steals focus back and resumes when the same verified game window is foreground again.

List matching windows:

```powershell
py -m dfai windows
```

Capture the configured game window without sending input:

```powershell
py -m dfai capture
```

Ask Codex for one decision but do not execute it:

```powershell
py -m dfai step
```

## Begin a live recorded run

Close or cover sensitive desktop content, place Dwarf Fortress where it will remain for the session, and run:

```powershell
py -m dfai run --live
```

Live input requires the explicit `--live` flag. Without it, the supervisor remains in dry-run mode. To stop safely, create an empty `STOP` file in the active run directory or press `Ctrl+C` in the supervisor terminal.

Each run is stored beneath `runs\<timestamp>\` with:

- `recording.mp4` — cropped visual recording of the game client.
- `audit.jsonl` — observations, decisions, actions, errors, and timestamps.
- `screens\` — numbered screenshots supplied to the model.
- `state.json` — compact persistent run ledger.

## Experimental success claim

The first experiment succeeds only if, from a normally generated world, the AI independently chooses a reasonable embark using the in-game site finder and sustains a functioning fortress without human control or reloads. The recording is the evidence; a poor site choice or preventable collapse is a valid failed run.

## Knowledge policy

The project-local Codex configuration permits live search only against:

- `dwarffortresswiki.org`
- `new.dwarffortresswiki.org`
- `bay12games.com`

Wiki material saved to Coppermind must be concise, operationally useful, version-aware, and include its source URL.
