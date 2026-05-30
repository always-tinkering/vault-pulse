# vault-pulse Launch Content

Draft posts for sharing. Edit freely — these are starting points, not final copy.

---

## Reddit: r/ObsidianMD

**Title:** I built a CLI tool that gives your vault a health score (0-100). Mine scored 40. Ouch.

**Body:**

I have a 926-note vault that I've been building for over a year. PARA structure, voice notes, journal entries, project specs, Perplexity conversations — the whole second brain thing.

Yesterday I sat down to do a deep audit and realized I had no idea how bad things had gotten. So I built a tool to find out.

**vault-pulse** is a single Python file that scans your vault in under a second and tells you:

- How many notes are orphaned (nothing links to them)
- How many links are broken
- How many notes are stale (untouched for 90+ days)
- How fragmented your tag taxonomy is

It gives you a single 0-100 score. Mine was **40 out of 100.**

```
  ┌────────────────────────────────────────────────────────┐
  │  HEALTH SCORE:  40 / 100              NEEDS WORK      │
  │  ████████░░░░░░░░░░░░                                 │
  └────────────────────────────────────────────────────────┘

  Orphans          4.9 / 25   (745 orphaned notes)
  Broken Links    15.2 / 25   (234 broken links)
  Freshness       12.6 / 25   (459 stale >90 days)
  Tag Health       7.3 / 25   (278 tags, entropy 0.71)
```

745 orphans. 80% of my vault is notes that nothing links to. They might as well not exist.

**How to use it:**

```bash
git clone https://github.com/always-tinkering/vault-pulse.git
python3 vault-pulse/vault_pulse.py ~/path/to/vault
```

No pip install. No dependencies. Just Python and your vault. It's read-only — never touches your files.

There's an optional `--ai` flag that uses Claude to give you 5 prioritized fix suggestions, but the core scan works without it.

**What I'm looking for:** I'm curious what other people's scores are. If you run it, drop your score in the comments. I want to know if vault rot is a universal problem or if I'm just bad at this.

Also open to feature requests — the whole thing is ~450 lines in one Python file. If there's a check you wish it ran, I can probably add it in an afternoon.

GitHub: https://github.com/always-tinkering/vault-pulse

---

## Reddit: r/PKMS

**Title:** Built a "health check" for Obsidian vaults — turns out my second brain needs a doctor

**Body:**

I've been running an Obsidian vault as my second brain for a while now. 926 notes, PARA structure, the works. I thought it was in decent shape until I built a tool to actually measure it.

vault-pulse is a Python CLI that scans your Obsidian vault and gives it a 0-100 health score based on four things:

1. **Orphaned notes** — notes nothing links to (I had 745 out of 926)
2. **Broken links** — wikilinks pointing to nothing (234 of them)
3. **Stale notes** — untouched for 90+ days (459, half my vault)
4. **Tag entropy** — how fragmented your taxonomy is (160 single-use tags)

My score: 40/100.

The biggest surprise was the orphan count. I had been creating notes — importing Perplexity conversations, voice memos, meeting notes — without ever linking them to anything. They were just floating in folder structures, invisible to my graph.

It's one Python file, zero dependencies, read-only, scans in under a second. Optional AI suggestions via Claude if you want them.

Would love to hear if other PKM practitioners experience the same kind of silent vault decay, and what your maintenance workflow looks like.

GitHub: https://github.com/always-tinkering/vault-pulse

---

## Obsidian Forum

**Title:** [Share] vault-pulse — CLI health check for your vault (0-100 score)

**Body:**

Hey all,

Sharing a small tool I built this weekend after doing a deep audit of my vault and realizing things had silently deteriorated more than I thought.

**vault-pulse** is a Python CLI that scans your vault and produces a health score from 0 to 100 based on:

- Orphaned notes (zero inbound links)
- Broken wikilinks and markdown links
- Stale notes (configurable threshold, default 90 days)
- Tag taxonomy fragmentation (Shannon entropy)

It's a single Python file (~450 lines), zero dependencies, and completely read-only — it never modifies anything. Scans a 926-note vault in under 0.5 seconds.

There's an optional `--ai` flag that calls Claude for prioritized suggestions, but the core scan is fully local with no API needed.

