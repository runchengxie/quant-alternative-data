package filings.us;

import java.io.IOException;
import java.io.PrintStream;
import java.io.UncheckedIOException;
import java.nio.file.Path;
import java.time.DateTimeException;

/** Offline entry point. Preserve exit status and discard incomplete output on failure. */
public final class Vintages {
    private Vintages() {}

    public static final String HELP = """
            java -jar filing-audit.jar us-snapshot SIMFIN_CSV_FOLDER
            java -jar filing-audit.jar us-sec FILING_INDEX.csv COMPANYFACTS_FOLDER [--cash]
            java -jar filing-audit.jar us-sec FILING_INDEX.csv SEC_BULK_FOLDER --bulk-cash
            """;

    public static int run(String[] args, PrintStream out, PrintStream err) {
        try {
            if (args.length == 2 && args[1].equals("--help")) {
                out.print(HELP);
            } else if (args.length == 2 && args[0].equals("us-snapshot")) {
                Snapshot.run(Path.of(args[1]), out);
            } else if (args.length == 4 && args[0].equals("us-sec") && args[3].equals("--bulk-cash")) {
                SecPanel.bulk(Path.of(args[1]), Path.of(args[2]), out);
            } else if ((args.length == 3 || args.length == 4 && args[3].equals("--cash"))
                    && args[0].equals("us-sec")) {
                SecPanel.run(Path.of(args[1]), Path.of(args[2]), out, args.length == 4);
            } else {
                err.print(HELP);
                return 2;
            }
            if (out.checkError()) throw new IOException("Cannot write output");
            return 0;
        } catch (IOException | UncheckedIOException | IllegalArgumentException | DateTimeException e) {
            err.println("US input error: " + e.getMessage());
            return 2;
        }
    }
}
