"""Which column each box of a picture is in."""


def split_columns(nodes: list[str], edges: set[tuple[str, str]]) -> list[list[str]]:
    """Left to right by the longest path. Arrows that go back are left out of the count, so a cycle cannot hang it."""
    order, seen, forward = [], {}, []

    for root in nodes:
        work = [(root, iter(sorted(b for a, b in edges if a == root)))] if root not in seen else []
        seen.setdefault(root, "open")
        while work:
            node, following = work[-1]
            step = next(following, None)
            if step is None:
                seen[node] = "done"
                order.append(node)
                work.pop()
            elif seen.get(step) != "open":
                forward.append((node, step))
                if step not in seen:
                    seen[step] = "open"
                    work.append((step, iter(sorted(b for a, b in edges if a == step))))
    level = dict.fromkeys(nodes, 0)
    for node in reversed(order):
        for a, b in forward:
            if a == node:
                level[b] = max(level[b], level[a] + 1)
    return [[n for n in nodes if level[n] == depth] for depth in sorted(set(level.values()))]
