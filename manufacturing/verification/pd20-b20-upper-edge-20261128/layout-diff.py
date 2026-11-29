#!/usr/bin/env python3
"""Bound the upper-edge edit: footprints moved/flipped and copper added/removed per net, base PCB vs saved PCB.

Inputs are dumps from tooling/dump.py (pinned KiCad) of the base main PCB (b4de1f6b...) and the saved PCB.
usage: layout-diff.py base-dump.json new-dump.json output.json
"""
import collections
import json
import sys

D2 = {'C44', 'C45', 'CDG12', 'CDG5', 'D4', 'D5', 'Q13', 'Q51', 'Q52', 'Q55', 'Q7', 'Q8', 'Q9', 'R76', 'R81', 'R82',
      'RDG12', 'RDG5', 'RSQ1', 'RSQ2', 'RSQ3', 'RSQ4', 'RX12', 'RX5', 'RXN2', 'RXN3'}
o, n = (json.load(open(p)) for p in sys.argv[1:3])
key = lambda t: (t['net'], t['l'], tuple(sorted([tuple(t['a']), tuple(t['b'])])), t['w'])  # noqa: E731
vkey = lambda v: (v['net'], tuple(v['c']), v['d'], v['drill'])  # noqa: E731
ot, nt = collections.Counter(map(key, o['tracks'])), collections.Counter(map(key, n['tracks']))
ov, nv = collections.Counter(map(vkey, o['vias'])), collections.Counter(map(vkey, n['vias']))
per = lambda c: dict(sorted(collections.Counter(k[0] for k in c.elements()).items()))  # noqa: E731
of, nf = {f['ref']: f for f in o['fps']}, {f['ref']: f for f in n['fps']}
fields = ('side', 'at', 'rot')
moved = {r: {'from': [of[r][k] for k in fields], 'to': [nf[r][k] for k in fields]}
         for r in sorted(nf) if any(nf[r][k] != of[r][k] for k in fields)}
flipped = sorted(r for r in moved if of[r]['side'] != nf[r]['side'])
out = {'footprints_total': len(nf), 'same_reference_set': set(of) == set(nf),
       'flipped_to_front': flipped, 'flipped_set_is_the_26_d2_parts': set(flipped) == D2 and all(nf[r]['side'] == 'F' for r in flipped),
       'moved_on_front_only': sorted(set(moved) - set(flipped)), 'moves': moved,
       'rear_footprints_after': sorted(r for r in nf if nf[r]['side'] != 'F'),
       'tracks': {'removed': sum((ot - nt).values()), 'added': sum((nt - ot).values()),
                  'removed_by_net': per(ot - nt), 'added_by_net': per(nt - ot)},
       'vias': {'removed': sum((ov - nv).values()), 'added': sum((nv - ov).values()),
                'removed_by_net': per(ov - nv), 'added_by_net': per(nv - ov)}}
touched = set(out['tracks']['removed_by_net']) | set(out['tracks']['added_by_net']) | set(out['vias']['removed_by_net']) | set(out['vias']['added_by_net'])
out['nets_with_copper_changes'] = sorted(touched)
json.dump(out, open(sys.argv[3], 'w'), indent=1)
open(sys.argv[3], 'a').write('\n')
print(json.dumps({k: out[k] for k in ('flipped_set_is_the_26_d2_parts', 'moved_on_front_only', 'rear_footprints_after', 'nets_with_copper_changes')}))
