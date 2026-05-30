# vault-pulse

**Your Obsidian vault is silently rotting. This tells you where.**

One command. One number. Zero dependencies.

```bash
python3 vault_pulse.py ~/path/to/vault
```

```
  ┌────────────────────────────────────────────────────────┐
  │  HEALTH SCORE:  40 / 100              NEEDS WORK      │
  │  ████████░░░░░░░░░░░░                                 │
  └────────────────────────────────────────────────────────┘

  BREAKDOWN
  ──────────────────────────────────────────────────────────
  Orphans          4.9 / 25   (745 orphaned notes)
  Broken Links    15.2 / 25   (234 broken links)
  Freshness       12.6 / 25   (459 stale >90 days)
  Tag Health       7.3 / 25   (278 tags, entropy 0.71)
```

That output is from a real 926-note vault. Scanned in **0.46 seconds**.

---

## The Problem

You built a second brain. You linked notes, created tags, organized folders. Then life happened. Six months later:

- **745 notes** nobody links to. They might as well not exist.
- **234 broken links** pointing to files that moved or got deleted.
- **459 notes** untouched for 90+ days. Are they evergreen references or forgotten drafts?
- **160 tags** used exactly once. Your taxonomy is a junk drawer.

You don't know this is happening because Obsidian doesn't tell you. vault-pulse does.

## Install

```bash
git clone https://github.com/always-tinkering/vault-pulse.git
cd vault-pulse
python3 vault_pulse.py ~/path/to/your/vault
```

That's it. No `pip install`. No virtual environment. No config file. Just Python 3.10+ and your vault.

## What It Finds

| Check | What It Catches | Why It Matters |
|-------|----------------|----------------|
| **Orphaned notes** | Notes with zero inbound links | If nothing links to it, you'll never find it again |
| **Broken links** | `[[wikilinks]]` and `[markdown](links)` to missing files | Every broken link is a broken thought |
| **Stale notes** | Untouched for 90+ days (configurable) | Stale notes erode trust in your whole system |
| **Tag entropy** | Fragmented, single-use, inconsistent tags | A taxonomy that's not reusable is not a taxonomy |

## Full Output

```
╔════════════════════════════════════════════════════════════╗
║                     vault-pulse v0.1.0                     ║
╠════════════════════════════════════════════════════════════╣

  Vault:  ~/Documents/my-vault/
  Notes:  926  │  Scanned in 0.46s

  ┌────────────────────────────────────────────────────────┐
  │  HEALTH SCORE:  40 / 100              NEEDS WORK      │
  │  ████████░░░░░░░░░░░░                                 │
  └────────────────────────────────────────────────────────┘

  BREAKDOWN
  ──────────────────────────────────────────────────────────
  Orphans          4.9 / 25   (745 orphaned notes)
  Broken Links    15.2 / 25   (234 broken links)
  Freshness       12.6 / 25   (459 stale >90 days)
  Tag Health       7.3 / 25   (278 tags, entropy 0.71)

  TOP ORPHANS
  ──────────────────────────────────────────────────────────
    1. Systems/Photo Pipeline Runbook.md
    2. Atlas/Folder Guide.md
    3. Atlas/Dreams/Mobile Foundry Concept.md
    4. Atlas/Maps/Workflow - Daily Journaling.md
    5. Atlas/Mass Kanban Board.md
    ... and 735 more (use --verbose)

  BROKEN LINKS
  ──────────────────────────────────────────────────────────
    1. Journal/2026-01-22.md → [[photo_journal/screenshot.png]]  (line 14)
    2. Journal/2026-03-03.md → [[Audio Processing/recording.md]]  (line 6)
    3. Projects/Design Spec.md → [[old-reference]]  (line 42)
    ... and 231 more (use --verbose)

  TOP TAGS
  ──────────────────────────────────────────────────────────
  source/perplexity              ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓ 265
  status/reference               ▓▓▓▓▓▓▓▓▓▓▓▓▓▓ 264
  type/conversation              ▓▓▓▓▓▓▓▓▓▓▓ 200
  voice-note                     ▓▓▓▓▓▓▓ 132
  meeting                        ▓▓▓▓▓▓▓ 131
  tinkerlabs                     ▓▓▓▓ 87
    160 single-use tags

╚════════════════════════════════════════════════════════════╝
```

## Options

| Flag | What It Does |
|------|-------------|
| `--json` | Machine-readable JSON output for scripting |
| `--stale-days N` | Set your own stale threshold (default: 90) |
| `--ai` | AI-powered fix suggestions via Claude |
| `--verbose` | Show every orphan, broken link, and stale note |
| `--version` | Print version |

