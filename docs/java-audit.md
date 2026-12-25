# Check annual reports with Java

[简体中文](java-audit.zh-CN.md) · [Examples](getting-started.md) · [Archive](local-archive.md)

The offline checker answers one question. Do the files on disk match the SHA-256 fingerprints in a trusted CNINFO registry? Start with the tests. They use temporary files and need no reports.

## Run from the repository root

Use JDK 21 and Maven 3.9. The first build downloads dependencies. The JAR runs with Java 21 alone.

```sh
mvn -B -ntp -f src/java/pom.xml clean verify
java -jar src/java/target/filing-audit.jar --help
```

For the [100 development reports](../artifacts/studies/filings.csv), set `PDF_ROOT` to the directory containing files such as `1212667588.pdf`. Set `RESULTS` to a separate, empty directory outside Git.

```sh
java -jar src/java/target/filing-audit.jar artifacts/studies/filings.csv "$PDF_ROOT" > "$RESULTS/audit.csv"
```

Use a trusted, static directory on a case-sensitive Linux filesystem. Concurrent directory replacement is outside the safety model. The checker rejects symlinks below the root and only reads listed files. It never downloads, repairs or deletes files. Keep blind review data separate.

## Read the results

Each output row gives the stock code, fiscal year, announcement ID, status and actual hash when available. Exit 0 means all rows match. Exit 1 means at least one file is missing, changed (`mismatch`), unsafe or unreadable. Exit 2 signals invalid input or a failed run. Discard partial output on exit 2.

The terminal summary counts distinct hashes and company-year pairs among matches only. Two versions can yield two hashes for one company-year. A matching hash alone tells you nothing about page readability, original publication time or sample representativeness.

## Try another batch

Supply a UTF-8 CSV with a header. Keep six-digit `code`, four-digit `year`, the static CNINFO finalpage `url` ending in a numeric ID and .PDF or .pdf, and lowercase `sha256`. Extra columns are ignored except for `path`. Without it, the checker uses the ID plus .pdf. With it, give every row a relative PDF path using / between components. Each component starts with an ASCII letter, digit, underscore or hyphen and can also contain dots between the first and last characters. IDs and paths must each be unique.

Read [Registry.java](../src/java/src/main/java/filings/Registry.java) for records and CSV validation, then [Audit.java](../src/java/src/main/java/filings/Audit.java) for streaming hashes and sets. In [AuditTest.java](../src/java/src/test/java/filings/AuditTest.java), try changing the second file in the duplicate test and predict which counts will change.
