package filings;

import java.io.IOException;
import java.io.PrintStream;
import java.io.UncheckedIOException;
import java.nio.file.Files;
import java.nio.file.LinkOption;
import java.nio.file.Path;
import java.util.List;
import java.util.Locale;

/** One manual, read-only check. Record numbers refer to the entire pinned registry. */
final class PanelRange {
    static final String HELP = "java -jar filing-audit.jar panel-range REGISTRY.csv REGISTRY_SHA256 PDF_ROOT FIRST LAST STOP";
    private static final int MAX_REGISTRY = 20_000_000;

    private PanelRange() {}

    private static int number(String value) {
        if (!value.matches("[1-9][0-9]*")) throw new IllegalArgumentException();
        return Integer.parseInt(value);
    }

    private static void directory(Path path) throws IOException {
        if (path == null || !path.isAbsolute() || !path.toRealPath().equals(path)
                || !Files.isDirectory(path, LinkOption.NOFOLLOW_LINKS)) throw new IOException();
    }

    private static void requireClear(List<Path> stops) throws IOException {
        for (var stop : stops) {
            if (!Files.isDirectory(stop.getParent(), LinkOption.NOFOLLOW_LINKS)
                    || !Files.notExists(stop, LinkOption.NOFOLLOW_LINKS)) throw new IOException();
        }
    }

    static int run(String[] args, PrintStream out, PrintStream err) {
        if (args.length == 2 && "--help".equals(args[1])) { out.println(HELP); return 0; }
        if (args.length != 7) { err.println(HELP); return 2; }
        try {
            var registry = Path.of(args[1]);
            String hash = args[2];
            var root = Path.of(args[3]);
            int first = number(args[4]), last = number(args[5]);
            var stop = Path.of(args[6]);
            if (first > last || !hash.matches("[0-9a-f]{64}")) throw new IllegalArgumentException();
            directory(stop.getParent());
            directory(registry.getParent());
            directory(root);
            var stops = List.of(stop, registry.resolveSibling("STOP"), root.resolve("STOP"));
            requireClear(stops);

            // Parse the same bytes that matched the expected hash. Never reopen the list.
            var rows = Registry.read(AuditValues.sealed(registry, hash, MAX_REGISTRY));
            if (last > rows.size()) throw new IllegalArgumentException();
            long bytes = 0;
            for (int i = first; i <= last; i++) {
                requireClear(stops);
                var result = Audit.check(root, rows.get(i - 1));
                if (!result.status().equals("ok")) {
                    err.printf(Locale.ROOT, "record=%d status=%s%n", i, result.status());
                    return 1;
                }
                bytes = Math.addExact(bytes, result.bytes());
            }
            requireClear(stops);
            out.printf(Locale.ROOT, "registry_sha256=%s registry_rows=%d first=%d last=%d ok=%d bytes=%d%n",
                hash, rows.size(), first, last, last - first + 1, bytes);
            return out.checkError() ? 2 : 0;
        } catch (IOException | UncheckedIOException | IllegalArgumentException | ArithmeticException
                 | SecurityException | UnsupportedOperationException e) {
            err.println("Range not verified. Check the registry, digest, record numbers, paths and STOP files.");
            return 2;
        }
    }
}
