#!/usr/bin/env python3
"""vault-pulse: A health monitor for your Obsidian vault."""

import argparse
import dataclasses
import json
import math
import os
import re
import shutil
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

VERSION = "0.1.0"

SKIP_DIRS = {
    ".obsidian", ".trash", ".smart-env", ".cursor", ".claude",
    ".planning", ".DS_Store", ".git", "node_modules",
}
EXCALIDRAW_SUFFIX = ".excalidraw.md"
DEFAULT_STALE_DAYS = 90

RE_FRONTMATTER = re.compile(r"\A---\n(.*?)\n---", re.DOTALL)
RE_CODE_BLOCK = re.compile(r"```.*?```", re.DOTALL)
RE_INLINE_CODE = re.compile(r"`[^`]+`")
RE_WIKILINK = re.compile(r"(!?)\[\[([^\]]+?)\]\]")
RE_MALFORMED_EMBED = re.compile(r"!\[\[\[([^\]]+)\]\]")
RE_MD_LINK = re.compile(r"\[([^\]]*)\]\(([^)]+)\)")
RE_INLINE_TAG = re.compile(r"(?:^|(?<=\s))#([a-zA-Z][a-zA-Z0-9_/-]+)", re.MULTILINE)
RE_HEX_COLOR = re.compile(r"^[0-9a-fA-F]{3,8}$")
RE_TAG_LIST_ITEM = re.compile(r"^\s+-\s+(.+)", re.MULTILINE)
RE_TAG_INLINE_LIST = re.compile(r"^tags:\s*\[([^\]]*)\]", re.MULTILINE)


@dataclass
class BrokenLink:
    source: str
    target: str
    line: int
    link_type: str


@dataclass
class VaultReport:
    vault_path: str = ""
    scan_timestamp: str = ""
    total_notes: int = 0
    total_links: int = 0
    orphan_notes: list[str] = field(default_factory=list)
    orphan_count: int = 0
    broken_links: list[dict] = field(default_factory=list)
    broken_link_count: int = 0
    stale_notes: list[str] = field(default_factory=list)
    stale_count: int = 0
    stale_days_threshold: int = DEFAULT_STALE_DAYS
    tag_counts: dict[str, int] = field(default_factory=dict)
    unique_tag_count: int = 0
    tag_entropy: float = 0.0
    tag_entropy_normalized: float = 0.0
    score_orphan: float = 0.0
    score_broken_links: float = 0.0
    score_stale: float = 0.0
    score_tag_health: float = 0.0
    health_score: float = 0.0
    ai_suggestions: list[str] | None = None
    excalidraw_count: int = 0
    empty_note_count: int = 0
    files_with_frontmatter: int = 0
    scan_duration_seconds: float = 0.0


def build_note_index(vault_path: Path):
    stem_to_paths: dict[str, list[Path]] = {}
    all_files: set[Path] = set()
    note_paths: list[Path] = []
    excalidraw_paths: list[Path] = []

    for dirpath, dirnames, filenames in os.walk(vault_path, topdown=True):
        dirnames[:] = [
            d for d in dirnames
            if d not in SKIP_DIRS and not d.startswith(".")
        ]
        for fname in filenames:
            fpath = Path(dirpath) / fname
            all_files.add(fpath)
            if fname.lower().endswith(".md"):
                if fname.lower().endswith(EXCALIDRAW_SUFFIX):
                    excalidraw_paths.append(fpath)
                else:
                    note_paths.append(fpath)
                stem = fpath.stem.lower()
                stem_to_paths.setdefault(stem, []).append(fpath)

    return stem_to_paths, all_files, note_paths, excalidraw_paths


def parse_frontmatter(content: str) -> dict | None:
    m = RE_FRONTMATTER.match(content)
    if not m:
        return None
    block = m.group(1)
    result: dict = {"_raw": block}

    tags: list[str] = []
    inline_match = RE_TAG_INLINE_LIST.search(block)
    if inline_match:
        raw_tags = inline_match.group(1)
        for t in raw_tags.split(","):
            t = t.strip().strip("'\"").lstrip("#").strip()
            if t:
                tags.append(t.lower())
    else:
        in_tags = False
        for line in block.split("\n"):
            stripped = line.strip()
            if stripped.startswith("tags:"):
                in_tags = True
                after = stripped[5:].strip()
                if after and after != "[]":
                    for t in after.split(","):
                        t = t.strip().strip("'\"").lstrip("#").strip()
                        if t:
                            tags.append(t.lower())
                continue
            if in_tags:
                item_match = RE_TAG_LIST_ITEM.match(line)
                if item_match:
                    t = item_match.group(1).strip().strip("'\"").lstrip("#").strip()
                    if t:
                        tags.append(t.lower())
                elif stripped and not stripped.startswith("-"):
                    in_tags = False

    result["tags"] = tags
    return result


