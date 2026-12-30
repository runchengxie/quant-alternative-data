"""Optional generic-graph reference on synthetic ratios only. Requires NetworkX 3.7."""
from random import Random
from itertools import combinations
from hashlib import sha256
import unittest

from src.quant_alternative_data.evaluation.profit_pairs import match


class Reference(unittest.TestCase):
    def test_general_matching(self):
        import networkx as nx
        self.assertEqual(nx.__version__, "3.7")
        g = Random(20261230)
        digest=sha256()
        for case in range(1200):
            n=g.randint(2,36)
            cap=g.choice((0,1,3,5,10,50,100))
            p=[g.randrange(-50,51) for _ in range(n)]
            graph=nx.Graph()
            graph.add_nodes_from(range(n))
            graph.add_weighted_edges_from((a,b,abs(p[a]-p[b])) for a,b in combinations(range(n),2) if abs(p[a]-p[b])<=cap)
            ref=nx.min_weight_matching(graph)
            result=match([(x,i) for i,x in enumerate(p)],cap)
            self.assertTrue(nx.is_matching(graph, result))
            def key(edges):
                return len(edges), sum(abs(p[a]-p[b]) for a,b in edges)
            self.assertEqual(key(ref), key(result))
            digest.update(repr((p,cap,key(ref))).encode())
        self.assertEqual(digest.hexdigest(), "c9df09b0c06c628053eda7cdc5ba83856a99620f92df5117e5956c252c658fb4")
