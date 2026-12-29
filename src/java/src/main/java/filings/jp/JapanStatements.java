package filings.jp;

import static filings.jp.JapanWindow.require;

import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.io.PrintStream;
import java.math.BigInteger;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.HexFormat;
import java.util.List;
import java.util.Map;
import java.util.zip.ZipInputStream;
import javax.xml.XMLConstants;
import javax.xml.parsers.DocumentBuilderFactory;
import org.apache.commons.csv.CSVFormat;
import org.apache.commons.csv.CSVPrinter;
import org.w3c.dom.Element;
import org.w3c.dom.Node;
import org.xml.sax.helpers.DefaultHandler;

/** Strict reader for the pilot's EDINET-generated instance, limited to three current J-GAAP facts. */
public final class JapanStatements {
    public static final String HELP = "java -jar filing-audit.jar jp-statements PILOT.csv REPORT_DIR";
    static final String EDINET = "http://disclosure.edinet-fsa.go.jp";
    static final String X = "http://www.xbrl.org/2003/instance";
    static final String DIM = "http://xbrl.org/2006/xbrldi";
    static final String FILING = "FilingDateInstant";
    static final List<String> HEADER = List.of("doc","issuer","start","end","filed","size","sha256");

    record Report(String doc, String issuer, String start, String end, String filed) {
        Report {
            require(doc.matches("[A-Z0-9]{8}") && issuer.matches("E[0-9]{5}")
                    && !LocalDate.parse(start).isAfter(LocalDate.parse(end))
                    && !LocalDate.parse(end).isAfter(LocalDate.parse(filed)));
        }
    }

    record Fact(BigInteger value, String decimals) {}
    record Statement(String standard, boolean consolidated, Fact assets, Fact profit, Fact cash) {
        void write(Report report, CSVPrinter csv) throws IOException {
            csv.print(report.doc());
            csv.print(standard);
            csv.print(consolidated);
            for (var fact : new Fact[]{assets,profit,cash}) {
                csv.print(fact==null ? null : fact.value());
                csv.print(fact==null ? null : fact.decimals());
            }
            csv.println();
        }
    }

    final Map<String,Element> contexts = new HashMap<>();
    final Map<String,List<Element>> facts = new HashMap<>();
    final Map<String,Element> units = new HashMap<>();

    private static String tag(Element e, String ns, String kind) {
        String prefix = e.getPrefix();
        require(ns!=null && ns.matches("http://disclosure\\.edinet-fsa\\.go\\.jp/taxonomy/"
                + kind + "/[0-9]{4}-[0-9]{2}-[0-9]{2}/" + kind + "_cor")
                && (kind+"_cor").equals(prefix));
        return e.getLocalName();
    }

    static List<Element> elements(Element parent) {
        var list = new ArrayList<Element>();
        for (Node n=parent.getFirstChild(); n!=null; n=n.getNextSibling())
            if (n instanceof Element element) list.add(element);
        return list;
    }

    static Element one(Element parent, String ns, String name) {
        var found = elements(parent).stream().filter(e -> ns.equals(e.getNamespaceURI())
                && name.equals(e.getLocalName())).toList();
        require(found.size()==1);
        return found.getFirst();
    }

