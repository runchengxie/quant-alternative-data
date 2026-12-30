package filings.us;

import static filings.AuditValues.sealed;
import static filings.AuditValues.signature;
import static filings.us.CompanyFacts.fields;

import com.fasterxml.jackson.core.JsonParser;
import com.fasterxml.jackson.core.JsonToken;
import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.DateTimeException;
import java.time.LocalDate;
import java.time.OffsetDateTime;
import java.time.ZoneId;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.HexFormat;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.regex.Pattern;
import java.util.zip.ZipFile;
import org.apache.commons.csv.CSVFormat;

/** Check each accession against the submission archive, including filers outside the XBRL sample. */
public final class SubmissionLinks {
    private SubmissionLinks() {}

    /** Only these fixed explanations can be shown to an operator. Never echo a row or a path. */
    public static final class SubmissionProblem extends IOException {
        private SubmissionProblem(String message) { super(message); }
    }
    private static final String BULK = "a3f5e97bb05caab17a1c88096d2521495ad611174edcb1ae7a42cc9d0b8cb39d";
    static final String INDEX = "c8f7c463492cb4394c184a32946607f8d5dc5238e8aa1bdae84cab083a0b5c67";
    private static final String ASSETS = "5c423da8046ee04041688ae3322117b0bc898ebcbc48257934a88fa53181e0d7";
    private static final String PLACEHOLDER = "34ce53d7a045adf69febfc1b1e864ca1fb0733b7230d35ef84c5f310f77d46fd";
    private static final String URL = "https://www.sec.gov/Archives/edgar/daily-index/bulkdata/submissions.zip";
    private static final Pattern NAME = Pattern.compile("CIK([0-9]{10})(-submissions-[0-9]+)?\\.json");
    private static final Pattern DAY = Pattern.compile("(?!0000)[0-9]{4}-[0-9]{2}-[0-9]{2}");
    private static final Pattern ACCEPTED = Pattern.compile(
            DAY.pattern()+"T[0-9]{2}:[0-9]{2}:[0-9]{2}(\\.[0-9]{1,6})?Z");
    private static final ZoneId EASTERN = ZoneId.of("America/New_York");
    private static final Set<String> FIELDS = Set.of(
            "accessionNumber","form","filingDate","reportDate","acceptanceDateTime");

    record Release(String form, String end, String filed, String accepted) {
        LocalDate publicDay() {
            if (!form.equals("10-K") || !DAY.matcher(end).matches() || !DAY.matcher(filed).matches()
                    || !ACCEPTED.matcher(accepted).matches()) return null;
            try {
                var close=LocalDate.parse(end);
                var day=LocalDate.parse(filed);
                var eastern=OffsetDateTime.parse(accepted).atZoneSameInstant(EASTERN).toLocalDate();
                if (!day.isAfter(close) || !eastern.isAfter(close)) return null;
                return day.isAfter(eastern) ? day : eastern;
            } catch (DateTimeException invalid) {
                return null;
            }
        }
    }
    record Row(String cik, Release date) {
        String line(String accession) {
            return String.join("|",accession,cik,date.form(),date.end(),date.filed(),date.accepted());
        }
    }
    record Scan(Map<String,Object> counts, Map<String,Set<Row>> rows, Set<String> unresolved) {}
    private record PageRow(String page, String accession, Row row) {}
    public record Clocks(Map<String,LocalDate> first, Set<String> conflicts, Set<String> multiple) {}
    public record Result(Map<String,Object> archive, Clocks clocks) {}

    private static final class Document {
        private final String cik;
        private final boolean history;
        private final Map<String,List<String>> columns=new HashMap<>();
        private boolean matched, listed;

        Document(String cik, boolean history) { this.cik=cik; this.history=history; }

        private void column(JsonParser p, String key) throws IOException {
            if (!FIELDS.contains(key)) return;
            if (!p.isExpectedStartArrayToken()) throw new SubmissionProblem("Expected submissions array");
            var values=new ArrayList<String>();
            while (p.nextToken()!=JsonToken.END_ARRAY) {
                if (!p.hasToken(JsonToken.VALUE_STRING)) throw new SubmissionProblem("Expected SEC text field");
                values.add(p.getText());
            }
            columns.put(key,values);
        }

        private void files(JsonParser p, Set<String> pages) throws IOException {
            if (!p.isExpectedStartArrayToken()) throw new SubmissionProblem("Missing history array");
            listed=true;
            while (p.nextToken()!=JsonToken.END_ARRAY) {
                int before=pages.size();
                fields(p,k -> {
                    if (!k.equals("name")) return;
                    String name=p.getText();
                    if (!NAME.matcher(name).matches() || !name.startsWith("CIK"+cik+"-") || !pages.add(name))
                        throw new SubmissionProblem("Invalid SEC history reference");
                });
                if (pages.size()!=before+1) throw new SubmissionProblem("Missing page name");
            }
        }