def strip_code_blocks(content: str) -> str:
    content = RE_CODE_BLOCK.sub("", content)
    content = RE_INLINE_CODE.sub("", content)
    return content


def get_body(content: str) -> str:
    m = RE_FRONTMATTER.match(content)
    if m:
        return content[m.end():]
    return content


def extract_tags(content: str, frontmatter: dict | None) -> list[str]:
    tags: list[str] = []
    if frontmatter and frontmatter.get("tags"):
        tags.extend(frontmatter["tags"])

    body = get_body(content)
    body = strip_code_blocks(body)
    for m in RE_INLINE_TAG.finditer(body):
        tag = m.group(1)
        if RE_HEX_COLOR.match(tag):
            continue
        tags.append(tag.lower())

    return tags


def extract_links(content: str) -> list[dict]:
    body = get_body(content)
    body_clean = strip_code_blocks(body)
    links: list[dict] = []

    body_lines = body.split("\n")
    clean_lines = body_clean.split("\n")

    line_offset = 0
    fm = RE_FRONTMATTER.match(content)
    if fm:
        line_offset = content[:fm.end()].count("\n")

    clean_full = body_clean

    for m in RE_MALFORMED_EMBED.finditer(clean_full):
        target = m.group(1).strip()
        pos = m.start()
        line_num = clean_full[:pos].count("\n") + 1 + line_offset
        links.append({
            "type": "malformed_embed",
            "target": target,
            "line": line_num,
        })

    for m in RE_WIKILINK.finditer(clean_full):
        is_embed = m.group(1) == "!"
        raw_target = m.group(2).strip()
        pos = m.start()
        line_num = clean_full[:pos].count("\n") + 1 + line_offset
        target = raw_target.split("|")[0].split("#")[0].strip()
        links.append({
            "type": "embed" if is_embed else "wikilink",
            "target": target,
            "line": line_num,
        })

    for m in RE_MD_LINK.finditer(clean_full):
        path = m.group(2).strip()
        if path.startswith(("http://", "https://", "mailto:", "#", "data:")):
            continue
        pos = m.start()
        line_num = clean_full[:pos].count("\n") + 1 + line_offset
        target = path.split("#")[0].strip()
        if target:
            links.append({
                "type": "markdown",
                "target": target,
                "line": line_num,
            })

    return links


def build_file_lookup(all_files: set[Path]) -> dict[str, set[Path]]:
    lookup: dict[str, set[Path]] = {}
    for f in all_files:
        lookup.setdefault(f.name.lower(), set()).add(f)
    return lookup


def resolve_link(
    target: str,
    source_path: Path,
    vault_path: Path,
    stem_to_paths: dict[str, list[Path]],
    all_files: set[Path],
    file_name_lookup: dict[str, set[Path]],
) -> bool:
    if not target or not target.strip():
        return False

    target = target.strip()

    _, ext = os.path.splitext(target)
    if ext:
        candidate = vault_path / target
        if candidate in all_files:
            return True
        target_name = Path(target).name.lower()
        return target_name in file_name_lookup

    stem = target.lower()
    if "/" in stem:
        stem = Path(target).stem.lower()

    return stem in stem_to_paths


def detect_orphans(
    note_paths: list[Path],
    vault_path: Path,
    all_links_by_file: dict[Path, list[dict]],
) -> list[Path]:
    linked_stems: set[str] = set()
    for links in all_links_by_file.values():
        for link in links:
            target = link["target"]
            if not target:
                continue
            stem = target.split("|")[0].split("#")[0].strip()
            _, ext = os.path.splitext(stem)
            if not ext:
                linked_stems.add(stem.lower())
            else:
                linked_stems.add(Path(stem).stem.lower())

    orphans = []
    for note in note_paths:
        stem = note.stem.lower()
        if stem not in linked_stems:
            orphans.append(note)

    return orphans


def calculate_tag_entropy(tag_counts: dict[str, int]) -> tuple[float, float]:
    total = sum(tag_counts.values())
    n_tags = len(tag_counts)
    if total == 0 or n_tags <= 1:
        return (0.0, 0.0)
    entropy = -sum((c / total) * math.log2(c / total) for c in tag_counts.values())
    max_entropy = math.log2(n_tags)
    normalized = entropy / max_entropy if max_entropy > 0 else 0.0
    return (entropy, normalized)


