package filings.kr;

import static filings.AuditValues.sealed;

import filings.AuditValues;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.PrintStream;
import java.nio.file.Files;
import java.nio.file.LinkOption;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;

/** Independent audit from ZIP receipts to the three cash flow comparisons. Private output only. */
public final class KoreaAnnual {
    private KoreaAnnual() {}
    public static final String HELP = "java -jar filing-audit.jar kr-annual ARCHIVE MANIFEST.json STOP";

    static List<Map<String,Object>> scores(Map<Integer,Map<String,Statement>> panel) {
        var rows = KoreaCash.series(panel,true);
        for (var row : rows) row.values().removeIf(java.util.Objects::isNull);
        return rows;
    }

    static Map<String,Object> audit(Path root, Path manifest, Path stop) throws IOException {
        if (!root.toRealPath().equals(root) || !Files.isDirectory(root)) throw new IOException("Check directory");
        var inventory=DartArchive.inventory(sealed(manifest,DartArchive.MANIFEST,65536));
        var years=new ArrayList<Map<String,Object>>();
        var archive=new TreeMap<Integer,Map<String,Statement>>();
        var strict=new TreeMap<Integer,Map<String,Statement>>();
        var uniform=new TreeMap<Integer,Map<String,Statement>>();
        for (int year=2016;year<=2025;year++) {
            var rows=new DartRows();
            for (String table : List.of("BS","CF","PL","CE")) {
                if (Files.exists(stop,LinkOption.NOFOLLOW_LINKS)) throw new IOException("Stopped");
                var period=new DartArchive.Period(year,table);
                DartArchive.scan(DartArchive.verified(root,period,inventory.get(period)),period,rows);
            }
            var data=DartYear.build(year,rows);
            years.add(data.proof());
            archive.put(year,data.archive());
            strict.put(year,data.strict());
            uniform.put(year,data.uniform());
        }
        var result = new LinkedHashMap<String,Object>();
        result.put("years",years);
        result.put("archive",scores(archive));
        result.put("strict",scores(strict));
        result.put("uniform",scores(uniform));
        return result;
    }

    public static int run(String[] args, PrintStream out, PrintStream err) {
        if (args.length==2 && args[1].equals("--help")) {
            out.println(HELP);
            return 0;
        }
        if (args.length!=4) {
            err.println(HELP);
            return 2;
        }
        try {
            var data = audit(Path.of(args[1]),Path.of(args[2]),Path.of(args[3]));
            var bytes = new ByteArrayOutputStream();
            try (var g=DartArchive.JSON.createGenerator(bytes)) {
                AuditValues.write(g,data);
            }
            bytes.writeTo(out);
            out.println();
            return out.checkError() ? 1 : 0;
        } catch (IOException | RuntimeException failure) {
            err.println("Korean annual check stopped. Check local receipts, statements and STOP file.");
            return 1;
        }
    }
}
