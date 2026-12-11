# Tohru contract

Shared on-disk format and read model for Tohru clients.

## Contents

- `VERSION`: contract major version.
- `spec/v1/task-format.md`: normative format and behavior.
- `schema/v1`: JSON schemas for configuration, order, read model, and fixtures.
- `fixtures/v1`: shared fixtures. `text_cases.json` and `write_cases.json`
  exercise primitives; `repos` and `operations` exercise a full repository.
- `tools/check_fixtures.py`: validates fixture files and schemas.

## Object format

This repository uses the SHA-256 object format. A SHA-1 repository cannot add
it as a submodule. Consumers check it out separately, for example with
`actions/checkout@v7` in CI or a local clone.

## Using the fixtures

Add this repository as a submodule at `contract/` and run every fixture in
`fixtures/v1` in CI. A client declares the major version from `VERSION` that it
implements.

Fixture kinds:

- `text_cases.json`: title parsing, slug, frontmatter, order parsing, and
  configuration parsing.
- `repos/<case>/tasks`: a task directory. `expect.json` is the read model after
  scanning it.
- `write_cases.json`: serialization, link targets, link rewrite, and link
  rebase.
- `operations/<case>`: `before/tasks` is materialized in a temporary directory,
  `operation.json` is applied, and the result must equal `after/tasks` byte for
  byte. An operation may provide `now` as the save clock.

Readers do not modify the fixture directories. Duplicate resolution is
logical: a winning duplicate is reported at its canonical path even when the
file currently lives elsewhere. Writing clients may repair duplicates and blank
notes.

## Validation

```bash
python -m venv venv
venv/bin/pip install jsonschema
venv/bin/python tools/check_fixtures.py
```

## License

GPL-3.0-or-later. See `LICENSE`.