def calculate_health_score(report: VaultReport) -> None:
    tn = report.total_notes
    tl = report.total_links

    report.score_orphan = 25 * (1 - report.orphan_count / tn) if tn > 0 else 25.0
    report.score_broken_links = 25 * (1 - report.broken_link_count / tl) if tl > 0 else 25.0
    report.score_stale = 25 * (1 - report.stale_count / tn) if tn > 0 else 25.0

    if report.unique_tag_count > 1:
        report.score_tag_health = 25 * (1 - report.tag_entropy_normalized)
    else:
        report.score_tag_health = 25.0

    report.health_score = round(
        report.score_orphan + report.score_broken_links +
        report.score_stale + report.score_tag_health,
        1,
    )


def scan_vault(vault_path: Path, stale_days: int) -> VaultReport:
    t0 = time.time()
    report = VaultReport(
        vault_path=str(vault_path),
        scan_timestamp=time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        stale_days_threshold=stale_days,
    )

    stem_to_paths, all_files, note_paths, excalidraw_paths = build_note_index(vault_path)
    report.excalidraw_count = len(excalidraw_paths)
    report.total_notes = len(note_paths)

    if report.total_notes == 0:
        report.scan_duration_seconds = round(time.time() - t0, 2)
        calculate_health_score(report)
        return report

    stale_threshold = time.time() - (stale_days * 86400)
    all_tags: dict[str, int] = {}
    all_links_by_file: dict[Path, list[dict]] = {}
    total_links = 0

    for note in note_paths:
        try:
            content = note.read_text(errors="replace")
        except (OSError, PermissionError):
            continue

        if not content.strip():
            report.empty_note_count += 1
            all_links_by_file[note] = []
            continue

        if "\x00" in content[:1024]:
            all_links_by_file[note] = []
            continue

        fm = parse_frontmatter(content)
        if fm:
            report.files_with_frontmatter += 1

        tags = extract_tags(content, fm)
        for tag in tags:
            all_tags[tag] = all_tags.get(tag, 0) + 1

        links = extract_links(content)
        all_links_by_file[note] = links
        total_links += len(links)

        try:
            mtime = note.stat().st_mtime
        except OSError:
            mtime = time.time()
        if mtime < stale_threshold:
            rel = str(note.relative_to(vault_path))
            report.stale_notes.append(rel)

    report.total_links = total_links
    report.stale_count = len(report.stale_notes)
    report.tag_counts = dict(sorted(all_tags.items(), key=lambda x: -x[1]))
    report.unique_tag_count = len(all_tags)
    report.tag_entropy, report.tag_entropy_normalized = calculate_tag_entropy(all_tags)

    file_name_lookup = build_file_lookup(all_files)
    broken: list[dict] = []
    for note, links in all_links_by_file.items():
        for link in links:
            target = link["target"]
            if link["type"] == "malformed_embed":
                broken.append({
                    "source": str(note.relative_to(vault_path)),
                    "target": target,
                    "line": link["line"],
                    "type": "malformed_embed",
                })
                continue
            if not resolve_link(target, note, vault_path, stem_to_paths, all_files, file_name_lookup):
                broken.append({
                    "source": str(note.relative_to(vault_path)),
                    "target": target,
                    "line": link["line"],
                    "type": link["type"],
                })

    report.broken_links = broken
    report.broken_link_count = len(broken)

    orphans = detect_orphans(note_paths, vault_path, all_links_by_file)
    report.orphan_notes = sorted(
        str(o.relative_to(vault_path)) for o in orphans
    )
    report.orphan_count = len(orphans)

    calculate_health_score(report)
    report.scan_duration_seconds = round(time.time() - t0, 2)
    return report


