from datetime import date
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from src.quant_alternative_data.evaluation import sec_joint as j


def owner(i):
    return str(i).zfill(10)


class PublicationTests(TestCase):
    def test_fail_closed_on_missing_audit_changed_membership_and_changed_chart(self):
        with TemporaryDirectory() as folder:
            audit = Path(folder).resolve()/"audit.json"
            args = [audit]*6
            pins = {"chart":sha256(b"reviewed").hexdigest()}
            with self.assertRaisesRegex(ValueError,"independent forecast"):
                j.replay(*args,pins)
            audit.write_text('{"members":"unverified"}',encoding="utf-8")
            with patch.object(j.links, "replay", return_value=()), \
                 patch.object(j, "study", return_value=({"members":"verified"}, {}, [])), \
                 patch.object(j, "render", return_value="changed") as render:
                with self.assertRaisesRegex(ValueError,"membership"):
                    j.replay(*args,pins)
                render.assert_not_called()
                audit.write_text('{"members":"verified"}',encoding="utf-8")
                with self.assertRaisesRegex(ValueError,"summary changed"):
                    j.replay(*args,pins)
                render.return_value = "reviewed"
                self.assertEqual(j.replay(*args,pins),"reviewed")


def accounts(n, y=2020):
    return {y:[dict(symbol=owner(i), industry="12", stage="reported", ocf=2.0, profit=3.0, inventory=-1.,
                    receivables=0., payables=.4, sum=-.6, target=.45) for i in range(1,n+1)]}


class JointTests(TestCase):
    def test_end_of_label_window_is_inclusive(self):
        starts = {owner(1):date(2022,5,31), owner(2):date(2022,6,1)}
        source = accounts(6)
        timed = j.restrict(source, starts, "dated")
        self.assertNotIn("target", timed[2020][0])
        self.assertIn("target", timed[2020][1])
        self.assertIn("target", source[2020][0])
        self.assertEqual(len(j.restrict(source, starts, "ever")[2020]), 4)
        signs = j.members(timed[2020])
        self.assertEqual([len(signs[k]) for k in j.STAGES], [6,6,5,5])

    def test_count_both_types_of_lost_peers_including_the_firm_itself(self):
        clock = {owner(1):date(2022,5,31)}
        for year, expected in ((2019,{}),(2020,{"outcome":1,"outcome_peers":4}),
                               (2021,{"removed":1,"formation_peers":4})):
            all_rows = accounts(5,year)
            dated = j.restrict(all_rows, clock, "dated")
            lost = j.losses(j.members(all_rows[year]),j.members(dated[year]))
            self.assertEqual({key:len(value) for key,value in lost.items() if value},expected)

    def test_conflicts_never_receive_an_invented_date(self):
        rules = {owner(1):None, owner(2):date(2027,1,1)}
        self.assertEqual([r["symbol"] for r in j.restrict(accounts(2),rules,"dated")[2020]], [owner(2)])
        with self.assertRaises(ValueError):
            j.restrict(accounts(2),rules,"unknown")
        with self.assertRaises(ValueError):
            j.losses(j.members(accounts(4)[2020]), j.members(accounts(5)[2020]))

    def test_unlisted_row_overrides_date_even_if_previous_matches_exist(self):
        entries = {k:[(owner(i),"10-K","2020-12-31","2021-04-30","2021-04-30T14:00:00Z")
                       for i in range(1,count+1)] for k,count in (("old",2),("later",1))}
        joint, first = j.clocks(entries, {key:{owner(1)} for key in entries}, {"later"})
        self.assertEqual(joint, {"old"})
        self.assertEqual(first, {owner(1):None})

    def test_only_published_counts_and_errors_leave_the_audit(self):
        scope = {k:0 for k in j.SCOPE}
        scope["unlisted"] = "private"
        rows = []
        for year in j.cash.YEARS:
            counts = {k:0 for k in j.cash.HEADER[1:]}
            counts.update(year=year, issuer="private", train_end=None, base=None)
            detail = {k:0 for k in (*j.CAUSES,*j.PAIR,"later","unresolved")}
            detail["hash"] = "private"
            rows.append(dict(year=year,rules={k:counts.copy() for k in j.RULES},
                             changes={k:detail.copy() for k in j.COMPARE}))
        value = j.render(scope,rows)
        self.assertNotIn("private",value)
        self.assertNotIn("issuer",value)
        self.assertNotIn("hash",value)
        rows[0]["rules"]["dated"]["split"] = float("nan")
        with self.assertRaises(ValueError):
            j.render(scope,rows)
        rows[0]["rules"]["dated"]["split"] = .12
        rows[0]["changes"]["legacy"]["current"] = "private"
        with self.assertRaises(ValueError):
            j.render(scope,rows)

    def test_two_gates_and_the_first_event_never_change_earlier_fits(self):
        clocks = {owner(1):date(2024,5,31)}
        # Distinct inputs keep the annual transforms non-degenerate.
        base = {}
        for y in j.cash.YEARS:
            base[y] = accounts(34,y)[y]
            for i,r in enumerate(base[y],start=1):
                r.update(ocf=i/20.,profit=(i%9)/12.,target=(i*13+y)%21,
                         sum=(i%5)/30.,inventory=(i%8)/25.,payables=i%2)
        dated = j.restrict(base,clocks,"dated")
        earlier, _ = j.cash.evaluate({"all":base,"dated":dated})
        self.assertEqual(earlier["all"][:6], earlier["dated"][:6])  # through FY21
        self.assertEqual(earlier["dated"][6]["formed"],34)
        self.assertEqual(earlier["dated"][6]["paired"],33)
        self.assertEqual(earlier["dated"][7]["formed"],33)
        self.assertEqual(earlier["all"][7]["train_n"],earlier["dated"][7]["train_n"])
        self.assertEqual(earlier["all"][8]["train_n"]-earlier["dated"][8]["train_n"],1)

    def test_pair_does_not_borrow_a_shared_accession_from_another_year(self):
        reports = {(owner(1),2020):"a",(owner(1),2021):"b",(owner(1),2022):"c"}
        for keys, label in (({"a","b"},"both"), ({"a"},"current"), ({"b"},"next"), ({"c"},"neither")):
            self.assertEqual(j.which(owner(1),2020,keys,reports),label)
        with self.assertRaises(KeyError):
            j.which(owner(1),2022,set(),reports)
