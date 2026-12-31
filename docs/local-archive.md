# Local source archive

[简体中文](local-archive.zh-CN.md) · [Home](../README.md)

Run from the checkout with Python 3.11+ and an IANA time zone database. Implementation lives in `src/quant_alternative_data`, tests in `tests`. See the [command table](layout.md) for migrated audits.

Set CONFIG_ROOT for the process or pass `--workspace` with the absolute path to `CONFIG_ROOT/shared/workspace.toml` on archive commands. Its [roots] table supplies DATA_ROOT and CONFIG_ROOT. Environment values override the table. Copy [the example](../config/archive.example.toml) to `CONFIG_ROOT/projects/quant-fundamental-research/archive.toml` and adjust the paths. Set project to the checkout path relative to CODE_ROOT: `quant-fundamental-research` or `quant/quant-fundamental-research`, or the legacy `quant-alternative-data` or `quant/quant-alternative-data`. The archive resolves that path under DATA_ROOT. Keep originals, review forms and task outputs outside Git. A consumer can read the published summary without importing another project.

By default the archive reads `CONFIG_ROOT/projects/quant-fundamental-research/archive.toml`. Only when that file does not exist does it use an existing `CONFIG_ROOT/projects/quant-alternative-data/archive.toml`; no directory or file is created. An explicit `--config` always takes precedence over both. To switch, create the new configuration and point any dedicated storage at the new layout deliberately; when both files exist only the new one is read, so keep a single source of truth and update explicit paths and service arguments separately. Legacy project identifiers remain accepted.

For a dedicated disk, set `project_root` in the private archive configuration to an existing absolute directory whose final component is `quant-fundamental-research` (or the legacy `quant-alternative-data`). The `quant/` prefix applies only to `project`, not to this final component. Use the canonical path outside Git. Keep project set. This overrides only this project’s storage location. An unavailable directory raises an error without falling back to the system disk. Use `python -m src.quant_alternative_data archive path` to resolve the directory for collection and task outputs.

After an interrupted local read, see [the manual range check](java-audit.md#verify-one-range-after-an-interruption). Use the same approved registry and a stable archive. A partial check only covers the records it names.

Development points to the 100 PDFs in [the registry](../artifacts/studies/filings.csv), named by lowercase URL basename. Batch holds a separate intake. Its UTF-8 JSON manifest contains a nonempty files array with unique batch-relative path and lowercase sha256 per file. Use a trusted manifest. Verification checks listed files only. Keep provenance alongside the files and record actual receipt times separately. A matching hash cannot establish historical availability.

```sh
python3 -B -m unittest
python3 -B -m src.quant_alternative_data archive path
python3 -B -m src.quant_alternative_data archive plan --set development
python3 -B -m src.quant_alternative_data archive verify --set batch
python3 -B -m src.quant_alternative_data archive verify --set all
python3 -B -m src.quant_alternative_data archive fetch --set development
```

Only the last command accesses the network. Run it explicitly, with one writer per directory. It skips verified PDFs, refuses changed originals and resumes partial downloads when supported. It requires hard links and keeps rejected downloads separate. Plan lists gaps. Verify fails on missing or changed files. Neither downloads intake files.

When publishing new research, update both backlog translations and both languages of [Pages](index.html) together. Check the scope, source links, sample separation and limits. Keep independent validation pending until the reviews exist.
