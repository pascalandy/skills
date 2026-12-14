"""Check every four-task graph against all permutations and simple paths."""

import importlib.util
import itertools
import json
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "plan_graph.py"
spec = importlib.util.spec_from_file_location("plan_graph", SCRIPT)
assert spec and spec.loader
pg = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pg)

ids = [f"E01-T{i:02}" for i in range(1, 5)]
edges = list(itertools.permutations(ids, 2))
orders = list(itertools.permutations(ids))


def check(p, graph, shared=()):
    blocks = []
    for name in ids:
        data = {
            "id": name,
            "blocked_by": [{"id": a, "why": "contract"} for a, b in graph if b == name],
            "needs": [],
            "touches": ["shared" if name in shared else name],
        }
        blocks.append(
            f"#### {name}: work\n- Kind: feature · State: todo\n"
            f"```json\n{json.dumps(data)}\n```\n"
        )
    p.write_text("# W01\n### E01: work\n" + "".join(blocks))
    try:
        pg.check(p, verify=False)
    except pg.ScriptError as error:
        return str(error)
    return json.loads(p.with_suffix(".graph.json").read_bytes())


def test_every_four_task_graph(tmp_path):
    path = tmp_path / "W01-x.md"
    for mask in range(1 << len(edges)):
        graph = [edge for i, edge in enumerate(edges) if mask & (1 << i)]
        legal = [
            order
            for order in orders
            if all(order.index(a) < order.index(b) for a, b in graph)
        ]
        result = check(path, graph)
        if not legal:
            assert isinstance(result, str) and "cycle" in result, (graph, result)
            continue
        assert isinstance(result, dict), (graph, result)

        assert sorted((e["from"], e["to"]) for e in result["edges"]) == sorted(graph)
        paths = [
            chain
            for size in range(1, 5)
            for chain in itertools.permutations(ids, size)
            if all(edge in graph for edge in itertools.pairwise(chain))
        ]
        levels = {k: max(len(c) for c in paths if c[-1] == k) for k in ids}
        expected = [
            [k for k in ids if levels[k] == i]
            for i in range(1, max(levels.values()) + 1)
        ]
        assert result["batches"] == expected, (graph, result, expected)

        for x, y in itertools.combinations(ids, 2):
            parallel = len({o.index(x) < o.index(y) for o in legal}) == 2
            value = check(path, graph, (x, y))
            if parallel:
                assert isinstance(value, str) and "both touch" in value, (
                    graph,
                    x,
                    y,
                    value,
                )
            else:
                assert isinstance(value, dict), (graph, x, y, value)
