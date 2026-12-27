# Investigation: which 2.14.0 upload is in production

## Question

Two different files named `kathavan-api-2.14.0.tar.gz` were in the artefact store. Which one runs on prod-api-01, and why did staging show `"debug": true`?

## Answer

**Upload-2 (CI build, uploaded 18:51 IST) is the file on prod-api-01.** Upload-1 (laptop build, uploaded 18:44 IST) is not.

## Evidence for upload-2 (from tool output)

Command: `python repo/tools/inspect_artifact.py evidence/upload-2/kathavan-api-2.14.0.tar.gz --against evidence/prod-api-01_release-2.14.0.sha256`
server list evidence\prod-api-01_release-2.14.0.sha256 (32 files under /opt/kathavan-api/releases/2.14.0/)
artefact evidence\upload-2\kathavan-api-2.14.0.tar.gz (31 files)
same hash 31
different hash 0
only in artefact 0
only on server 1
    .deployed
RESULT: NO MATCH

1. **31 of 31 artefact files have the same SHA-256 as the file on the server.** Different hash: 0.
2. **Nothing in the artefact is missing from the server.** Only in artefact: 0.
3. **The only server file not in the artefact is `.deployed`** (see below).

## Evidence against upload-1

Command: `python repo/tools/inspect_artifact.py evidence/upload-1/kathavan-api-2.14.0.tar.gz --against evidence/prod-api-01_release-2.14.0.sha256`

Upload-1 contains two files that are not on the production server:
only in artefact 2
    config/local-overrides.json
    tests/pycache/test_app.cpython-310.pyc

3. **`config/local-overrides.json` is a developer file.** It contains `"debug": true` and the note "Local development only... Must never be shipped." Production does not have it.
4. **`tests/__pycache__/test_app.cpython-310.pyc` is a Python cache file from a developer machine.** It is not part of a release.

## The file reported as "only on server": `.deployed`

`.deployed` is in `/opt/kathavan-api/releases/2.14.0/` on the server, but not in the artefact. It is not a problem for two reasons:

- An artefact cannot contain a file that is created after it is unpacked. `.deployed` is most likely a marker written by the deploy step after the tarball is extracted. (Confirm with the deploy script on prod-api-01 if needed. This is an inference, not verified.)
- Every other file of the release matches the artefact byte for byte, so the release content is correct.

## Why staging showed `"debug": true`

The chain, traced in the code:

1. **Upload-1 contained `config/local-overrides.json`** with `"debug": true`.
2. **`build.py` put it in the artefact.** Before the fix, `build.py` walked the whole project with `os.walk(ROOT)` (line 48 in the old file) and skipped only `.git`, `dist` and `build` (`SKIP_DIRS`, line 30). `config/` was not skipped, so the file was included. `.gitignore` was never consulted.
3. **`config.py` read the file at runtime.** `_find_local_overrides()` (line 19) looks for `config/local-overrides.json` in `PACKAGE_DIR.parent` and its parent (lines 20-24). Inside the release folder it finds the file. `load_settings()` loads it at line 33 and merges it into the settings.
4. **`debug` was set to `True`.** The `"debug": true` value from the file was applied (the file is merged in at line 33). `KATHAVAN_DEBUG=1` also sets it, at lines 38-39.
5. **`app.py` line 47 exposed it.** The health endpoint returns `"debug": settings["debug"]`, so staging showed `"debug": true`.

Production did not have the file, so its `debug` was `false`.

Thread confirmation: at 10:24, Farhan wrote "Staging is fixed now (redeployed from CI's upload)." Staging was redeployed from the CI build, which matches this investigation.

## Two causes, not one

- **Build cause:** the artefact included files that must never ship (`build.py` walked the disk and had no allowlist).
- **Design cause:** `config.py` reads a developer file from inside the release folder at runtime. A bad artefact can then change production behaviour without any code change.

The build fix (allowlist, see `REPRODUCIBILITY.md` row 7) removes the first cause. The second cause is not fixed by the task's rules. It is recorded here as an extra finding: production code should not read developer overrides.

## Builder and time differences (from `BUILD-INFO.json`)

| Field | Upload-1 (laptop) | Upload-2 (CI) |
|---|---|---|
| `built_at` | `2026-11-27T18:42:10+05:30` | `2026-11-27T13:20:05+00:00` |
| `build_id` | `3488c0b0-5bab-4f99-8843-3f7f70b66924` | `01cb7424-9215-4834-88ae-9722eff3096a` |
| `builder` | `lipsa@LAPTOP-K7Q2M` | `ci@build-runner-02` |
| `python` | `3.10.11 (MSC v.1929 64 bit AMD64)` | `3.10.12 (main, Nov 20 2023) [GCC 11.4.0]` |
| `source_root` | `C:\\Users\\lipsa\\work\\kathavan-api` | `/home/ci/work/kathavan-api/kathavan-api` |

These fields sit inside the artefact, so each build gets different bytes. After the fix they are written to `dist/build-record.json`, outside the artefact.

## Every kind of difference between the two uploads

1. Extra file in upload-1: `config/local-overrides.json`.
2. Extra file in upload-1: `tests/__pycache__/test_app.cpython-310.pyc`.
3. Different `built_at` (time zone and value).
4. Different `build_id` (random UUID on each build).
5. Different `builder` (`lipsa@LAPTOP-K7Q2M` vs `ci@build-runner-02`).
6. Different `python` version string.
7. Different `source_root` path.
8. Different file timestamps, owner and mode inside the tar (from disk).
9. Different gzip header (timestamp and filename field).
10. Different member order (from `os.walk`).

Items 8 to 10 are from the general analysis of tar and gzip. Confirm them against the full `--diff` output before submitting: `python repo\tools\inspect_artifact.py --diff evidence\upload-1\kathavan-api-2.14.0.tar.gz evidence\upload-2\kathavan-api-2.14.0.tar.gz`