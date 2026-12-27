# Reproducibility of kathavan-api 2.15.0

Commit `<hash>` on `main` always gives the same artefact bytes, on Linux (GitHub `ubuntu-latest`) and Windows (GitHub `windows-latest`). The release SHA-256 is in `SHA256SUMS`.

Repository: https://github.com/64271maaz/kathavan-api-repro

## Before and after

- Before (unchanged starter build): `repro-before.txt`, ends with `RESULT: DIFFERENT` (line 23). Failed CI run: https://github.com/64271maaz/kathavan-api-repro/actions/runs/52080445991
- After (fixed build): `repro-after.txt`, ends with `RESULT: IDENTICAL`. Passing CI run: https://github.com/64271maaz/kathavan-api-repro/actions/runs/52084331346

## Sources of difference

| # | Source of difference | What showed it | Fix | Commit |
|---|---|---|---|---|
| 1 | File order from `os.walk` depends on the disk | `repro-before.txt`: members listed in different order | Sorted paths before writing | [0869c6f](https://github.com/64271maaz/kathavan-api-repro/commit/0869c6f) |
| 2 | File modification time taken from disk | `repro-before.txt`: differing mtime in tar headers | Fixed `mtime` from `source_date` in CHANGELOG.md | [0869c6f](https://github.com/64271maaz/kathavan-api-repro/commit/0869c6f) |
| 3 | Gzip header timestamp and filename | `repro-before.txt`: gzip differs even when tar is equal | `GzipFile(mtime=0, filename="")` | [0869c6f](https://github.com/64271maaz/kathavan-api-repro/commit/0869c6f) |
| 4 | Owner fields (uid, gid, uname, gname) | `repro-before.txt`: owner differs between machines | uid/gid 0, names empty | [0869c6f](https://github.com/64271maaz/kathavan-api-repro/commit/0869c6f) |
| 5 | File mode from Windows and Linux | `repro-before.txt`: mode differs | Fixed mode 0644 for every member | [0869c6f](https://github.com/64271maaz/kathavan-api-repro/commit/0869c6f) |
| 6 | `__pycache__` `.pyc` files | `repro-before.txt`: `__pycache__/*.pyc: binary content differs` | Skip `__pycache__` and `.pyc` | [0869c6f](https://github.com/64271maaz/kathavan-api-repro/commit/0869c6f) |
| 7 | Dev-only and build files in the archive (`config/local-overrides.json`, `tests/`, `tools/`, `build.py`) | Upload-1 `--diff`: `only in artefact: config/local-overrides.json` | Allowlist: only `VERSION`, `BUILD-INFO.json`, `MANIFEST.json`, `kathavan_api/` | [0869c6f](https://github.com/64271maaz/kathavan-api-repro/commit/0869c6f) |
| 8 | CRLF line endings from Windows checkout | CI `--diff`: `VERSION: only line endings differ (CRLF line breaks: 0 vs 1)` | Normalise every UTF-8 text file to LF, also extension-less ones | [b6ca482](https://github.com/64271maaz/kathavan-api-repro/commit/b6ca482) |
| 9 | Trailing spaces in `.html`, `.css`, `.js` | Diff of tidy front-end files | Strip trailing spaces (Rule 5) | [0869c6f](https://github.com/64271maaz/kathavan-api-repro/commit/0869c6f) |
| 10 | JSON key order and formatting | `MANIFEST.json`: `JSON keys with different values` | `json.dumps(sort_keys=True, indent=2)` | [0869c6f](https://github.com/64271maaz/kathavan-api-repro/commit/0869c6f) |
| 11 | Runtime facts (`built_at`, `build_id`, `builder`, `python`, `source_root`) inside `BUILD-INFO.json` | Upload comparison: different values per machine | Moved to `dist/build-record.json`, outside the artefact | [0869c6f](https://github.com/64271maaz/kathavan-api-repro/commit/0869c6f) |
| 12 | Text line endings from Git on Windows | Git warning: `LF will be replaced by CRLF` | `.gitattributes` with `* text=auto eol=lf` | `<hash of .gitattributes commit>` |

Note: fixes 1 to 11 were made in one commit, `0869c6f`, after the "before" measurement. Fix 8 was a separate commit, `b6ca482`, after CI showed the VERSION difference.

## How to check a release

Anyone can rebuild 2.15.0 and compare it with `SHA256SUMS`:

```bash
git clone https://github.com/64271maaz/kathavan-api-repro.git
cd kathavan-api-repro
git checkout main
python build.py
cd dist
sha256sum -c ../SHA256SUMS
```

On Windows PowerShell, replace the last two lines with:

```powershell
cd dist
Get-FileHash kathavan-api-2.15.0.tar.gz -Algorithm SHA256
```

Compare the output hash with the value in `SHA256SUMS`. They must match.

The build record (who built it, when, and with which Python) is written to `dist/build-record.json`. It is not part of the artefact, so it does not change the SHA-256.