    JapanStatements(byte[] xml) throws Exception {
        var factory = DocumentBuilderFactory.newDefaultNSInstance();
        factory.setFeature(XMLConstants.FEATURE_SECURE_PROCESSING,true);
        factory.setFeature("http://apache.org/xml/features/disallow-doctype-decl",true);
        factory.setXIncludeAware(false);
        factory.setExpandEntityReferences(false);
        factory.setAttribute(XMLConstants.ACCESS_EXTERNAL_DTD,"");
        factory.setAttribute(XMLConstants.ACCESS_EXTERNAL_SCHEMA,"");
        var builder = factory.newDocumentBuilder();
        builder.setErrorHandler(new DefaultHandler());
        var root = builder.parse(new ByteArrayInputStream(xml)).getDocumentElement();
        require(X.equals(root.getNamespaceURI()) && "xbrl".equals(root.getLocalName()));
        for (var e : elements(root)) {
            String ns = e.getNamespaceURI(), name = e.getLocalName();
            if (X.equals(ns)) {
                if ("context".equals(name)) require(contexts.putIfAbsent(e.getAttribute("id"),e)==null);
                if ("unit".equals(name)) require(units.putIfAbsent(e.getAttribute("id"),e)==null);
            } else if ("jpdei_cor".equals(e.getPrefix()) || "jppfs_cor".equals(e.getPrefix())) {
                String kind = "jpdei_cor".equals(e.getPrefix()) ? "jpdei" : "jppfs";
                String key = kind + ":" + tag(e,ns,kind) + "/" + e.getAttribute("contextRef");
                facts.computeIfAbsent(key, ignored -> new ArrayList<>()).add(e);
            }
        }
    }

    void context(Report r, String id, boolean standalone, boolean duration) {
        Element context = contexts.get(id);
        require(context!=null && elements(context).size()==(standalone?3:2));
        var entity = one(context,X,"entity");
        var identifier = one(entity,X,"identifier");
        require(elements(entity).size()==1 && EDINET.equals(identifier.getAttribute("scheme"))
                && (r.issuer()+"-000").equals(identifier.getTextContent()));
        var period = one(context,X,"period");
        if (duration) {
            require(elements(period).size()==2 && r.start().equals(one(period,X,"startDate").getTextContent())
                    && r.end().equals(one(period,X,"endDate").getTextContent()));
        } else {
            String date = id.equals(FILING) ? r.filed():r.end();
            require(elements(period).size()==1 && date.equals(one(period,X,"instant").getTextContent()));
        }
        if (standalone) {
            var scenario = one(context,X,"scenario");
            var member = one(scenario,DIM,"explicitMember");
            tagNamespace(member.lookupNamespaceURI("jppfs_cor"));
            require(elements(scenario).size()==1 &&
                    "jppfs_cor:ConsolidatedOrNonConsolidatedAxis".equals(member.getAttribute("dimension")) &&
                    "jppfs_cor:NonConsolidatedMember".equals(member.getTextContent()));
        }
    }

    static void tagNamespace(String ns) {
        require(ns!=null && ns.matches("http://disclosure\\.edinet-fsa\\.go\\.jp/taxonomy/"
                + "jppfs/[0-9]{4}-[0-9]{2}-[0-9]{2}/jppfs_cor"));
    }

    String dei(String name) {
        var set = facts.get("jpdei:"+name+"DEI/"+FILING);
        require(set!=null && set.size()==1 && !nil(set.getFirst()));
        return set.getFirst().getTextContent().strip();
    }

    static boolean nil(Element fact) {
        var flag = fact.getAttributeNS(XMLConstants.W3C_XML_SCHEMA_INSTANCE_NS_URI,"nil");
        require(List.of("","false","true","0","1").contains(flag));
        return "true".equals(flag) || "1".equals(flag);
    }

    Fact amount(String name, String context) {
        var current = facts.getOrDefault("jppfs:"+name+"/"+context,List.of());
        Fact result = null;
        for (var fact : current) {
            String precision = fact.getAttribute("decimals");
            require(!nil(fact) && "JPY".equals(fact.getAttribute("unitRef"))
                    && precision.matches("-?[0-9]{1,2}") && elements(fact).isEmpty());
            String value = fact.getTextContent().strip();
            require(value.matches("[+-]?[0-9]{1,30}"));
            var next = new Fact(new BigInteger(value),precision);
            require(result==null || result.equals(next));
            result = next;
        }
        return result;
    }

