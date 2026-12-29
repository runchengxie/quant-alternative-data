import io
import json
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import zipfile

from src.quant_alternative_data.evaluation import kr_dart as d


def filedata(row=None, header=None, year=2024, scope="Consolidated", statement="03", duplicate=False):
    keys = ["Financial statement type", "Item code", "Company name", " Market category",
            " Industry","Industry name","Settlement month","Settlement date","Report type",
            "Currency","Element id","Element name","","Current term","","","Previous term","Term before previous"]
    line = ["PL","[103A21]","Company","KOSPI-listed","262","Electronics","12",f"{year}-12-31",
            "Annual Report","KRW","ifrs-full_ProfitLoss","Net profit","999","-123","777","","1,234","0"]
    def replace_values(fields, new):
        return ("\t".join((new or {}).get(i, value) for i, value in enumerate(fields))+"\r\n").encode("cp949")
    body = replace_values(keys, header) + replace_values(line, row)
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer,"w") as z:
        name = f"{year}_Annual Report_{statement}_Income statement_{scope}_001.txt"
        z.writestr(name, body)
        if duplicate:
            z.writestr(name.replace("_001","_002"),body)
    return buffer.getvalue()


def firm(year=2024):
    base = next(d.facts(filedata(year=year), year, "PL"))
    return [replace(base, field=k, value=n, prior=n) for k,n in zip(("assets","profit","cash"), (100,7,9))]


class KoreaArchiveTest(unittest.TestCase):
    def test_columns_are_named_and_typed_even_when_the_row_contains_other_numbers(self):
        r, = d.facts(filedata(), 2024, "PL")
        self.assertEqual((r.code,r.value,r.prior,r.field), ("103A21",-123,1234,"profit"))
        for style in ("ifrs_","ifrs-full_"):
            for label in ("사업보고서","Annual Report","null"):
                f, = d.facts(filedata({8:label,10:style+"ProfitLoss"}), 2024,"PL")
                self.assertEqual(f.value,-123)
                self.assertEqual(f.implicit,label=="null")
        for changes in ({8:"Half-year"}, {9:"USD"}, {10:"ifrs_ProfitLossAttributableToOwnersOfParent"},
                        {7:"2023-12-31"}, {1:"103A21"}):
            self.assertEqual(list(d.facts(filedata(changes),2024,"PL")),[])
        self.assertEqual(list(d.facts(filedata({8:"null"},year=2022),2022,"PL")),[])
        for v in ("","-","12,34","1.00","1e3","NaN"):
            row, = d.facts(filedata({13:v}),2024,"PL")
            self.assertIsNone(row.value)
        self.assertEqual(d.money(b"0"),0)
        one, = d.facts(filedata(header={17:"Term before previous\t"}),2024,"PL")
        self.assertEqual((one.value,one.prior),(-123,1234))
        for blob in (filedata(scope="Separate"),filedata(statement="01"),
                     filedata({13:"-123\t1"}), filedata(header={17:"Term before previous\tExtra"}),
                     filedata(header={12:"Current term"}),filedata(header={16:"Not a period"})):
            with self.assertRaises(ValueError):
                list(d.facts(blob,2024,"PL"))

    def test_a_second_end_or_inconsistent_identity_can_never_become_a_new_observation(self):
        a,b,c = firm()
        original = d.combine([a,b,c])
        self.assertEqual(original.status,"ok")
        self.assertEqual(d.combine([a,b,b,c]),original)
        for bad, reason in [
            (replace(b, end="2024-03-31"),"multiple"),
            (replace(b, market="KOSDAQ-listed"),"metadata"), (replace(b, name="changed"),"metadata"),
            (replace(b, sector="263"),"metadata"), (replace(b,value=-8),"outcome")]:
            self.assertEqual(d.combine([a,b,c,bad]).status,reason)
        self.assertEqual(d.combine([replace(a,value=0),b,c]).status,"outcome")
        for field,value,reason in [("sector","641","financial"),("sector","65","sector"),("sector","662","financial"),
                                   ("market","Other corporation","market"),("month","09","closing")]:
            self.assertEqual(d.combine([replace(x,**{field:value}) for x in [a,b,c]]).status,reason)
        for missing in ([a,b], [a,b,c,replace(c,value=None)], [a,b,c,replace(c,value=10)]):
            item = d.combine(missing)
            self.assertEqual(item.status,"no_cash")
            self.assertEqual((item.assets,item.profit,item.cash),(100,7,None))
        self.assertIsNone(d.combine([a,b,c,replace(c,prior=0)]).prior_cash)

    def test_archive_receipts_bind_time_filename_origin_and_bytes(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            blob = filedata()
            name = "2024_4Q_PL_20261223111743_ENG.zip"
            f = root/name
            f.write_bytes(blob)
            p = root/(name+".meta")
            record = dict(year="2024",table="PL",bytes=len(blob),received_at="2026-12-29T01:02:03+00:00",
                          sha256=sha256(blob).hexdigest(),url=d.URL+name)
            def check(r):
                p.write_text(json.dumps(r))
                return d.archive(root,name,sha256(p.read_bytes()).hexdigest())
            self.assertEqual(check(record),(2024,"PL",blob))
            for change in (dict(year="2023"),dict(table="BS"),dict(url="https://example.org"),
                           dict(bytes=1),dict(received_at="2026-12-28T00:00:00")):
                with self.assertRaises(ValueError):
                    check(record|change)
            f.write_bytes(blob[::-1])
            with self.assertRaises(ValueError):
                check(record)
            for bad in ("../"+name, str(f),name+".part"):
                with self.assertRaises(ValueError):
                    d.archive(root,bad,"0"*64)
