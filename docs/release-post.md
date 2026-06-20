# Draft Release Post

Plaud is great at capture, but the workflow after capture can get messy fast.

After a few weeks of using Plaud recordings as input for meeting notes, CRM follow-ups, and Obsidian synthesis, I kept hitting the same friction: the cloud list stayed full of timestamp titles even after the recordings had meaningful names locally.

So I built a small unofficial workflow CLI for Plaud Web:

- batch rename recordings after transcription/synthesis
- search recordings and notes
- inspect metadata
- manage folders/tags
- move recordings into folders
- print short-lived audio URLs for export workflows
- download recording audio locally
- read recording statistics

The point is not to bypass Plaud. It is to make Plaud fit into a knowledge-work stack where recordings become durable context rather than forgotten audio files.

Repo: https://github.com/eranium21/plaud-web-workflows

Install:

```bash
pipx install git+https://github.com/eranium21/plaud-web-workflows.git
```

It is intentionally conservative: no permanent delete, no token dumps, no account-crossing behavior. Use it only with your own Plaud account and recordings.

The upstream feature I would love to see in the official Plaud CLI is simple:

```bash
plaud rename <recording_id> "New title"
plaud folders
plaud move <recording_id> --folder <folder_id>
```

Capture is only half the workflow. Organization is where recordings become reusable knowledge.
