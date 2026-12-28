# How the data is stored

Everything is plain text. You don't need the app to read it.

## Export file
`Headache Log YYYY-MM-DD HHMMSS.txt`: line 1 is a JSON description, then one JSON entry per line, then `END`.
Line 1: `format` ("headache-log"), `v` (format version), `app`, `log` (id of this log), `exported`, `count` (entries), `sha256` (of the entry lines joined by a line feed, UTF-8). Each export holds the full history.

## Every entry
`id` (unique), `type`, `v`, `app`, `ms` (when saved, milliseconds since 1970; always rising on one phone, so it gives the order), `logged` (the same moment as local time), and for things that happen at a time, `at` (local time with its UTC offset). Entries are never changed. A day runs from 4 am to 4 am in the local time written in `at`.

| type | fields |
|---|---|
| `episode_start` | `at`, `stage` (tight, mild, moderate, severe), optional `side`, `woke` (true start unknown), `added` (entered later). Its `id` is the headache's id |
| `episode_stage` | `ep`, `at`, `stage` |
| `episode_still` | `ep`, `at`: confirmed as still going |
| `episode_end` | `ep`, `at`, `precision` (exact, estimate, unknown). With `unknown`, count it only up to the last thing logged about it (a step, still going, or a dose taken for the headache) |
| `episode_reopen` | `ep`, `at`, `stage`, optional `side`, `woke`: came back within 24 hours. Side and waking belong to each start or return |
| `symptoms` | `ep`, `list` (short, full), `worst` (1-10 or null), `core` (list; empty = none of the four), `groups` (full list only; key to chosen items; a group that isn't there had nothing marked, which can mean no or not answered), `note`; or `skipped: true` = not answered. The newest one that isn't skipped counts |
| `dose` | `pid`, `pills`, `at`, `reason` (headache, neck, other), `ep` (headache that was open when it was logged, or null). A dose belongs to the headache whose times it falls in; after an unknown end, only doses logged before that end count |
| `relief` | `dose`, `value` (none, some, most, all, asleep) two hours after. The newest one counts |
| `product` | `pid`, `name`, `ing` (mg per pill), `other`, `confirmed`, `hidden`, `from` (null = replaces the current version, so past doses change too; a time = a new version from then on) |
| `bedtime` | `day`, `late`, `grade` (none, mild, moderate, severe), `tight` (0-10), `side`, `place` (home, office, both, off), `work` (0-2, 3-5, 6-8, 9+, or null when off), `game` (0, 1-2, 3-4, 5+), `note`, `after` (null or `{ep, signs}`: how the day after a moderate or severe one felt). One per day; the newest counts |
| `marker` | `day`, `kind` (treatment, setup), `text` |
| `correction` | `target` (an entry's id) and `set` (fields to replace) and/or `deleted` (true or false). Applied in `ms` order. It never changes `id`, `type`, `ms`, `v`, `logged` or `app` |
