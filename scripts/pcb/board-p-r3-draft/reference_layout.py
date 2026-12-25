"""Reviewed artwork coordinates for Board P r3 only, in absolute KiCad mm."""
import math

import pcbnew as pcb


# (x, y, rotation in degrees). These coordinates are checked on the actual board.
PRINTED = {
    "C1": (10.7, 8.9, 0),
    "C3": (24.9, 10.6, 0),
    "C34": (18.2, 26.6, 0),
    "C35": (7.7, 23.8, 0),
    "C36": (6.2, 34.9, 0),
    "C37": (6.4, 15.3, 0),
    "C38": (20.3, 22.0, 0),
    "C5": (3.0, 16.8, 0),
    "D11": (9.1, 27.5, 90),
    "D12": (11.1, 23.3, 90),
    "D5": (11.3, 13.1, 0),
    "D8": (4.2, 24.3, 0),
    "D9": (18.2, 20.2, 0),
    "J1": (7.5, 8.2, 0),
    "J2": (5.9, 32.3, 0),
    "J3": (25.5, 39.1, 0),
    "JOUT1": (21.6, 37.4, 90),
    "Q1": (6.3, 30.4, 0),
    "Q5": (4.4, 35.0, 0),
    "Q6": (18.2, 33.1, 0),
    "R12": (11.4, 25.7, 0),
    "R13": (5.6, 30.1, 0),
    "R14": (5.1, 19.5, 0),
    "R19": (18.9, 14.6, 90),
    "R20": (15.4, 20.9, 0),
    "R21": (16.4, 19.1, 90),
    "R22": (9.8, 17.4, 0),
    "R23": (1.0, 12.1, 90),
    "R24": (6.8, 8.225, 0),
    "R25": (4.1, 9.6, 0),
    "R27": (2.6, 27.5, 0),
    "R28": (14.8, 27.3, 0),
    "R29": (12.9, 20.0, 90),
    "R30": (20.4, 18.2, 0),
    "R32": (20.7, 34.0, 0),
    "U1": (11.1, 20.9, 90),
    "U2": (11.1, 17.3, 0),
    "U3": (3.8, 8.3, 0),
}
FAB = {"C2", "C30", "D6", "D7", "D10", "MH1", "MH2", "MH3", "R11", "R17", "R18", "R26", "R31"}
J1_DOT = "30c9e71b-55aa-5861-96e8-8b35e05c2171"


def xy(point):
    return pcb.ToMM(point.x), pcb.ToMM(point.y)


def box(item, grow=0):
    bbox = item.GetEffectiveTextShape().BBox() if hasattr(item, "GetEffectiveTextShape") else item.GetBoundingBox()
    return (pcb.ToMM(bbox.GetLeft()) - grow, pcb.ToMM(bbox.GetTop()) - grow,
            pcb.ToMM(bbox.GetRight()) + grow, pcb.ToMM(bbox.GetBottom()) + grow)


def gap(a, b):
    return math.hypot(max(b[0]-a[2], a[0]-b[2], 0), max(b[1]-a[3], a[1]-b[3], 0))


