# vault-pulse

A health monitor for your Obsidian vault. Scans your notes and produces a 0-100 health score with actionable insights.

**Read-only. Local-first. Zero dependencies.**

## Quick Start

```bash
git clone https://github.com/yourusername/vault-pulse
cd vault-pulse
python3 vault_pulse.py ~/path/to/your/vault
```

No install step. No virtual environment. Just Python 3.10+ and your vault.

## What It Checks

| Check | What It Finds |
|-------|--------------|
| **Orphaned notes** | Notes with zero inbound links from other notes |
| **Broken links** | Wikilinks and markdown links pointing to missing files |
| **Stale notes** | Notes not modified in 90+ days (configurable) |
| **Tag entropy** | Measures how fragmented your taxonomy is |

## Example Output

```
╔════════════════════════════════════════════════════════════╗
║                    vault-pulse v0.1.0                     ║
╠════════════════════════════════════════════════════════════╣

  Vault:  ~/Documents/my-vault/
  Notes:  933  │  Scanned in 1.4s

  ┌──────────────────────────────────────────────────────┐
  │  HEALTH SCORE:  62 / 100              FAIR           │
  │  ████████████░░░░░░░░                                │
  └──────────────────────────────────────────────────────┘

  BREAKDOWN
  ──────────────────────────────────────────────────────────
  Orphans        18.2 / 25   (170 orphaned notes)
  Broken Links   24.3 / 25   (5 broken links)
  Freshness      12.4 / 25   (471 stale >90 days)
  Tag Health      7.5 / 25   (180 tags, entropy 0.70)
```

## Options

```
vault_pulse.py [-h] [--json] [--stale-days N] [--ai] [--model MODEL]
               [--verbose] [--version] vault_path
```

| Flag | What It Does |
|------|-------------|
| `--json` | Output raw JSON for scripting and piping |
| `--stale-days N` | Customize stale threshold (default: 90 days) |
| `--ai` | Get AI-powered suggestions (requires `ANTHROPIC_API_KEY`) |
| `--model MODEL` | Choose Claude model (default: claude-sonnet-4-20250514) |
| `--verbose` | Show full lists of orphans, broken links, stale notes |
| `--version` | Show version |

## AI Suggestions (Optional)

```bash
pip install anthropic
export ANTHROPIC_API_KEY=sk-ant-...
python3 vault_pulse.py ~/vault --ai
```

The AI layer sends only **aggregate metrics** (file names, tag names, counts) to Claude. **Never note contents.** The core scan works perfectly without it.

## How the Score Works

Four equally-weighted components, each scored 0-25:

| Component | Formula | Perfect = 25 |
|-----------|---------|-------------|
| Orphans | `25 * (1 - orphan_count / total_notes)` | No orphaned notes |
| Broken Links | `25 * (1 - broken_links / total_links)` | No broken links |
| Freshness | `25 * (1 - stale_count / total_notes)` | No stale notes |
| Tag Health | `25 * (1 - normalized_entropy)` | Focused, reusable taxonomy |

**Tag entropy** uses Shannon entropy normalized by `log2(unique_tags)`. High entropy (close to 1.0) means tags are uniformly distributed (fragmented). Low entropy means a few tags dominate (focused, reusable).

## Privacy

- **Read-only**: vault-pulse never modifies your files
- **Local-first**: all scanning happens on your machine
- **AI is opt-in**: the `--ai` flag sends only aggregate metrics to Claude, never note contents
- **No telemetry**: no data is collected or sent anywhere

## Requirements

- Python 3.10+
- No external dependencies (core scanner uses only stdlib)
- `anthropic` package only if using `--ai` flag

## License

MIT
