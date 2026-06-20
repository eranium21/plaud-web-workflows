Plaud is great at capture.

But after capture, recordings can turn into timestamp soup.

I built a small unofficial CLI for the missing power-user workflow: organizing your own Plaud recordings after they become notes, CRM follow-ups, or knowledge-base context.

Repo:
https://github.com/eranium21/plaud-web-workflows

What it does:

- batch rename recordings
- search recordings and notes
- inspect metadata
- manage folders/tags
- move recordings into folders
- print short-lived audio URLs
- download recording audio locally
- read recording stats

The practical loop:

Plaud records the meeting.

Your knowledge workflow creates the useful title.

`plaud-web` pushes that title back to Plaud so the cloud library stays searchable.

Example:

```bash
plaud-web batch-rename titles.json --dry-run
plaud-web search VDI
plaud-web move <recording_id> --folder-id <folder_id>
plaud-web export-audio <recording_id> --output-dir exports
```

This is intentionally conservative:

- own Plaud account only
- no permanent delete
- no token dumps
- no account-crossing behavior
- unofficial and unstable by nature

The upstream feature I would love to see in the official Plaud CLI:

```bash
plaud rename <recording_id> "New title"
plaud folders
plaud move <recording_id> --folder <folder_id>
```

Capture is only half the workflow.

Organization is where recordings become reusable knowledge.