**Some things it handles:**
- `[[wikilinks]]`, `[[wikilinks|with aliases]]`, `[[note#headings]]`, `![[embeds]]`
- YAML frontmatter tags (both list and inline syntax)
- Inline `#hashtags` (filters out CSS hex colors from clipped content)
- `.excalidraw.md` files (excluded — they'd pollute the analysis)

**Install:**
```bash
git clone https://github.com/always-tinkering/vault-pulse.git
python3 vault-pulse/vault_pulse.py ~/path/to/vault
```

I'd love feedback on:
- Is the scoring useful? Should the weights be configurable?
- What checks are missing? (I'm thinking about: duplicate note detection, frontmatter consistency, attachment hygiene)
- Would you want this as an Obsidian plugin instead of a CLI?

GitHub: https://github.com/always-tinkering/vault-pulse

---

## Short-form (Twitter/X, Bluesky, Mastodon)

**Option A — the number hook:**

My Obsidian vault scored 40 out of 100 on a health check.

745 orphaned notes. 234 broken links. 160 single-use tags.

So I built vault-pulse — one Python file, zero deps, scans 900+ notes in 0.46 seconds.

What's your score?

github.com/always-tinkering/vault-pulse

**Option B — the problem hook:**

Your Obsidian vault is silently rotting. You just don't know it yet.

Built a CLI that tells you exactly where:
- Orphaned notes nobody links to
- Broken wikilinks
- Stale content >90 days
- Fragmented tags

One file. Zero deps. Read-only.

github.com/always-tinkering/vault-pulse

**Option C — the builder hook:**

Spent a day auditing my 926-note Obsidian vault.

Found 745 orphaned notes. 80% of my "second brain" was just... floating there, unlinked.

So I built vault-pulse. Single Python file. Gives your vault a 0-100 health score in under a second.

Open source, read-only, zero deps.

github.com/always-tinkering/vault-pulse

---

## Hacker News

**Title:** Show HN: vault-pulse – A health score for your Obsidian vault

**Body:**

vault-pulse is a single-file Python CLI that scans an Obsidian vault and produces a 0-100 health score. It checks four things: orphaned notes (zero inbound links), broken wikilinks, stale notes (configurable threshold), and tag taxonomy fragmentation (Shannon entropy).

I built it after doing a manual audit of my 926-note vault and discovering that 80% of my notes had no inbound links — functionally invisible. The whole thing runs in <0.5 seconds on a ~1000 note vault.

Design choices:
- Zero non-stdlib dependencies. Single file. No install step.
- Read-only — never touches your files.
- Optional AI layer (Claude API) for prioritized fix suggestions, but the core scan works without it.
- Handles wikilinks, markdown links, YAML frontmatter tags, inline hashtags, and Excalidraw files.
- JSON output for scripting (`--json`).

The scoring formula is deliberately simple and transparent (four equally-weighted components, exact formulas in the README). It's probably wrong in interesting ways — I'd love feedback on how to weight things better.

https://github.com/always-tinkering/vault-pulse

---

## Notes on Timing and Strategy

**Best times to post on Reddit:**
- r/ObsidianMD: Weekday mornings EST (9-11 AM) tend to get traction
- r/PKMS: Similar, slightly less active so timing matters less
- Avoid Friday afternoons and weekends

**Post order:**
1. Reddit r/ObsidianMD first (biggest, most relevant audience)
2. Obsidian Forum same day (different audience, more plugin-focused)
3. Twitter/X/Bluesky 1-2 days later (once you have initial feedback and can share "people are getting scores of X")
4. Hacker News only if Reddit goes well (HN is higher stakes, you want a polished response to comments)

**Engagement strategy:**
- Respond to every comment for the first 48 hours
- If people share their scores, compile them: "Average score across 20 vaults: X"
- If people request features, open GitHub issues and link back to the comment
- If someone says "this should be a plugin" — that's a signal worth tracking

**The ask matters:** "What's your score?" is better than "What do you think?" People love sharing numbers. The score is your viral mechanism.

**Update the GitHub URL** in all posts before publishing — replace `always-tinkering` with your actual GitHub org/username.
