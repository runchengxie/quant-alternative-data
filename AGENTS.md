# Quantamental Research

Read the workspace rules and [layout](docs/layout.md) before editing. Maintain only two backlogs, [strategy](docs/todo.md) ([中文](docs/todo.zh-CN.md)) for hypotheses and research tests, and [engineering](docs/engineering-todo.md) ([中文](docs/engineering-todo.zh-CN.md)) for code, data and operations. Track each task once, link dependencies and update both languages together. Keep the READMEs short and put technical instructions in paired docs.

## Ownership and inputs

- Put Python in `src/quant_alternative_data`. Register commands in `__main__.py` and run them with `python -m src.quant_alternative_data`. Keep Java in `src/java`. Do not restore root launchers.
- Keep small, reviewed inputs under `artifacts/`. Resolve them through `paths.py`. Keep raw reports, labels and job outputs outside Git under the directory returned by `python -m src.quant_alternative_data archive path` (new installations: `DATA_ROOT/quant/quant-fundamental-research`), with a separate directory per task. Keep existing archive roots and the Python import name stable. Default to offline checks. An inventory does not authorize collection, scheduling or publication.
- Preserve the [CN1 protocol](artifacts/cn1_holdout/protocol.json), its original identifiers, snapshots and study inputs. Never use blind cases for development. A rule change needs a new protocol and unseen sample. See [review procedure](docs/cn1.md).
- Keep fiscal year, public time, observation time and revisions distinct. Retain missing cases and provenance. Count unique files separately from issuer-years. Keep synthetic examples separate from public evidence on Pages.

## Verification

Apply the [workspace selection of pstack methods](https://github.com/runchengxie/development-standards/blob/main/docs/pstack.md) even without installed skills. Keep a failing example for defects. For parsing changes compare identical inputs, including missing and revised reports. Trace affected CLI commands, manifests, Java consumers and Pages links. For speed claims record versions, sample, repeated timings and variability.

From the checkout root run the applicable checks and report the revision, results and gaps.

- Python 3.11+ with time zone data and DuckDB: `python -B -m unittest`. Check command help and run `python -B -m src.quant_alternative_data holdout draw` for protocol or layout changes. A relocation must preserve the entire draw.
- Java 21 and Maven: `mvn -B -ntp -f src/java/pom.xml clean verify` for audit or registry changes.
- Graph: `node tests/galaxy.test.mjs && node tests/panel.test.mjs`. For changes to Pages check links in both languages and verify the deployed revision.
- For [Research Desk exchanges](docs/event-study.md), set `RESEARCH_DESK_CHECKOUT` to a trusted checkout with its dependencies installed and run `python -B -m unittest tests.desk_handoff`. The synthetic checks and the reviewed [annual report handoff](docs/annual-evidence.md) must pass. Record both revisions in the PR. This repository owns filing receipts, reviewed annual facts, calendar alignment and sample selection. Research Desk owns claim versions and editorial review. Never treat report dates or summary exports as receipt times.

## Research reuse review

At project intake, before each new research stage or major method change, and when refreshing a benchmark, check the owning repositories and current upstream projects for reusable methods. Record the date, source, license, maintenance evidence, limits and decision in [the reuse log](docs/reuse.md). Compare on identical inputs before replacing an implementation. Code licenses do not grant rights to data or model weights. Keep checks offline when network access is restricted and mark external findings pending. Judge the combined change since the last review, including work spread over several small PRs. Revisit the whole workflow when volume, sources or operating requirements change enough to affect the choice of tools. For example, compare official bulk archives with per-issuer requests before scaling a pilot. State which existing code to keep, replace or stop extending, and why. Reuse a still-current comparison. Routine fixes alone need no new survey or separate document.