## AI Suggestions (Optional)

The core scan needs zero dependencies. But if you want AI-powered prioritized fix suggestions:

```bash
pip install anthropic
export ANTHROPIC_API_KEY=your-key-here
python3 vault_pulse.py ~/vault --ai
```

Claude reads your **aggregate metrics only** (file names, tag names, counts). **Never your note contents.** It returns 5 specific, actionable suggestions like:

> 1. Archive the 138 transcripts in Audio Processing/ — they account for 15% of your orphans
> 2. Consolidate `project-spec`, `project/spec`, and `spec` into a single `type/spec` tag
> 3. The 47 broken links in Journal/ all point to a missing `_attachments/` folder — restore or remove

## How the Score Works

Four equally-weighted components, each 0-25 points:

| Component | What 25 Means | What 0 Means |
|-----------|--------------|-------------|
| **Orphans** | Every note is linked from somewhere | Every note is an island |
| **Broken Links** | All links resolve to real files | Every link is broken |
| **Freshness** | All notes touched recently | Everything is stale |
| **Tag Health** | Focused, reusable taxonomy | Every tag used once (pure entropy) |

**Tag entropy** uses [Shannon entropy](https://en.wikipedia.org/wiki/Entropy_(information_theory)) normalized to [0, 1]. High entropy = fragmented tags spread uniformly (junk drawer). Low entropy = a few tags used consistently (real taxonomy).

<details>
<summary>Exact formulas</summary>

```
orphan_score     = 25 * (1 - orphan_count / total_notes)
broken_score     = 25 * (1 - broken_links / total_links)
freshness_score  = 25 * (1 - stale_count / total_notes)
tag_health_score = 25 * (1 - shannon_entropy / log2(unique_tags))

health_score = orphan_score + broken_score + freshness_score + tag_health_score
```
</details>

## What It Handles

- `[[wikilinks]]`, `[[wikilinks|with aliases]]`, `[[note#headings]]`, `![[embeds]]`
- `[markdown](links)` (skips external URLs)
- YAML frontmatter tags (`tags: [a, b]` and `tags:\n  - a\n  - b`)
- Inline `#hashtags` (filters out CSS hex colors and code blocks)
- `.excalidraw.md` files (excluded from analysis — they'd pollute results)
- Vaults with 1,000+ notes (tested on 926 notes, completes in <0.5s)
- Empty files, binary files, encoding edge cases

## Privacy

This matters. Your vault is personal.

- **Read-only.** vault-pulse never creates, modifies, or deletes any file in your vault. Ever.
- **Local-first.** All scanning runs on your machine. Nothing is uploaded anywhere.
- **AI is opt-in.** The `--ai` flag sends aggregate metrics to Claude (file names, tag names, counts). Never note contents. Never without your explicit flag.
- **No telemetry.** No analytics. No phone-home. No tracking. The code is ~450 lines of Python you can read in 10 minutes.

## JSON Output

Pipe it, script it, track it over time:

```bash
python3 vault_pulse.py ~/vault --json | jq '.health_score'
# 40.1

python3 vault_pulse.py ~/vault --json > health-$(date +%Y%m%d).json
```

The JSON includes everything: scores, lists of orphans, broken links, stale notes, tag counts, and metadata.

## Roadmap

vault-pulse is a weekend project that scratches my own itch. Here's what I'm thinking about:

- [ ] **Trend tracking** — run it weekly, see your score improve over time
- [ ] **Fix suggestions without AI** — rule-based suggestions that don't need an API key
- [ ] **Configurable weights** — maybe broken links matter more to you than orphans
- [ ] **Watch mode** — re-scan on file changes
- [ ] **Multiple vaults** — scan all your vaults in one command

What would make this useful for you? [Open an issue](../../issues) or [start a discussion](../../discussions).

## Contributing

PRs welcome. The entire tool is one file (`vault_pulse.py`). If you want to add a check, it's a function that takes a vault path and returns a score.

```bash
# Run on your own vault to test
python3 vault_pulse.py ~/your-vault --verbose

# JSON output for comparing before/after
python3 vault_pulse.py ~/your-vault --json > before.json
# ... make changes ...
python3 vault_pulse.py ~/your-vault --json > after.json
```

## Requirements

- Python 3.10+
- No external dependencies
- `anthropic` package only if you use `--ai`

## License

MIT