def get_ai_suggestions(report: VaultReport, model: str) -> list[str] | None:
    try:
        import anthropic
    except ImportError:
        print(
            "  Note: Install anthropic SDK for AI suggestions: pip install anthropic",
            file=sys.stderr,
        )
        return None

    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print(
            "  Note: Set ANTHROPIC_API_KEY environment variable for AI suggestions",
            file=sys.stderr,
        )
        return None

    top_orphans = report.orphan_notes[:15]
    top_broken = [
        f"{b['source']} -> {b['target']} (line {b['line']})"
        for b in report.broken_links[:10]
    ]
    top_tags = list(report.tag_counts.items())[:15]
    single_use_tags = [t for t, c in report.tag_counts.items() if c == 1][:10]

    prompt = f"""You are a personal knowledge management expert analyzing an Obsidian vault health report.
Given these vault metrics, provide exactly 5 prioritized, actionable suggestions.
Each suggestion should be specific and achievable in under 15 minutes.

Vault Health Score: {report.health_score}/100
Total Notes: {report.total_notes}
Orphaned Notes: {report.orphan_count} — examples: {', '.join(top_orphans[:5])}
Broken Links: {report.broken_link_count} — examples: {'; '.join(top_broken[:5])}
Stale Notes (>{report.stale_days_threshold} days): {report.stale_count} of {report.total_notes}
Unique Tags: {report.unique_tag_count}
Tag Entropy (normalized): {report.tag_entropy_normalized:.2f}
Top Tags by usage: {', '.join(f'{t}({c})' for t,c in top_tags)}
Single-use tags: {', '.join(single_use_tags)}

Respond with exactly 5 numbered suggestions. Be specific about which files or tags to act on. Focus on highest-impact changes first."""

    try:
        client = anthropic.Anthropic()
        response = client.messages.create(
            model=model,
            max_tokens=1024,
            messages=[{"role": "user", "content": prompt}],
        )
        text = response.content[0].text
        suggestions = []
        for line in text.strip().split("\n"):
            line = line.strip()
            if line and (line[0].isdigit() or line.startswith("-")):
                cleaned = re.sub(r"^\d+[\.\)]\s*", "", line).strip()
                if cleaned:
                    suggestions.append(cleaned)
        return suggestions if suggestions else [text]
    except Exception as e:
        print(f"  Note: AI suggestions unavailable: {e}", file=sys.stderr)
        return None


def score_label(score: float) -> str:
    if score >= 80:
        return "GREAT"
    elif score >= 60:
        return "FAIR"
    elif score >= 40:
        return "NEEDS WORK"
    else:
        return "POOR"


def score_color(score: float, is_tty: bool) -> tuple[str, str]:
    if not is_tty:
        return ("", "")
    if score >= 80:
        return ("\033[32m", "\033[0m")
    elif score >= 60:
        return ("\033[33m", "\033[0m")
    else:
        return ("\033[31m", "\033[0m")


def progress_bar(score: float, width: int = 20) -> str:
    filled = int(score / 100 * width)
    return "█" * filled + "░" * (width - filled)