        private void read(JsonParser p, Set<String> pages) throws IOException {
            p.nextToken();
            fields(p,key -> {
                if (key.equals("cik")) {
                    String owner=p.getText();
                    if (owner.length()>10 || owner.isBlank() || !("0".repeat(10-owner.length())+owner).equals(cik))
                        throw new SubmissionProblem("Inconsistent SEC company identifier");
                    matched=true;
                } else if (history) column(p,key);
                else if (key.equals("filings")) fields(p,k -> {
                    if (k.equals("recent")) fields(p,n -> column(p,n));
                    if (k.equals("files")) files(p,pages);
                });
            });
            if (p.nextToken()!=null || !history && (!matched || !listed) || !columns.keySet().equals(FIELDS))
                throw new SubmissionProblem("Incomplete SEC submission document");
            int count=columns.get("accessionNumber").size();
            for (var values:columns.values()) if (values.size()!=count) throw new SubmissionProblem("Uneven columns");
        }

        private Release at(int i) {
            return new Release(columns.get("form").get(i),columns.get("reportDate").get(i),
                    columns.get("filingDate").get(i),columns.get("acceptanceDateTime").get(i));
        }
    }

    static Scan scan(ZipFile file, Set<String> targets, Path stop) throws IOException {
        var seen=new HashSet<String>();
        var pages=new HashSet<String>();
        var expected=new HashSet<String>();
        var historyRows=new ArrayList<PageRow>();
        var rows=new HashMap<String,Set<Row>>();
        int duplicates=0, other=0;
        for (var entries=file.entries(); entries.hasMoreElements();) {
            if (seen.size()%1000==0 && Files.exists(stop)) throw new SubmissionProblem("Stopped by operator");
            var entry=entries.nextElement();
            String name=entry.getName();
            var owner=NAME.matcher(name);
            if (!seen.add(name) || entry.getSize()>64L*1024*1024)
                throw new SubmissionProblem("Unexpected or repeated archive member");
            if (name.equals("placeholder.txt") && entry.getSize()==16) {
                try (var in=file.getInputStream(entry)) {
                    var sha=CompanyFacts.digest().digest(in.readNBytes(17));
                    if (!PLACEHOLDER.equals(HexFormat.of().formatHex(sha))) throw new SubmissionProblem("Bad placeholder");
                }
                other++;
                continue;
            }
            if (!owner.matches()) throw new SubmissionProblem("Expected a submission file");
            boolean history=owner.group(2)!=null;
            if (history) pages.add(name);
            var doc=new Document(owner.group(1),history);
            try (var in=file.getInputStream(entry); var p=CompanyFacts.JSON.createParser(in)) {
                doc.read(p,expected);
            }
            var keys=doc.columns.get("accessionNumber");
            for (int i=0; i<keys.size(); i++) {
                String a=keys.get(i);
                if (!targets.contains(a)) continue;
                var row=new Row(doc.cik,doc.at(i));
                if (history) historyRows.add(new PageRow(name,a,row));
                else if (!rows.computeIfAbsent(a,k->new HashSet<>()).add(row)) duplicates++;
            }
        }
        if (!pages.containsAll(expected)) throw new SubmissionProblem("Missing historical page");
        for (var h:historyRows) {
            if (expected.contains(h.page()) && !rows.computeIfAbsent(h.accession(),k->new HashSet<>()).add(h.row()))
                duplicates++;
        }
        if (targets.isEmpty() || !rows.keySet().equals(targets)) throw new SubmissionProblem("Missing anchor accession");
        int repeats=0, unique=0;
        var unresolved=new HashSet<String>();
        for (var h:historyRows) {
            if (expected.contains(h.page())) continue;
            if (rows.get(h.accession()).contains(h.row())) repeats++;
            else {
                unique++;
                unresolved.add(h.accession());
            }
        }
        var digest=signature(rows.entrySet().stream().flatMap(e -> e.getValue().stream().map(r -> r.line(e.getKey()))));
        var checks=new HashMap<String,Object>();
        checks.put("files",seen.size());
        checks.put("companies",seen.size()-pages.size()-other);
        checks.put("pages",pages.size());
        checks.put("other",other);
        checks.put("orphan",pages.size()-expected.size());
        checks.put("missing",0);
        checks.put("duplicates",duplicates);
        checks.put("digest",digest);
        checks.put("orphan_repeats",repeats);
        checks.put("orphan_unique",unique);
        checks.put("unlisted",signature(unresolved.stream()));
        return new Scan(checks,rows,unresolved);
    }

