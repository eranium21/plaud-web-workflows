"""Command-line interface for Plaud Web workflows."""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

from .client import DEFAULT_API_BASE, PlaudWebClient, PlaudWebError, require_ok


def load_dotenv(path: str | None) -> None:
    candidates: list[Path] = []
    if path:
        candidates.append(Path(path))
    else:
        candidates.extend([Path.cwd() / ".env", Path.home() / ".config" / "plaud-web-workflows" / ".env"])
    for candidate in candidates:
        if not candidate.exists():
            continue
        for raw in candidate.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def parse_date_ms(value: str | None, *, end_of_day: bool = False) -> int | None:
    if not value:
        return None
    parsed = dt.datetime.strptime(value, "%Y-%m-%d").replace(tzinfo=dt.timezone.utc)
    if end_of_day:
        parsed = parsed + dt.timedelta(days=1) - dt.timedelta(milliseconds=1)
    return int(parsed.timestamp() * 1000)


def print_json(value: Any) -> None:
    print(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True))


def print_table(rows: list[dict[str, Any]], columns: list[tuple[str, str]]) -> None:
    if not rows:
        print("No rows.")
        return
    widths = [max(len(label), *(len(str(row.get(key, ""))) for row in rows)) for key, label in columns]
    print("  ".join(label.ljust(widths[index]) for index, (_, label) in enumerate(columns)))
    print("  ".join("-" * width for width in widths))
    for row in rows:
        print("  ".join(str(row.get(key, "")).ljust(widths[index]) for index, (key, _) in enumerate(columns)))


def read_batch_mapping(path: Path) -> dict[str, str]:
    if path.suffix.lower() == ".json":
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise SystemExit("JSON mapping must be an object of {recording_id: title}.")
        return {str(key).strip(): str(value).strip() for key, value in data.items() if str(value).strip()}

    mapping: dict[str, str] = {}
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames or "recording_id" not in reader.fieldnames or "title" not in reader.fieldnames:
            raise SystemExit("CSV mapping must contain recording_id and title columns.")
        for row in reader:
            recording_id = (row.get("recording_id") or "").strip()
            title = (row.get("title") or "").strip()
            if recording_id and title:
                mapping[recording_id] = title
    return mapping


def safe_filename(value: str, fallback: str) -> str:
    name = value.strip() or fallback
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "-", name)
    name = re.sub(r"(?:\s*-\s*)+", " - ", name)
    name = re.sub(r"\s+", " ", name).strip(" .")
    return name.strip("- ")[:180] or fallback


def audio_extension_from_url(url: str, *, opus: bool) -> str:
    if opus:
        return ".opus"
    path = url.split("?", 1)[0].lower()
    match = re.search(r"\.([a-z0-9]{2,5})$", path)
    if match:
        return f".{match.group(1)}"
    return ".mp3"


def resolve_audio_output_path(
    *,
    recording_id: str,
    detail: dict[str, Any],
    url: str,
    output: Path | None,
    output_dir: Path | None,
    opus: bool,
) -> Path:
    extension = audio_extension_from_url(url, opus=opus)
    if output is not None:
        if output.exists() and output.is_dir():
            output_dir = output
        else:
            return output
    title = detail.get("data", {}).get("file_name") or detail.get("data", {}).get("filename") or recording_id
    filename = f"{safe_filename(str(title), recording_id[:8])}{extension}"
    return (output_dir or Path.cwd()) / filename


def command_rename(client: PlaudWebClient, args: argparse.Namespace) -> None:
    payload = client.patch(
        f"/file/{args.recording_id}",
        {"filename": args.title, "support_mul_summ": True},
    )
    require_ok(payload)
    print(f"renamed {args.recording_id[:8]} -> {args.title}")


def command_batch_rename(client: PlaudWebClient | None, args: argparse.Namespace) -> None:
    mapping = read_batch_mapping(args.mapping_file)
    if args.dry_run:
        for recording_id, title in sorted(mapping.items()):
            print(f"would rename {recording_id[:8]} -> {title}")
        return
    if client is None:
        raise PlaudWebError("Missing Plaud Web client.")
    for recording_id, title in sorted(mapping.items()):
        require_ok(
            client.patch(
                f"/file/{recording_id}",
                {"filename": title, "support_mul_summ": True},
            )
        )
        print(f"renamed {recording_id[:8]} -> {title}")