    Statement decode(Report r) {
        context(r,FILING,false,false);
        require(r.issuer().equals(dei("EDINETCode")) && r.start().equals(dei("CurrentFiscalYearStartDate"))
                && r.end().equals(dei("CurrentFiscalYearEndDate")) && "false".equals(dei("AmendmentFlag")));
        String standard = dei("AccountingStandards");
        String consolidated = dei("WhetherConsolidatedFinancialStatementsArePrepared");
        require(List.of("Japan GAAP","IFRS","US GAAP").contains(standard)
                && ("true".equals(consolidated) || "false".equals(consolidated)));
        boolean group = "true".equals(consolidated);
        if (!"Japan GAAP".equals(standard)) return new Statement(standard,group,null,null,null);
        var jpy = units.get("JPY");
        require(jpy!=null && elements(jpy).size()==1);
        var measure = one(jpy,X,"measure");
        require("iso4217:JPY".equals(measure.getTextContent()) &&
                "http://www.xbrl.org/2003/iso4217".equals(measure.lookupNamespaceURI("iso4217")));
        String suffix = group? "":"_NonConsolidatedMember";
        String instant = "CurrentYearInstant"+suffix, duration = "CurrentYearDuration"+suffix;
        context(r,instant,!group,false);
        context(r,duration,!group,true);
        Fact assets = amount("Assets",instant);
        require(assets==null || assets.value().signum()>0);
        return new Statement(standard,group,assets,amount("ProfitLoss",duration),
                amount("NetCashProvidedByUsedInOperatingActivities",duration));
    }

    static byte[] instance(byte[] zipped, Report r) throws IOException {
        byte[] found = null;
        var names = new HashSet<String>();
        int total = 0;
        try (var zip = new ZipInputStream(new ByteArrayInputStream(zipped))) {
            for (var item=zip.getNextEntry(); item!=null; item=zip.getNextEntry()) {
                var name = item.getName();
                require(!name.startsWith("/") && !name.contains("\\") && !name.contains("../")
                        && names.add(name) && names.size()<=1024);
                var bytes = zip.readNBytes(8_388_609);
                total += bytes.length;
                require(bytes.length<=8_388_608 && total<=67_108_864);
                if (name.startsWith("XBRL/PublicDoc/") && name.endsWith(".xbrl")) {
                    require(found==null && name.contains("_"+r.issuer()+"-") && name.contains("_"+r.end()+"_"));
                    found = bytes;
                }
            }
        }
        require(found!=null);
        return found;
    }

    static void audit(Path manifest, Path folder, CSVPrinter csv) throws Exception {
        JapanWindow.file(manifest,100_000);
        var ids = new HashSet<String>();
        try (var reader = Files.newBufferedReader(manifest);
             var rows = CSVFormat.DEFAULT.builder().setHeader().setSkipHeaderRecord(true).get().parse(reader)) {
            require(rows.getHeaderNames().equals(HEADER));
            csv.printRecord("doc","standard","consolidated","assets","assets_decimals",
                            "profit","profit_decimals","cash","cash_decimals");
            for (var row : rows) {
                require(row.isConsistent());
                var r = new Report(row.get("doc"),row.get("issuer"),row.get("start"),
                                   row.get("end"),row.get("filed"));
                require(ids.add(r.doc()) && ids.size()<=99);
                Path path = folder.resolve(r.doc()+".zip");
                JapanWindow.file(path,16_777_216);
                var blob = Files.readAllBytes(path);
                require(blob.length==Integer.parseInt(row.get("size")) && row.get("sha256").equals(
                        HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(blob))));
                new JapanStatements(instance(blob,r)).decode(r).write(r,csv);
            }
        }
        require(ids.size()==99);
        csv.flush();
    }

    public static int run(String[] args, PrintStream out, PrintStream err) {
        if (args.length!=3) { err.println(HELP); return 2; }
        try {
            audit(Path.of(args[1]),Path.of(args[2]),new CSVPrinter(out, CSVFormat.DEFAULT));
            return out.checkError()? 1:0;
        } catch (Exception e) {
            err.println("Could not verify the EDINET pilot");
            return 1;
        }
    }
}
