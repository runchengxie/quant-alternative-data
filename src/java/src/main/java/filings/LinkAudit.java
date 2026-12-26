package filings;

import java.io.IOException;
import java.io.PrintStream;
import java.io.UncheckedIOException;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.text.Normalizer;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.FutureTask;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;
import java.util.regex.Pattern;
import org.apache.commons.csv.CSVFormat;

/** Check published page references against a local registry. A name match says nothing about direction. */
final class LinkAudit {
    static final String HELP = "java -jar filing-audit.jar cn-links REGISTRY.csv PDF_ROOT CITATIONS.csv";
    private static final List<String> HEADER = List.of("code","year","url","sha256","page","kind","labels");
    private static final Pattern SPACE = Pattern.compile("[\\s\\p{Z}]+");
    private static final int MAX_TEXT = 2 * 1024 * 1024;

    @FunctionalInterface
    interface PageReader {
        String read(Path file, int page) throws IOException;
    }

    private record Citation(Registry source, int page, boolean context, List<String> terms) {}

    private static String compact(String text) {
        return SPACE.matcher(Normalizer.normalize(text, Normalizer.Form.NFKC)).replaceAll("");
    }

    private static List<Citation> load(Path registry, Path citations) throws IOException {
        var files = new HashMap<String, Registry>();
        for (var item : Registry.read(registry)) files.put(item.url(), item);
        var result = new ArrayList<Citation>();
        var hashes = new HashSet<String>();
        var years = new HashSet<String>();
        var format = CSVFormat.RFC4180.builder().setHeader().setSkipHeaderRecord(true).get();
        try (var reader = Files.newBufferedReader(citations); var parser = format.parse(reader)) {
            if (!parser.getHeaderNames().equals(HEADER)) throw new IllegalArgumentException("Invalid citation header");
            for (var row : parser) {
                String error = "Invalid citation " + row.getRecordNumber();
                if (!row.isConsistent()) throw new IllegalArgumentException(error);
                var file = files.remove(row.get("url"));
                if (file == null || !file.code().equals(row.get("code")) || !file.year().equals(row.get("year"))
                        || !file.expected().equals(row.get("sha256")) || !hashes.add(file.expected())
                        || !years.add(file.code() + "/" + file.year())) {
                    throw new IllegalArgumentException(error + " (unknown, ambiguous or repeated source)");
                }
                boolean context = row.get("kind").equals("context");
                if ((!context && !row.get("kind").equals("links")) || !row.get("page").matches("[1-9][0-9]{0,3}")) {
                    throw new IllegalArgumentException(error);
                }
                var terms = new ArrayList<String>();
                for (var item : row.get("labels").split("\\|", -1)) {
                    String term = compact(item);
                    if (term.isEmpty() || terms.contains(term)) throw new IllegalArgumentException(error);
                    terms.add(term);
                }
                result.add(new Citation(file, Integer.parseInt(row.get("page")), context, List.copyOf(terms)));
            }
        }
        if (result.isEmpty()) throw new IllegalArgumentException("No citations");
        return result;
    }

    static String extract(Path file, int page) throws IOException {
        String n = Integer.toString(page);
        Process proc = new ProcessBuilder("pdftotext", "-layout", "-f", n, "-l", n, "-enc", "UTF-8",
                file.toString(), "-").redirectError(ProcessBuilder.Redirect.DISCARD).start();
        try {
            // The reader owns the stream. On timeout, kill the child before closing a blocked reader.
            var text = new FutureTask<>(() -> {
                try (var output = proc.getInputStream()) {
                    return output.readNBytes(MAX_TEXT + 1);
                }
            });
            Thread.startVirtualThread(text);
            byte[] bytes = text.get(45, TimeUnit.SECONDS);
            if (bytes.length > MAX_TEXT || !proc.waitFor(5, TimeUnit.SECONDS) || proc.exitValue() != 0) {
                throw new IOException("Page could not be extracted");
            }
            return StandardCharsets.UTF_8.newDecoder().decode(ByteBuffer.wrap(bytes)).toString();
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new IOException("Page check interrupted", e);
        } catch (TimeoutException | ExecutionException e) {
            throw new IOException("Page read failed", e);
        } finally {
            if (proc.isAlive()) proc.destroyForcibly();
        }
    }

    static int run(String[] args, PrintStream out, PrintStream err, PageReader read) {
        if (args.length == 2 && args[1].equals("--help")) {
            out.println(HELP);
            return 0;
        }
        if (args.length != 4) {
            err.println(HELP);
            return 2;
        }
        try {
            var root = Path.of(args[2]).toRealPath();
            var rows = load(Path.of(args[1]), Path.of(args[3]));
            int links = 0, context = 0, missing = 0;
            for (var row : rows) {
                var file = row.source();
                var result = Audit.check(root, file);
                if (!result.status().equals("ok") || result.bytes() <= 0) {
                    throw new IOException("Could not verify filing " + file.id());
                }
                String page = compact(read.read(root.resolve(file.relative()), row.page()));
                if (page.isEmpty()) throw new IOException("No text on cited page of " + file.id());
                if (row.context()) context += row.terms().size();
                else links += row.terms().size();
                for (int i = 0; i < row.terms().size(); i++) {
                    if (page.contains(row.terms().get(i))) continue;
                    missing++;
                    err.printf("missing id=%s page=%d label=%d%n", file.id(), row.page(), i + 1);
                }
            }
            out.printf("files=%d links=%d context=%d missing=%d%n", rows.size(), links, context, missing);
            if (out.checkError()) throw new IOException("Cannot write citation check output");
            return missing == 0 ? 0 : 1;
        } catch (IOException | UncheckedIOException | IllegalArgumentException e) {
            err.println("Citation check failed: " + e.getMessage());
            return 2;
        }
    }
}
