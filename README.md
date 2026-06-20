# Plaud Web Workflows

Unofficial Plaud Web workflow CLI for organizing your own Plaud recordings.

Plaud is excellent at capture. The official CLI is useful for listing and importing recordings, but power-user organization still mostly happens manually in Plaud Web. This project adds a small workflow layer for account-owned recordings: rename, batch rename, search, folders, metadata inspection, temporary audio URLs, and local audio export.

This is not an official Plaud project. It uses Plaud Web endpoints that may change without notice.

## Features

- Rename one recording.
- Batch rename from JSON or CSV.
- Search recordings and notes.
- Inspect file detail metadata.
- List, create, and rename folders/tags.
- Move recordings into folders or back to unfiled.
- Print short-lived audio URLs for export workflows.
- Download recording audio locally.
- Read recording statistics.
- List speaker labels when speaker cloud is enabled.

Destructive actions such as permanent delete are intentionally not implemented.

## Install

With `pipx`:

```bash
pipx install git+https://github.com/eranium21/plaud-web-workflows.git
```

From a checkout:

```bash
git clone https://github.com/eranium21/plaud-web-workflows.git
cd plaud-web-workflows
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -e .
```

Then:

```bash
plaud-web --help
```

## Quick Demo

```bash
$ plaud-web search VDI
ID        TITLE                                              TYPE  SCORE
--------  -------------------------------------------------  ----  -----
7f7f5009  2026-06-19 VDI/VDE Agentic AI Keynote              1     48.5
686efd78  2026-06-19 VDI/VDE Follow-Up - SharePoint Sandbox  1     48.3
acffa0a0  2026-06-12 VDI/VDE Anette Hilbert Follow-Up        1     48.3

$ plaud-web batch-rename titles.json --dry-run
would rename 12e6b44b -> 2026-06-19 Sprint Review
would rename 7f7f5009 -> 2026-06-19 Keynote

$ plaud-web folders
No rows.

$ plaud-web export-audio 12e6b44bf9c1a75aa477af19fed5cd82 --output-dir exports
saved exports/2026-06-19 Sprint Review.mp3 (18432912 bytes)
```

## Authentication

Create a local `.env`:

```bash
cp .env.example .env
```

Set:

```bash
PLAUD_WEB_TOKEN="bearer ..."
```

The token is your own Plaud Web session bearer token from a signed-in browser session. Keep it local. Do not commit it, paste it into issues, or share it.

## Usage

Rename one recording:

```bash
plaud-web rename 12e6b44bf9c1a75aa477af19fed5cd82 "2026-06-19 Sprint Review"
```

Batch rename with JSON:

```json
{
  "12e6b44bf9c1a75aa477af19fed5cd82": "2026-06-19 Sprint Review",
  "7f7f5009f1122b194e00162599578664": "2026-06-19 Keynote"
}
```

```bash
plaud-web batch-rename titles.json --dry-run
plaud-web batch-rename titles.json
```

Batch rename with CSV:

```csv
recording_id,title
12e6b44bf9c1a75aa477af19fed5cd82,2026-06-19 Sprint Review
```

Search:

```bash
plaud-web search VDI
plaud-web search "sprint review" --date-from 2026-06-01 --date-to 2026-06-30
plaud-web search VDI --json
```

Inspect metadata:

```bash
plaud-web detail 12e6b44bf9c1a75aa477af19fed5cd82
plaud-web stats
```

Folders:

```bash
plaud-web folders
plaud-web create-folder "Client Calls"
plaud-web rename-folder <folder_id> "Keynotes"
plaud-web move 12e6b44bf9c1a75aa477af19fed5cd82 --folder-id <folder_id>
plaud-web move 12e6b44bf9c1a75aa477af19fed5cd82 --unfiled
```

Temporary audio URL:

```bash
plaud-web audio-url 12e6b44bf9c1a75aa477af19fed5cd82
```

Download audio:

```bash
plaud-web export-audio 12e6b44bf9c1a75aa477af19fed5cd82 --output-dir exports
plaud-web export-audio 12e6b44bf9c1a75aa477af19fed5cd82 -o sprint-review.mp3 --force
plaud-web export-audio 12e6b44bf9c1a75aa477af19fed5cd82 --opus --output-dir exports
```

## Safety

This tool is designed for personal data portability and organization:

- Use only with your own Plaud account and recordings.
- Do not share tokens.
- Do not publish request dumps containing credentials or signed URLs.
- Treat the API as unstable.
- Expect commands to fail if Plaud changes Web internals.

## Useful Upstream Candidate

The cleanest upstream contribution to the official Plaud CLI would be:

```bash
plaud rename <recording_id> "New title"
plaud folders
plaud move <recording_id> --folder <folder_id>
```

This repository can serve as a reference implementation for those workflows.
