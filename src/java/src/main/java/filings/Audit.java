package filings;

import filings.cash.CashAccounts;
import filings.inventory.InventoryAudit;
import filings.inventory.InventoryResults;
import filings.inventory.InventoryMix;
import filings.cash.CashForecast;
import filings.cash.JointReports;
import filings.cash.CashPrices;
import filings.kr.KoreaCash;
import filings.kr.KoreaAnnual;
import filings.jp.JapanWindow;
import filings.jp.JapanReviews;
import filings.jp.JapanStatements;
import filings.cn.StatementAudit;
import filings.cn.DiscussionAudit;
import filings.exits.ExitAudit;
import filings.exits.NoticeAudit;
import filings.us.Vintages;
import filings.model.ProfitRanks;
import filings.model.ProfitPairs;
import filings.model.ProfitSpreads;
import filings.us.PairGaps;
import filings.rd.AnnualAudit;
import filings.rd.SalesAudit;
import filings.rd.SelectionAudit;
import filings.rd.WindowAudit;
import filings.hk.ReportWindow;
import java.io.IOException;
import java.io.PrintStream;
import java.io.UncheckedIOException;
import java.nio.file.Files;
import java.nio.file.LinkOption;
import java.nio.file.NoSuchFileException;
import java.nio.file.Path;
import java.nio.file.attribute.BasicFileAttributes;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HashSet;
import java.util.HexFormat;
import org.apache.commons.csv.CSVFormat;
import org.apache.commons.csv.CSVPrinter;

public final class Audit {
    private static final String USAGE = "java -jar filing-audit.jar [--panel] REGISTRY.csv PDF_ROOT";

    public static void main(String[] args) {
        System.exit(run(args, System.out, System.err));
    }

