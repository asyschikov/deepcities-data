# Deep Cities data: Claude Code instructions

This repo (`deepcities-data`, public, CC BY-SA 4.0) holds the research behind the Deep Cities maps (deepcities.org): scouting notes, sources,
place drafts, route briefs, quality reviews. The app and the `dc` CLI live in the
code repo, expected next to this one at `../deepcities` (or `$DEEPCITIES_DIR`).

- `research/<area or theme>/`: one folder per district or theme map. Start from
  `research/NEXT.md` and `research/FOLLOW-UPS.md`.
- `.claude/skills/`: the playbooks (`deep-sights`, `local-sources`, `manage-content`, `sync-backup`).
- `pnpm dc …` runs the code repo's content CLI from here, so paths in commands are
  relative to this repo. It needs `pnpm install` done once in the code repo.
- `import/` (untracked): JSON files assembled for `pnpm dc import`. Build output:
  don't commit them. The live site is the copy of record for what was imported;
  `pnpm backup sync` brings it down to `../deepcities/backups/`: `deepcities.sqlite`
  to query and `content/maps/<slug>/…` as YAML, one file per place, route and
  document (read-only; see the `sync-backup` skill).
- Never write an em dash; use a colon, comma or parentheses.
- Other sessions may share a checkout: stage your own files by path.
