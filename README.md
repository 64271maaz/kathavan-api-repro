# kathavan-api

Catalogue API and web player shell for the Kathavan audio app.
Kathavan Audio Pvt Ltd is a fictional company created for a Torodo internship task.

Standard library only. Python 3.9 or newer.

## Run locally

```
cd src
python -m kathavan_api
```

Then open http://127.0.0.1:8000/ and http://127.0.0.1:8000/healthz

## Run the tests

```
python -m unittest discover -s tests -v
```

## Build the release artefact

```
python build.py
```

The artefact is written to `dist/kathavan-api-<version>.tar.gz`.

## Tools

- `tools/inspect_artifact.py` lists what is inside an artefact, compares two artefacts,
  or compares an artefact with a list of file hashes from a server.
- `tools/verify_repro.py` builds the artefact twice in two different folders and
  reports every difference between the two results.
- `tools/hash_dist.py` prints the SHA-256 of the artefact in `dist/` (used by CI).

## Reproducible build

The 2.15.0 release artefact is the same byte-for-byte on Linux and Windows, from the same commit.

- SHA-256 of `kathavan-api-2.15.0.tar.gz`: `25083dd3933182463152eae6fbb9ddaa287edbf48885a3deb620a3a9983078fe` (also in `SHA256SUMS`)
- Passing CI run (Linux and Windows identical): https://github.com/64271maaz/kathavan-api-repro/actions/runs/52084331346
- Failing "before" CI run (not reproducible yet): https://github.com/64271maaz/kathavan-api-repro/actions/runs/52080445991
- How it works and every source of difference that was fixed: [REPRODUCIBILITY.md](REPRODUCIBILITY.md)
- Which 2.14.0 upload is in production and why staging showed `"debug": true`: [INVESTIGATION.md](INVESTIGATION.md)

### Artefact listing

Output of `python tools/inspect_artifact.py dist/kathavan-api-2.15.0.tar.gz`:
PASTE_INSPECT_OUTPUT_HERE


### How to check a release

```bash
git clone https://github.com/64271maaz/kathavan-api-repro.git
cd kathavan-api-repro
python build.py
cd dist
sha256sum kathavan-api-2.15.0.tar.gz
```

The printed hash must equal the value in `SHA256SUMS`.