    static int run(String[] args, PrintStream out, PrintStream err) {
        if (args.length == 1 && args[0].equals("--help")) {
            out.println(USAGE);
            out.println(PanelRange.HELP);
            out.print(Vintages.HELP);
            out.println(WindowAudit.HELP);
            out.println(AnnualAudit.HELP);
            out.println(SalesAudit.HELP);
            out.println(SelectionAudit.HELP);
            out.println(CashAccounts.HELP);
            out.println(ProfitRanks.HELP);
            out.println(ProfitPairs.HELP);
            out.println(ProfitSpreads.HELP);
            out.println(PairGaps.HELP);
            out.println(InventoryAudit.HELP);
            out.println(InventoryResults.HELP);
            out.println(InventoryMix.HELP);
            out.println(CashForecast.HELP);
            out.println(JointReports.HELP);
            out.println(CashPrices.HELP);
            out.println(KoreaCash.HELP);
            out.println(KoreaAnnual.HELP);
            out.println(JapanWindow.HELP);
            out.println(JapanReviews.HELP);
            out.println(JapanStatements.HELP);
            out.println(ReportWindow.HELP);
            out.println(ExitAudit.HELP);
            out.println(NoticeAudit.HELP);
            out.println(StatementAudit.HELP);
            out.println(DiscussionAudit.HELP);
            out.println(LinkAudit.HELP);
            out.println(GapAudit.HELP);
            return 0;
        }
        if (args.length > 0 && args[0].equals("panel-range")) return PanelRange.run(args,out,err);
        if (args.length > 0 && (args[0].equals("us-snapshot") || args[0].equals("us-sec"))) {
            return Vintages.run(args, out, err);
        }
        if (args.length > 0 && args[0].equals("cn-exits")) return ExitAudit.run(args, out, err);
        if (args.length > 0 && args[0].equals("profit-ranks")) return ProfitRanks.run(args, out, err);
        if (args.length > 0 && args[0].equals("profit-pairs")) return ProfitPairs.run(args, out, err);
        if (args.length > 0 && args[0].equals("profit-spreads")) return ProfitSpreads.run(args, out, err);
        if (args.length > 0 && args[0].equals("us-pair-gaps")) return PairGaps.run(args, out, err);
        if (args.length > 0 && args[0].equals("hk-report-window")) return ReportWindow.run(args, out, err);
        if (args.length > 0 && args[0].equals("inventory-mix")) return InventoryMix.run(args, out, err);
        if (args.length > 0 && args[0].equals("inventory")) return InventoryAudit.run(args, out, err);
        if (args.length > 0 && args[0].equals("inventory-results")) return InventoryResults.run(args, out, err);
        if (args.length > 0 && args[0].equals("cash-prices")) return CashPrices.run(args, out, err);
        if (args.length > 0 && args[0].equals("kr-cash")) return KoreaCash.run(args, out, err);
        if (args.length > 0 && args[0].equals("kr-annual")) return KoreaAnnual.run(args, out, err);
        if (args.length > 0 && args[0].equals("jp-window")) return JapanWindow.run(args, out, err);
        if (args.length > 0 && args[0].equals("jp-reviews")) return JapanReviews.run(args, out, err);
        if (args.length > 0 && args[0].equals("jp-statements")) return JapanStatements.run(args, out, err);
        if (args.length > 0 && args[0].equals("cash-forecast")) return CashForecast.run(args, out, err);
        if (args.length > 0 && args[0].equals("us-joint")) return JointReports.run(args, out, err);
        if (args.length > 0 && args[0].equals("cash-accounts")) return CashAccounts.run(args, out, err);
        if (args.length > 0 && args[0].equals("rd-annual")) return AnnualAudit.run(args, out, err);
        if (args.length > 0 && args[0].equals("rd-sales")) return SalesAudit.run(args, out, err);
        if (args.length > 0 && args[0].equals("rd-selection")) return SelectionAudit.run(args, out, err);
        if (args.length > 0 && args[0].equals("rd-window")) return WindowAudit.run(args, out, err);
        if (args.length > 0 && args[0].equals("cn-notices")) return NoticeAudit.run(args, out, err);
        if (args.length > 0 && args[0].equals("cn-statements")) return StatementAudit.run(args, out, err);
        if (args.length > 0 && args[0].equals("cn-mda")) return DiscussionAudit.run(args, out, err);
        if (args.length > 0 && args[0].equals("cn-links")) return LinkAudit.run(args, out, err, LinkAudit::extract);
        if (args.length > 0 && args[0].equals("cn-gaps")) return GapAudit.run(args, out, err);
        boolean panel = args.length == 3 && args[0].equals("--panel");
        if (!panel && args.length != 2) {
            err.println(USAGE);
            return 2;
        }
        try {
            Path root = Path.of(args[panel ? 2 : 1]).toRealPath();
            if (!Files.isDirectory(root)) throw new IllegalArgumentException("Expected PDF directory");
            var rows = Registry.read(Path.of(args[panel ? 1 : 0]));
            var hashes = new HashSet<String>();
            var years = new HashSet<String>();
            int ok = 0;
            var csv = new CSVPrinter(out, CSVFormat.RFC4180);
            if (panel) csv.printRecord("code", "year", "id", "status", "actual_sha256", "expected_sha256", "bytes");
            else csv.printRecord("code", "year", "id", "status", "actual_sha256");
            for (var row : rows) {
                var result = check(root, row);
                if (panel) {
                    csv.printRecord(row.code(), row.year(), row.id(), result.status(), result.hash(),
                        row.expected(), result.bytes());
                } else csv.printRecord(row.code(), row.year(), row.id(), result.status(), result.hash());
                if (result.status().equals("ok")) {
                    ok++;
                    hashes.add(result.hash());
                    years.add(row.code() + "/" + row.year());
                }
            }
            csv.flush();
            if (out.checkError()) throw new IOException("Cannot write audit output");
            err.printf("rows=%d ok=%d failed=%d distinct_sha256=%d company_years=%d%n",
                rows.size(), ok, rows.size() - ok, hashes.size(), years.size());
            return ok == rows.size() ? 0 : 1;
        } catch (IOException | UncheckedIOException | IllegalArgumentException e) {
            err.println("Audit error: " + e.getMessage());
            return 2;
        }
    }

    record Result(String status, String hash, Long bytes) {
        Result(String status, String hash) { this(status, hash, null); }
    }

    static Result check(Path root, Registry row) {
        Path file = root;
        try {
            int remaining = row.relative().getNameCount();
            for (Path part : row.relative()) {
                file = file.resolve(part);
                var attrs = Files.readAttributes(file, BasicFileAttributes.class, LinkOption.NOFOLLOW_LINKS);
                boolean valid = --remaining == 0 ? attrs.isRegularFile() : attrs.isDirectory();
                if (!valid) return new Result("unsafe", "");
            }
            var digest = MessageDigest.getInstance("SHA-256");
            long bytes = 0;
            try (var stream = Files.newInputStream(file, LinkOption.NOFOLLOW_LINKS)) {
                byte[] buffer = new byte[65536];
                int length;
                while ((length = stream.read(buffer)) != -1) {
                    digest.update(buffer, 0, length);
                    bytes += length;
                }
            }
            String actual = HexFormat.of().formatHex(digest.digest());
            return new Result(actual.equals(row.expected()) ? "ok" : "mismatch", actual, bytes);
        } catch (NoSuchFileException e) {
            return new Result("missing", "");
        } catch (IOException e) {
            return new Result("unreadable", "");
        } catch (NoSuchAlgorithmException e) {
            throw new AssertionError(e);
        }
    }
}