def apply_layout(fps):
    if fps.keys() != PRINTED.keys() | FAB | {"Q3", "D13"}:
        raise ValueError("Unexpected Board P reference set")
    changes = []
    for ref in sorted(PRINTED.keys() | FAB):
        fp = fps[ref]
        field = fp.Reference()
        back = fp.IsFlipped()
        layer = (pcb.B_SilkS if back else pcb.F_SilkS) if ref in PRINTED else (pcb.B_Fab if back else pcb.F_Fab)
        if ref in PRINTED:
            x, y, angle = PRINTED[ref]
        else:
            x, y = xy(fp.GetPosition())
            angle = abs(fp.GetOrientationDegrees()) % 180
        field.SetLayer(layer)
        field.SetTextAngleDegrees(angle)
        field.SetPosition(pcb.VECTOR2I(round(x * 1e6), round(y * 1e6)))
        changes.append(dict(reference=ref, uuid=field.m_Uuid.AsString(), position_mm=[x, y],
                            angle_degrees=angle, layer=field.GetLayerName()))
    # A 0.06 mm line on the grounded shield tab, entirely clipped by the mask.
    # Retain this object off the printed layer, as for the tiny duplicate D5 dot.
    dot, = [i for i in fps["J1"].GraphicalItems() if i.m_Uuid.AsString() == J1_DOT]
    if (dot.GetShape() != pcb.SHAPE_T_CIRCLE or dot.GetLayer() not in (pcb.F_SilkS, pcb.Cmts_User)
            or xy(dot.GetCenter()) != (17.976, 7.25) or dot.GetRadius() != pcb.FromMM(.03)
            or dot.GetWidth() != pcb.FromMM(.06)):
        raise ValueError("J1 shield artwork changed")
    dot.SetLayer(pcb.Cmts_User)
    changes.append(dict(uuid=J1_DOT, owner="J1", action="Preserve clipped shield dot on comments"))
    return changes


def check_layout(board):
    """Check the saved result against actual text, open pads and reserved space."""
    result = {}
    for name, silk, mask, court in (("front", pcb.F_SilkS, pcb.F_Mask, pcb.F_CrtYd),
                                    ("back", pcb.B_SilkS, pcb.B_Mask, pcb.B_CrtYd)):
        labels, keep, pads, artwork = {}, [], [], []
        for fp in board.GetFootprints():
            ref, field = fp.GetReference(), fp.Reference()
            if field.GetLayer() == silk:
                if ref not in PRINTED or not field.IsVisible() or field.IsMirrored() != fp.IsFlipped():
                    raise ValueError(f"Invalid {name} reference: {ref}")
                x, y, angle = PRINTED[ref]
                if (math.dist(xy(field.GetPosition()), (x, y)) > .000002 or field.GetDrawRotation().AsDegrees() % 180 != angle
                        or field.GetTextHeight() < pcb.FromMM(1) or field.GetTextThickness() < pcb.FromMM(.15)):
                    raise ValueError(f"Unexpected reference geometry: {ref}")
                labels[ref] = box(field)
            items = list(fp.GraphicalItems())
            outlines = [box(i) for i in items if i.GetLayer() == court]
            if outlines:
                keep.append([op(col) for op, col in zip((min, min, max, max), zip(*outlines))])
            if ref.startswith("MH"):
                x, y = xy(fp.GetPosition())
                keep.append((x-3.475, y-3.475, x+3.475, y+3.475))
            pads.extend(box(i, max(0, pcb.ToMM(i.GetSolderMaskExpansion(mask))))
                        for i in fp.Pads() if i.IsOnLayer(mask))
            artwork.extend(box(i) for i in items + [fp.Value()] if i.GetLayer() == silk
                           and (not hasattr(i, "IsVisible") or i.IsVisible()))
        artwork.extend(box(i) for i in board.GetDrawings() if i.GetLayer() == silk)
        if len(labels) != 19:
            raise ValueError(f"Expected 19 references on {name}")
        gaps = {"edge": min(min(l, t, 27-r, 40-b) for l, t, r, b in labels.values()),
                "references": min(gap(a,b) for r,a in labels.items() for s,b in labels.items() if r != s)}
        for key, boxes in (("courtyards", keep), ("mask", pads), ("artwork", artwork)):
            gaps[key] = min(gap(a,b) for a in labels.values() for b in boxes)
        for key, limit in (("edge", .35), ("references", .2), ("courtyards", .07), ("mask", .2), ("artwork", .2)):
            if gaps[key] < limit - 1e-6:
                raise ValueError(f"{name} reference clearance to {key} failed: {gaps[key]}")
        result[name] = {"printed": sorted(labels), "minimum_gaps_mm": gaps}
    return result