def command_detail(client: PlaudWebClient, args: argparse.Namespace) -> None:
    print_json(require_ok(client.get(f"/file/detail/{args.recording_id}")))


def command_stats(client: PlaudWebClient, args: argparse.Namespace) -> None:
    print_json(require_ok(client.get("/user/stat/file")))


def command_audio_url(client: PlaudWebClient, args: argparse.Namespace) -> None:
    suffix = "?is_opus=1" if args.opus else ""
    payload = require_ok(client.get(f"/file/temp-url/{args.recording_id}{suffix}"))
    url = payload.get("temp_url_opus") if args.opus else payload.get("temp_url")
    print(url if url else json.dumps(payload, ensure_ascii=False))


def command_export_audio(client: PlaudWebClient, args: argparse.Namespace) -> None:
    suffix = "?is_opus=1" if args.opus else ""
    url_payload = require_ok(client.get(f"/file/temp-url/{args.recording_id}{suffix}"))
    url = url_payload.get("temp_url_opus") if args.opus else url_payload.get("temp_url")
    if not url:
        raise PlaudWebError("Plaud did not return an audio URL for this recording.")
    detail = require_ok(client.get(f"/file/detail/{args.recording_id}"))
    output_path = resolve_audio_output_path(
        recording_id=args.recording_id,
        detail=detail,
        url=url,
        output=args.output,
        output_dir=args.output_dir,
        opus=args.opus,
    )
    if output_path.exists() and not args.force:
        raise PlaudWebError(f"{output_path} already exists. Pass --force to overwrite.")
    size = client.download_url(url, output_path)
    print(f"saved {output_path} ({size} bytes)")


def command_search(client: PlaudWebClient, args: argparse.Namespace) -> None:
    payload = require_ok(
        client.post(
            "/gsearch/v1/search",
            {
                "query": args.query,
                "date_from": parse_date_ms(args.date_from),
                "date_to": parse_date_ms(args.date_to, end_of_day=True),
                "from": args.source or "",
            },
        )
    )
    if args.json:
        print_json(payload)
        return
    rows = [
        {
            "id": item.get("id", "")[:8],
            "title": item.get("title", ""),
            "type": item.get("content_type", ""),
            "score": item.get("score", {}).get("score", ""),
        }
        for item in payload.get("data", {}).get("list", [])
    ]
    print_table(rows, [("id", "ID"), ("title", "TITLE"), ("type", "TYPE"), ("score", "SCORE")])


def command_folders(client: PlaudWebClient, args: argparse.Namespace) -> None:
    payload = require_ok(client.get("/filetag/"))
    if args.json:
        print_json(payload)
        return
    rows = [
        {
            "id": item.get("id", ""),
            "name": item.get("name", ""),
            "icon": item.get("icon", ""),
            "color": item.get("color", ""),
        }
        for item in payload.get("data_filetag_list", [])
    ]
    print_table(rows, [("id", "ID"), ("name", "NAME"), ("icon", "ICON"), ("color", "COLOR")])


def command_create_folder(client: PlaudWebClient, args: argparse.Namespace) -> None:
    body = {"name": args.name}
    if args.icon:
        body["icon"] = args.icon
    if args.color:
        body["color"] = args.color
    print_json(require_ok(client.post("/filetag/", body)))


def command_rename_folder(client: PlaudWebClient, args: argparse.Namespace) -> None:
    body = {"name": args.name}
    if args.icon:
        body["icon"] = args.icon
    if args.color:
        body["color"] = args.color
    print_json(require_ok(client.patch(f"/filetag/{args.folder_id}", body)))


def command_move(client: PlaudWebClient, args: argparse.Namespace) -> None:
    folder_id = "" if args.unfiled else args.folder_id
    if folder_id is None:
        raise SystemExit("Provide --folder-id or --unfiled.")
    payload = client.post("/file/update-tags", {"file_id_list": args.recording_id, "filetag_id": folder_id})
    print_json(require_ok(payload))