def format_terminal_output(report: VaultReport, verbose: bool = False) -> str:
    is_tty = sys.stdout.isatty()
    c_on, c_off = score_color(report.health_score, is_tty)
    dim = "\033[2m" if is_tty else ""
    bold = "\033[1m" if is_tty else ""
    reset = "\033[0m" if is_tty else ""

    vault_display = report.vault_path
    home = str(Path.home())
    if vault_display.startswith(home):
        vault_display = "~" + vault_display[len(home):]

    lines = []
    w = min(shutil.get_terminal_size().columns, 60)
    border = "═" * w

    lines.append(f"╔{border}╗")
    title = f"vault-pulse v{VERSION}"
    lines.append(f"║{title:^{w}}║")
    lines.append(f"╠{border}╣")
    lines.append("")
    lines.append(f"  Vault:  {vault_display}")
    lines.append(f"  Notes:  {report.total_notes}  │  Scanned in {report.scan_duration_seconds}s")
    if report.excalidraw_count:
        lines.append(f"  Excalidraw: {report.excalidraw_count} (excluded from analysis)")
    lines.append("")

    label = score_label(report.health_score)
    bar = progress_bar(report.health_score)
    lines.append(f"  ┌{'─' * (w - 4)}┐")
    lines.append(f"  │  {bold}HEALTH SCORE:  {c_on}{report.health_score:.0f} / 100{c_off}{reset}  {label:>12}  │")
    lines.append(f"  │  {c_on}{bar}{c_off}  │")
    lines.append(f"  └{'─' * (w - 4)}┘")
    lines.append("")

    lines.append("  BREAKDOWN")
    lines.append(f"  {'─' * (w - 2)}")
    lines.append(f"  Orphans        {report.score_orphan:5.1f} / 25   ({report.orphan_count} orphaned notes)")
    lines.append(f"  Broken Links   {report.score_broken_links:5.1f} / 25   ({report.broken_link_count} broken links)")
    lines.append(f"  Freshness      {report.score_stale:5.1f} / 25   ({report.stale_count} stale >{report.stale_days_threshold} days)")
    lines.append(f"  Tag Health     {report.score_tag_health:5.1f} / 25   ({report.unique_tag_count} tags, entropy {report.tag_entropy_normalized:.2f})")
    lines.append("")

    max_items = None if verbose else 10

    if report.orphan_notes:
        lines.append(f"  TOP ORPHANS{' (all)' if verbose else ''}")
        lines.append(f"  {'─' * (w - 2)}")
        show = report.orphan_notes[:max_items] if max_items else report.orphan_notes
        for i, o in enumerate(show, 1):
            lines.append(f"  {dim}{i:3}.{reset} {o}")
        if max_items and report.orphan_count > max_items:
            lines.append(f"  {dim}  ... and {report.orphan_count - max_items} more (use --verbose){reset}")
        lines.append("")

    if report.broken_links:
        lines.append(f"  BROKEN LINKS{' (all)' if verbose else ''}")
        lines.append(f"  {'─' * (w - 2)}")
        show = report.broken_links[:max_items] if max_items else report.broken_links
        for i, b in enumerate(show, 1):
            lines.append(f"  {dim}{i:3}.{reset} {b['source']} → [[{b['target']}]]  (line {b['line']})")
        if max_items and report.broken_link_count > max_items:
            lines.append(f"  {dim}  ... and {report.broken_link_count - max_items} more (use --verbose){reset}")
        lines.append("")

    if report.stale_notes:
        stale_show = sorted(report.stale_notes)[:5] if not verbose else sorted(report.stale_notes)
        lines.append(f"  STALE NOTES ({report.stale_count} total)")
        lines.append(f"  {'─' * (w - 2)}")
        for i, s in enumerate(stale_show, 1):
            lines.append(f"  {dim}{i:3}.{reset} {s}")
        if not verbose and report.stale_count > 5:
            lines.append(f"  {dim}  ... and {report.stale_count - 5} more (use --verbose){reset}")
        lines.append("")

    if report.tag_counts:
        lines.append("  TOP TAGS")
        lines.append(f"  {'─' * (w - 2)}")
        top = list(report.tag_counts.items())[:10]
        for tag, count in top:
            bar_len = min(int(count / max(1, top[0][1]) * 15), 15)
            lines.append(f"  {tag:<30} {'▓' * bar_len} {count}")
        single = sum(1 for c in report.tag_counts.values() if c == 1)
        if single:
            lines.append(f"  {dim}  {single} single-use tags{reset}")
        lines.append("")

    if report.ai_suggestions:
        lines.append("  AI SUGGESTIONS (Claude)")
        lines.append(f"  {'─' * (w - 2)}")
        for i, s in enumerate(report.ai_suggestions, 1):
            wrapped = s[:w - 6]
            lines.append(f"  {bold}{i}.{reset} {wrapped}")
        lines.append("")

    lines.append(f"╚{border}╝")
    return "\n".join(lines)


def format_json_output(report: VaultReport) -> str:
    d = dataclasses.asdict(report)
    return json.dumps(d, indent=2, ensure_ascii=False)


def main():
    parser = argparse.ArgumentParser(
        prog="vault-pulse",
        description="Scan an Obsidian vault and produce a 0-100 health score.",
    )
    parser.add_argument("vault_path", type=Path, help="Path to Obsidian vault root")
    parser.add_argument("--json", action="store_true", help="Output JSON instead of terminal summary")
    parser.add_argument("--stale-days", type=int, default=DEFAULT_STALE_DAYS, help="Days before a note is considered stale (default: 90)")
    parser.add_argument("--ai", action="store_true", help="Enable Claude AI suggestions (requires ANTHROPIC_API_KEY)")
    parser.add_argument("--model", default="claude-sonnet-4-20250514", help="Claude model for AI suggestions")
    parser.add_argument("--verbose", action="store_true", help="Show full lists of issues")
    parser.add_argument("--version", action="version", version=f"%(prog)s {VERSION}")
    args = parser.parse_args()

    vault = args.vault_path.expanduser().resolve()
    if not vault.is_dir():
        sys.exit(f"Error: {vault} is not a directory")

    obsidian_dir = vault / ".obsidian"
    if not obsidian_dir.is_dir():
        print(f"Warning: {vault} does not appear to be an Obsidian vault (no .obsidian/ directory)", file=sys.stderr)

    report = scan_vault(vault, args.stale_days)

    if args.ai:
        report.ai_suggestions = get_ai_suggestions(report, args.model)

    if args.json:
        print(format_json_output(report))
    else:
        print(format_terminal_output(report, verbose=args.verbose))


if __name__ == "__main__":
    main()
