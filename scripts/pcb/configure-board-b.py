#!/usr/bin/env python3
"""Own Board B's routing/manufacturing netclass policy in board-b.kicad_pro.

Default mode rewrites the project from the policy. ``--check`` compares the saved
project with the policy and fails on any drift, without writing. Run it after
every pcbnew save of boards/board-b/: a native save can rewrite this project.
"""
import argparse
import copy
import json
from pathlib import Path
import sys

from pcb_common import pcb_net_name

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/schgen'))
import board_b_spec as spec  # noqa: E402

PROJECT = ROOT / 'boards/board-b/board-b.kicad_pro'
# Class name -> (track width mm, priority). Every class keeps Default's clearance and via.
CLASS_WIDTHS = {'Default': (.25, None), 'PD feed': (1.5, 0), 'Power': (1.0, 1)}
DEFAULT_GEOMETRY = {'clearance': .25, 'track_width': .25, 'via_diameter': 1.2, 'via_drill': .6}
BOARD_RULES = {'min_clearance': .2, 'min_track_width': .2, 'min_via_diameter': .8,
               'min_through_hole_diameter': .3, 'min_hole_to_hole': .25,
               'min_copper_edge_clearance': .3, 'min_via_annular_width': .25}
SIGNAL_NETS = {'ATT', 'PDOK', 'CV rail', 'GATE rail', 'U2_BST'}
SIGNAL_TOKENS = ('Feedback', 'ADJ', 'FB upper series', 'R7-', 'R8-', 'R9-')


def expected_assignments(nets=None):
    """Exact encoded net name -> non-default class, in spec order."""
    nets = spec.NETS if nets is None else nets
    result = {}
    for name in nets:
        if name in SIGNAL_NETS or any(token in name for token in SIGNAL_TOKENS):
            continue
        result[pcb_net_name(name)] = 'PD feed' if name == '+15V INPUT' else 'Power'
    return result


def apply_policy(data):
    """Return a copy of a parsed project with the complete policy applied."""
    data = copy.deepcopy(data)
    ns = data['net_settings']
    default = copy.deepcopy(next(c for c in ns['classes'] if c['name'] == 'Default'))
    default.update(DEFAULT_GEOMETRY)
    classes = []
    # KiCad 10 saves classes as Default followed by the others sorted by name; emit that order
    # so a native save is byte-stable.
    for name, (width, priority) in CLASS_WIDTHS.items():
        cls = copy.deepcopy(default)
        if name != 'Default':
            cls.update(name=name, track_width=width, priority=priority)
        classes.append(cls)
    ns['classes'] = classes
    ns['netclass_patterns'] = [{'netclass': cls, 'pattern': net} for net, cls in expected_assignments().items()]
    rules = data.setdefault('board', {}).setdefault('design_settings', {}).setdefault('rules', {})
    rules.update(BOARD_RULES)
    return data


def policy_errors(data, nets=None):
    """Every disagreement between a parsed project and the complete policy."""
    nets = spec.NETS if nets is None else nets
    errors = []
    ns = data.get('net_settings', {})
    classes = {}
    for cls in ns.get('classes', []):
        if cls.get('name') in classes:
            errors.append(f'duplicate class {cls.get("name")!r}')
        classes[cls.get('name')] = cls
    if set(classes) != set(CLASS_WIDTHS):
        errors.append(f'classes {sorted(classes, key=str)} != {sorted(CLASS_WIDTHS)}')
    for name, (width, priority) in CLASS_WIDTHS.items():
        cls = classes.get(name)
        if cls is None:
            continue
        expected = dict(DEFAULT_GEOMETRY, track_width=width)
        for key, value in expected.items():
            if cls.get(key) != value:
                errors.append(f'{name}.{key}={cls.get(key)!r}, expected {value!r}')
        if priority is not None and cls.get('priority') != priority:
            errors.append(f'{name}.priority={cls.get("priority")!r}, expected {priority!r}')
    encoded = {pcb_net_name(n) for n in nets}
    expected = {net: cls for net, cls in expected_assignments(nets).items()}
    seen = {}
    for entry in ns.get('netclass_patterns') or []:
        pattern, cls = entry.get('pattern'), entry.get('netclass')
        if pattern not in encoded:
            errors.append(f'pattern {pattern!r} names no current exact net')
        if cls not in classes:
            errors.append(f'pattern {pattern!r} uses undefined class {cls!r}')
        if pattern in seen:
            errors.append(f'duplicate assignment for {pattern!r}')
        seen[pattern] = cls
    for net, cls in expected.items():
        if net not in seen:
            errors.append(f'missing assignment {net!r} -> {cls!r}')
        elif seen[net] != cls:
            errors.append(f'{net!r} assigned {seen[net]!r}, expected {cls!r}')
    for net in set(seen) - set(expected):
        if net in encoded:
            errors.append(f'unexpected non-default assignment {net!r} -> {seen[net]!r}')
    if ns.get('netclass_assignments'):
        errors.append('explicit netclass_assignments override the pattern policy')
    rules = data.get('board', {}).get('design_settings', {}).get('rules', {})
    for key, value in BOARD_RULES.items():
        if rules.get(key) != value:
            errors.append(f'rules.{key}={rules.get(key)!r}, expected {value!r}')
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='fail on drift instead of rewriting')
    parser.add_argument('--project', type=Path, default=PROJECT)
    args = parser.parse_args()
    data = json.loads(args.project.read_text())
    if args.check:
        errors = policy_errors(data)
        if errors:
            print(f'FAIL: {args.project} differs from the Board B netclass policy; '
                  'run scripts/pcb/configure-board-b.py', file=sys.stderr)
            for error in errors:
                print('  ' + error, file=sys.stderr)
            raise SystemExit(1)
        print(f'PASS: {args.project.name} matches the Board B netclass policy '
              f'({len(expected_assignments())} explicit assignments over {len(spec.NETS)} nets)')
        return
    args.project.write_text(json.dumps(apply_policy(data), indent=2) + '\n')
    errors = policy_errors(json.loads(args.project.read_text()))
    if errors:
        raise SystemExit('FAIL: rewritten project still differs from the policy: ' + '; '.join(errors))
    print('Board B: Default0.25mm, Power1.0mm, PDfeed1.5mm; explicit power-net assignments')


if __name__ == '__main__':
    main()