    static Clocks clocks(Scan scan, Map<String,Set<String>> candidates) {
        var first=new HashMap<String,LocalDate>();
        var conflicts=new HashSet<String>();
        var multiple=new HashSet<String>();
        candidates.forEach((key,issuers) -> {
            var owners=new HashSet<String>();
            var versions=new HashSet<Release>();
            if (scan.unresolved().contains(key)) conflicts.addAll(issuers);
            for (var row:scan.rows().get(key)) {
                owners.add(row.cik());
                versions.add(row.date());
            }
            if (!owners.containsAll(issuers)) throw new IllegalArgumentException("Missing anchor issuer");
            if (owners.size()<2) return;
            multiple.add(key);
            LocalDate day=versions.size()==1 ? versions.iterator().next().publicDay() : null;
            if (day==null) conflicts.addAll(issuers);
            else for (var cik:issuers) first.merge(cik,day,(a,b)->a.isBefore(b) ? a : b);
        });
        conflicts.forEach(first::remove);
        return new Clocks(first,conflicts,multiple);
    }

    private static Map<String,Set<String>> anchors(Path source, String digest, String key, String value)
            throws IOException {
        var data=sealed(source,digest,32*1024*1024);
        var format=CSVFormat.RFC4180.builder().setHeader().setSkipHeaderRecord(true).get();
        var result=new HashMap<String,Set<String>>();
        try (var in=new InputStreamReader(new ByteArrayInputStream(data),StandardCharsets.UTF_8);
             var rows=format.parse(in)) {
            for (var row:rows) if (row.get(key).equals(value))
                result.computeIfAbsent(row.get("accession"),k->new HashSet<>()).add(row.get("cik"));
        }
        return result;
    }

    static Path verified(Path folder) throws IOException {
        if (!folder.toRealPath().equals(folder)) throw new SubmissionProblem("Expected a canonical folder");
        var file=folder.resolve("submissions.zip");
        if (!BULK.equals(CompanyFacts.receipt(folder.resolve("submissions.meta"),file,URL).get("sha256")))
            throw new SubmissionProblem("Unexpected SEC snapshot");
        BulkFacts.checksum(file,BULK);
        return file;
    }

    /** Read every retained page for the selected CIKs, even an unlisted older page. */
    static Map<String,Map<String,Release>> histories(ZipFile file, Set<String> wanted, Set<String> forms,
                                                     Path stop) throws IOException {
        var result = new HashMap<String,Map<String,Release>>();
        var owners = new HashSet<String>();
        var seen = new HashSet<String>();
        var expected = new HashSet<String>();
        for (var entries=file.entries(); entries.hasMoreElements();) {
            var entry=entries.nextElement();
            var name=entry.getName();
            var owner=NAME.matcher(name);
            if (!owner.matches() || !wanted.contains(owner.group(1))) continue;
            if (Files.exists(stop)) throw new SubmissionProblem("Stopped by operator");
            if (!seen.add(name) || entry.getSize()<1 || entry.getSize()>64L*1024*1024)
                throw new SubmissionProblem("Invalid selected history");
            var cik=owner.group(1);
            var history=owner.group(2)!=null;
            if (!history) owners.add(cik);
            var doc=new Document(cik,history);
            try (var in=file.getInputStream(entry); var p=CompanyFacts.JSON.createParser(in)) {
                doc.read(p,expected);
            }
            var keys=doc.columns.get("accessionNumber");
            var rows=result.computeIfAbsent(cik,k->new HashMap<>());
            for (int i=0;i<keys.size();i++) {
                var value=doc.at(i);
                if (!forms.contains(value.form())) continue;
                var prior=rows.putIfAbsent(keys.get(i),value);
                if (prior!=null && !prior.equals(value))
                    throw new SubmissionProblem("Conflicting history for a selected company");
            }
        }
        if (!owners.equals(wanted) || !seen.containsAll(expected))
            throw new SubmissionProblem("Incomplete selected histories");
        return result;
    }

    public static Result read(Path folder,Path index,Path coverage,Path stop) throws IOException {
        var candidates=anchors(index,INDEX,"form","10-K");
        var assets=anchors(coverage,ASSETS,"state","matched");
        var targets=new HashSet<>(candidates.keySet());
        targets.addAll(assets.keySet());
        var file=verified(folder);
        try (var archive=new ZipFile(file.toFile())) {
            var found=scan(archive,targets,stop);
            return new Result(found.counts(),clocks(found,candidates));
        }
    }
}
