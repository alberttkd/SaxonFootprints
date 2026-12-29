"""Foreground metrics. Undefined ratios are null."""

import numpy as np
import networkx as nx
import shapely as sh


def counts(y, p, valid):
    y, p = np.asarray(y, dtype=bool)[valid], np.asarray(p, dtype=bool)[valid]
    return np.bincount(2 * y.astype(int) + p, minlength=4)


def scores(c):
    tn, fp, fn, tp = map(int, c)

    def div(n, d):
        return n / d if d else None

    return dict(
        tn=tn,
        fp=fp,
        fn=fn,
        tp=tp,
        precision=div(tp, tp + fp),
        recall=div(tp, tp + fn),
        iou=div(tp, tp + fp + fn),
        f1=div(2 * tp, 2 * tp + fp + fn),
    )


def objects(reference, predicted, support, threshold=0.5):
    if not 0 < threshold <= 1 or not support.is_valid or support.is_empty:
        raise ValueError("Invalid threshold or support")
    ref, pred = [np.asarray(x, dtype=object) for x in (reference, predicted)]
    r, p = [np.flatnonzero(sh.contains_properly(support, x)) for x in (ref, pred)]
    tree = sh.STRtree(pred[p])
    graph = nx.Graph()
    touches = np.zeros(len(pred), int)
    splits = 0
    for i in r.tolist():
        hits = 0
        for j in sorted(p[tree.query(ref[i])].tolist()):
            inter = ref[i].intersection(pred[j]).area
            if inter <= 0:
                continue
            hits += 1
            touches[j] += 1
            iou = inter / (ref[i].area + pred[j].area - inter)
            if iou >= threshold:
                graph.add_edge(i, ~j, weight=round(iou * 10**12), iou=iou)
        splits += int(hits > 1)
    pairs = []
    matching = (
        edge
        for nodes in nx.connected_components(graph)
        for edge in nx.max_weight_matching(graph.subgraph(nodes), maxcardinality=True)
    )
    for a, b in matching:
        i, j = max(a, b), ~min(a, b)
        err = pred[j].area - ref[i].area
        pairs.append(
            dict(
                ref=i,
                pred=j,
                iou=graph[a][b]["iou"],
                error_m2=err,
                abs_m2=abs(err),
                relative=err / ref[i].area,
                distance_m=ref[i].centroid.distance(pred[j].centroid),
            )
        )
    k = len(pairs)
    m = scores([0, len(p) - k, len(r) - k, k])
    del m["tn"], m["iou"]
    return dict(
        **m,
        excluded_ref=len(ref) - len(r),
        excluded_pred=len(pred) - len(p),
        splits=splits,
        merges=int((touches > 1).sum()),
        matches=sorted(pairs, key=lambda x: x["ref"]),
        **{
            key: float(np.mean([x[field] for x in pairs])) if k else None
            for key, field in [
                ("bias", "error_m2"),
                ("mae", "abs_m2"),
                ("mean_iou", "iou"),
                ("mean_distance", "distance_m"),
            ]
        },
    )