def command_speakers(client: PlaudWebClient, args: argparse.Namespace) -> None:
    payload = client.get("/speaker/list")
    if isinstance(payload, dict) and payload.get("status") == -2:
        print(payload.get("msg") or "speaker cloud is not enabled")
        return
    print_json(require_ok(payload))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Unofficial Plaud Web workflow CLI.")
    parser.add_argument("--dotenv", help="Optional dotenv path.")
    parser.add_argument("--api-base", default=os.environ.get("PLAUD_WEB_API_BASE", DEFAULT_API_BASE))
    sub = parser.add_subparsers(dest="command", required=True)

    rename = sub.add_parser("rename", help="Rename one cloud recording.")
    rename.add_argument("recording_id")
    rename.add_argument("title")
    rename.set_defaults(func=command_rename)

    batch = sub.add_parser("batch-rename", help="Rename recordings from JSON or CSV mapping.")
    batch.add_argument("mapping_file", type=Path)
    batch.add_argument("--dry-run", action="store_true")
    batch.set_defaults(func=command_batch_rename)

    detail = sub.add_parser("detail", help="Fetch file detail.")
    detail.add_argument("recording_id")
    detail.set_defaults(func=command_detail)

    stats = sub.add_parser("stats", help="Fetch recording statistics.")
    stats.set_defaults(func=command_stats)

    audio = sub.add_parser("audio-url", help="Print a temporary audio URL.")
    audio.add_argument("recording_id")
    audio.add_argument("--opus", action="store_true")
    audio.set_defaults(func=command_audio_url)

    export_audio = sub.add_parser("export-audio", help="Download recording audio to a local file.")
    export_audio.add_argument("recording_id")
    export_audio.add_argument("-o", "--output", type=Path, help="Output file path. If this is a directory, a safe title-based filename is used.")
    export_audio.add_argument("--output-dir", type=Path, help="Directory for a safe title-based filename.")
    export_audio.add_argument("--opus", action="store_true", help="Prefer OPUS audio when Plaud provides it.")
    export_audio.add_argument("--force", action="store_true", help="Overwrite an existing output file.")
    export_audio.set_defaults(func=command_export_audio)

    search = sub.add_parser("search", help="Search Plaud recordings and notes.")
    search.add_argument("query")
    search.add_argument("--date-from", help="YYYY-MM-DD UTC date lower bound.")
    search.add_argument("--date-to", help="YYYY-MM-DD UTC date upper bound.")
    search.add_argument("--source", help="Comma-separated Plaud source filter.")
    search.add_argument("--json", action="store_true")
    search.set_defaults(func=command_search)

    folders = sub.add_parser("folders", help="List Plaud folders/tags.")
    folders.add_argument("--json", action="store_true")
    folders.set_defaults(func=command_folders)

    create_folder = sub.add_parser("create-folder", help="Create a Plaud folder/tag.")
    create_folder.add_argument("name")
    create_folder.add_argument("--icon")
    create_folder.add_argument("--color")
    create_folder.set_defaults(func=command_create_folder)

    rename_folder = sub.add_parser("rename-folder", help="Rename a Plaud folder/tag.")
    rename_folder.add_argument("folder_id")
    rename_folder.add_argument("name")
    rename_folder.add_argument("--icon")
    rename_folder.add_argument("--color")
    rename_folder.set_defaults(func=command_rename_folder)

    move = sub.add_parser("move", help="Move recordings into a folder/tag or back to unfiled.")
    move.add_argument("recording_id", nargs="+")
    move.add_argument("--folder-id")
    move.add_argument("--unfiled", action="store_true")
    move.set_defaults(func=command_move)

    speakers = sub.add_parser("speakers", help="List cloud speaker labels if enabled.")
    speakers.set_defaults(func=command_speakers)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    load_dotenv(args.dotenv)
    try:
        if args.command == "batch-rename" and args.dry_run:
            args.func(None, args)
            return 0
        client = PlaudWebClient(os.environ.get("PLAUD_WEB_TOKEN", ""), api_base=args.api_base)
        args.func(client, args)
    except PlaudWebError as exc:
        print(f"Plaud Web request failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
