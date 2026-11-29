---
name: sync-backup
description: Load or refresh the local copy of the live Deep Cities site (the nightly backup) and read from it. Use when asked to sync, pull, load, refresh or update the backup or the local data; before research that needs to know what is already live across maps (duplicates, coverage, ranks, Dutch texts, what a theme map shows); when asked where the live content is on disk; or to fetch a photo from the site. Covers `pnpm backup sync`, the SQLite copy and the YAML folder layout.
---

# The local copy of the live site

The live site (https://deepcities.org) is the copy of record for everything imported.
Every night at 03:17 UTC it dumps its whole database to a backup bucket. `pnpm backup`
brings that dump to this machine in two forms: a SQLite file to query, and a folder of
YAML files to read and grep. Both are **read-only reference**: nothing here writes to the
site (that is `pnpm dc`, see manage-content), and editing these files changes nothing.

Everything lands in `../deepcities/backups/` (untracked, in the code repo's main checkout,
shared by all its worktrees; `$DC_BACKUP_DIR` overrides). The commands work from this repo
or the code repo and give the same folder.

## Sync

```bash
pnpm backup sync
```

That downloads the newest dump if it is not here yet, rebuilds `deepcities.sqlite` and
rewrites `content/`. The JSON it prints names the dump (`latest`, with its UTC time) and
the counts: check the time, and report it when you quote numbers from the copy.

- **Need it fresher than last night?** `pnpm backup run` makes a dump on the server now
  (about half a minute), then `pnpm backup sync`. Do this after a big import if the next
  step reads the copy.
- `pnpm backup list` shows the dumps the server holds. `pnpm backup pull` syncs only the
  SQLite file, `pnpm backup export [dir]` only rewrites the YAML from it.
- It needs the `dc` login of a super admin (`pnpm dc whoami`). An error saying the server
  answered "not found" means the token is not a super admin's: ask the user.
- If a package is missing, run `pnpm install` once in the code repo.

## What is in `../deepcities/backups/`

| Path | What |
| --- | --- |
| `db/<time>.sql.gz` | The dumps as downloaded. |
| `deepcities.sqlite` | The newest dump, loaded. Rebuilt on every sync. |
| `content/` | The same data as YAML files. Wiped and rewritten on every sync. |
| `media/` | Photos fetched on demand (see below). Not synced. |
| `import-batches/` | The import JSON from before 2026-11-28. A frozen archive: the site has moved on since. |

## The YAML folder

```
content/maps/<slug>/map.yaml                          the map: title, view, categories, fields
content/maps/<slug>/places/<area>/<title>-<id>.yaml   one file per place
content/maps/<slug>/places/archived/<area>/…          archived places
content/maps/<slug>/places.yaml                       theme maps: the places picked onto them
content/maps/<slug>/routes/<title>-<id>.yaml          (and routes/archived/)
content/maps/<slug>/documents/<title>-<id>.yaml       (and documents/archived/)
```

- **A place has one file, under the map that owns it.** Today that is `sights` (Deep
  Amsterdam, almost everything) and `amsterdamse-school`. The theme maps (`hofjes`,
  `jewish`, `contemporary`, `alternative`, `arrivals`, `bloom`, `summer`) and `centrum`
  own no places: they show places from `sights`.
- `<area>` is the borough in lower case (`centrum`, `west`, `nieuw-west`, `zuidoost`,
  `weesp`…), or the municipality for places outside Amsterdam (`diemen`, `amstelveen`…).
- `<id>` in a file name is the last 6 characters of the id; the full `id:` is inside.
- **Place file:** `id`, `title`, `summary`, `body`, `category`, `status`, `detail`,
  `parent` (the cluster it sits under), `lat`, `lng`, `address`, `municipality`,
  `borough`, `neighbourhood`, `sub_neighbourhood`, `links`, `attributes` (rank and the
  map's other fields), `photos` (id, credit, license, source), `on_maps`, `revision`,
  `updated`, then `nl:` with the Dutch `title`, `summary`, `body` and `attributes`. Empty
  fields are left out. It is the import draft format plus what the site adds; `sources:`
  from the drafts is not there (the site never stored it: it is in `research/`).
- **`on_maps:`** lists the theme maps a place is on, each with the extra fields that map
  adds (for example a hofje's `access` and `hours`), and their Dutch under `nl:`.
- **Theme map membership:** `maps/<slug>/places.yaml` lists id, title and file of each
  picked place. `centrum` has no such list: its `map.yaml` `view.where` says it shows
  every place with borough Centrum.
- **Route file:** the route's fields, then `stops` (name, `place` id, lat, lng,
  `narration`, `nl:`). The drawn line between stops is left out.
- **Document file:** `kind` (`text` or `list`), the texts, and `attached` (the map,
  places or routes it belongs to, with titles).

Left out of the YAML altogether: accounts, tokens, the edit history (`proposal`) and the
area boundaries. Those are in the SQLite file.

## Reading it

Files, when you want texts or a quick look:

```bash
C=../deepcities/backups/content/maps
grep -rl "Piet Kramer" $C/sights/places --include="*.yaml" --exclude-dir=archived
ls $C/sights/places/west | wc -l
grep -rh "^  rank:" $C/sights/places --exclude-dir=archived | sort | uniq -c
```

SQLite, when you want counts, joins or everything about one field:

```bash
sqlite3 ../deepcities/backups/deepcities.sqlite \
  "select borough, json_extract(attributes,'$.rank') rank, count(*)
   from place where status='published' group by 1,2"
```

Tables: `collection` (the maps), `place`, `route`, `document`, `document_attachment`,
`photo`, `collection_place` (picked onto a theme map), `place_override` (a theme map's
extra fields for a place), `area`, `proposal`. JSON columns (`attributes`, `translations`,
`links`, `photo_ids`, `stops`) are text: use `json_extract` and `json_each`. Times are
unix seconds.

Checking a draft against what is live (duplicates): match on title, on
`attributes.monument_number`, and on distance; `pnpm dc import --dry-run` does the same
check against the site itself and is the final word.

## Photos

Photos stay on the server. `pnpm backup photo <photoId>...` (ids from a place's `photos:`
or the `photo` table) downloads those into `../deepcities/backups/media/` and prints the
paths. Don't fetch them all unless the user asks (`pnpm backup pull --media`).

## Rules

- The copy is up to a day old. For one place you are about to change, read the site
  (`pnpm dc place <id>`), not the copy.
- Never edit `content/` or the SQLite file, and never import from them: write through
  `pnpm dc`, from drafts in `research/`.
- Nothing in `../deepcities/backups/` is committed anywhere. What is worth keeping from
  an analysis goes in `research/`.
