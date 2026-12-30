package filings.us;

import static filings.us.PairFilings.*;

import com.fasterxml.jackson.core.JsonFactory;
import com.fasterxml.jackson.core.JsonGenerator;
import filings.AuditValues;
import filings.model.ProfitPairs;
import java.io.IOException;
import java.io.PrintStream;
import java.io.UncheckedIOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.DateTimeException;
import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;

/** Reconcile missing members and score only a later verification of the original matches. */
public final class PairGaps {
    private PairGaps() {}
    public static final String HELP =
            "java -jar filing-audit.jar us-pair-gaps PRIVATE.csv INDEX.csv BULK_DIR STOP";
    static final List<String> REASONS=List.of("known","missing","outside_window","ambiguous","non_xbrl",
            "conflict","neither","profit","assets","nonpositive");

    static int score(Long a,Long b) {
        if (a==null) return b==null ? 5 : 3;
        if (b==null) return 4;
        return a.equals(b) ? 2 : a>b ? 0 : 1;
    }

    private static void add(List<Integer> counts,int i) {
        if (i<0) throw new IllegalArgumentException("Unknown audit category");
        counts.set(i,counts.get(i)+1);
    }

    static void mark(List<Integer> counts,int flags) {
        boolean reg=(flags & REGISTRATION)!=0, exchange=(flags & LISTING)!=0;
        add(counts,0);
        if (reg) add(counts,1);
        if (exchange) add(counts,2);
        if (reg && exchange) add(counts,3);
        if ((flags & DELAY)!=0) add(counts,4);
        if ((flags & SHIFT)!=0) add(counts,5);
        if ((flags & FOREIGN)!=0) add(counts,6);
    }

    static List<Integer> zeros(int n) {
        return new ArrayList<>(Collections.nCopies(n,0));
    }

    private static String key(String cik,Member m) {
        var a=m.may();
        var b=m.august();
        return String.join("|",cik,a.reason(),String.valueOf(a.profit()),b.reason(),String.valueOf(b.profit()),
                           String.valueOf(m.flags()),m.accession());
    }

    static Map<String,Object> annual(int year,List<ProfitPairs.Pair> pairs,Map<Key,Member> lookup) {
        var may=zeros(6);
        var august=zeros(6);
        var reasons=zeros(REASONS.size());
        var late=zeros(REASONS.size());
        var known=zeros(7);
        var missing=zeros(7);
        var absent=zeros(7);
        var proofs=new ArrayList<String>();
        for (var pair:pairs) {
            if (pair.year()!=year) continue;
            var a=lookup.get(new Key(pair.cash().cik(),year+1));
            var b=lookup.get(new Key(pair.peer().cik(),year+1));
            if (a==null || b==null || !Objects.equals(a.may().profit(),pair.cash().expected())
                    || !Objects.equals(b.may().profit(),pair.peer().expected()))
                throw new IllegalArgumentException("Incorrect frozen label");
            for (var member:List.of(a,b)) {
                var why=member.may().reason();
                add(reasons,REASONS.indexOf(why));
                if (why.equals("outside_window")) add(late,REASONS.indexOf(member.august().reason()));
                else if (!member.may().equals(member.august()))
                    throw new IllegalArgumentException("Extension changed a fixed result");
                mark(why.equals("known")?known:missing,member.flags());
                if (why.equals("missing")) mark(absent,member.flags());
            }
            int original=score(a.may().profit(),b.may().profit());
            int extended=score(a.august().profit(),b.august().profit());
            add(may,original);
            add(august,extended);
            proofs.add(year+"|"+key(pair.cash().cik(),a)+"|"+key(pair.peer().cik(),b)+"|"+original+"|"+extended);
        }
        var r=new LinkedHashMap<String,Object>();
        r.put("year", year);
        r.put("may",may);
        r.put("august",august);
        r.put("reasons",reasons);
        r.put("late",late);
        r.put("known",known);
        r.put("unresolved",missing);
        r.put("absent",absent);
        r.put("ledger",AuditValues.signature(proofs.stream()));
        return r;
    }

    public static int run(String[] args, PrintStream out, PrintStream err) {
        if (args.length==2 && args[1].equals("--help")) { out.println(HELP); return 0; }
        if (args.length!=5) { err.println(HELP); return 2; }
        try {
            var stop=Path.of(args[4]);
            if (Files.exists(stop)) throw new IOException("Stop requested");
            var pairs=ProfitPairs.usPairs(Path.of(args[1]));
            if (pairs.size()!=1618) throw new IllegalArgumentException("Changed pair count");
            var lookup=PairFilings.read(pairs,Path.of(args[2]),Path.of(args[3]),stop);
            var report=new ArrayList<Map<String,Object>>();
            for (int year=2019;year<=2024;year++) report.add(annual(year,pairs,lookup));
            try (var json=new JsonFactory().createGenerator(out)) {
                json.disable(JsonGenerator.Feature.AUTO_CLOSE_TARGET);
                AuditValues.write(json,report);
            }
            return out.checkError() ? 1 : 0;
        } catch (IOException | UncheckedIOException | IllegalArgumentException | DateTimeException | ArithmeticException e) {
            err.println("Check the pinned US archives, selected filings and pair audit. "+e.getClass().getSimpleName());
            return 2;
        }
    }
}
