# DF AI Overseer

An experimental, auditable controller that lets a multimodal Codex model play the Windows/Steam version of Dwarf Fortress through the normal visible interface.

The supervisor captures the Dwarf Fortress window, sends the screenshot and a compact run ledger to Codex, validates the returned action batch against a JSON schema, checks that the same game window is still foreground, executes the input, and records the result. The overseer can consult a project-specific [Coppermind](https://github.com/WintersRain/coppermind) knowledge collection seeded from approved Dwarf Fortress Wiki sources.

This is deliberately not a Gym environment. It uses no behavior cloning, local model training, DFHack, memory inspection, save editing, or hidden game-state API.

## Project status

This is an early Windows-only research prototype, not a finished Dwarf Fortress bot. The first recorded experiment successfully generated a world and autonomously evaluated embark regions, but it was stopped before establishing and sustaining a fortress. Run recordings, screenshots, and audit ledgers are local artifacts and are intentionally excluded from Git.

The default decision profile is `gpt-5.6-luna` with low reasoning effort. Both values can be changed in `config.toml` to match the models available to your Codex account.

## Requirements

- Windows 10 or 11
- Dwarf Fortress from Steam
- Python 3.12 or newer (`py` launcher available)
- An installed and authenticated [Codex CLI](https://developers.openai.com/codex/cli)
- [FFmpeg](https://ffmpeg.org/) available on `PATH`
- [uv](https://docs.astral.sh/uv/) and a local [Coppermind](https://github.com/WintersRain/coppermind) checkout

## Setup

Clone Coppermind beside this repository:

```powershell
git clone https://github.com/WintersRain/coppermind.git ..\coppermind
```

If Coppermind lives elsewhere, set its path for the current PowerShell session:

```powershell
$env:COPPERMIND_HOME = 'D:\path\to\coppermind'
```

Then initialize the overseer:

```powershell
Copy-Item .\config.example.toml .\config.toml
.\scripts\setup.ps1
```

`config.toml` is ignored by Git. Leave `game.executable` blank to scan common Steam locations on mounted drives, or set the full path to `Dwarf Fortress.exe`.

Seed the project-specific knowledge collection before the first run:

```powershell
py -m dfai seed-wiki
```

## Safe checks

Dwarf Fortress must remain foreground for capture and input. If focus moves elsewhere, the supervisor pauses and never steals focus back.

```powershell
py -m dfai windows   # List candidate windows
py -m dfai capture   # Capture without sending input
py -m dfai step      # Request one decision without executing it
```

## Live recorded run

Start Dwarf Fortress, keep its window visible, and run:

```powershell
.\scripts\launch.ps1
```

The explicit `--live` flag inside that script authorizes game input. Without it, the supervisor is dry-run only. To stop safely, press `Ctrl+C` in the supervisor terminal or create an empty `STOP` file in the active run directory.

Each `runs\<timestamp>\` directory contains:

- `recording.mp4`: visual evidence captured from the game window
- `audit.jsonl`: timestamped observations, decisions, inputs, and errors
- `screens\`: the numbered screenshots supplied to the model
- `state.json`: the compact resumable run ledger

Run directories can be large and may contain information visible inside the captured game window. They are ignored by Git.

## Experimental rules

The success claim is intentionally strict: from a normally generated world, the AI must independently choose a reasonable embark using the in-game finder and sustain a functioning fortress without human decisions or reloads. A bad site choice or preventable collapse is a valid failed run.

The complete operating contract is in [`AGENTS.md`](AGENTS.md). In particular:

- only the visible game UI and approved wiki knowledge may inform decisions;
- every observation, decision, and action must be audited;
- the controller must not use DFHack, game memory, hidden APIs, or save manipulation;
- the game window is never automatically foregrounded.

## Knowledge policy

Wiki searches are restricted to:

- `dwarffortresswiki.org`
- `new.dwarffortresswiki.org`
- `bay12games.com`

Operational summaries saved to Coppermind should be concise, source-attributed, and version-aware.
