"""Check the mirror rule on artificial margins, without reading any model output."""
from collections import Counter
from itertools import product
import json
from pathlib import Path
import tempfile
import unittest

import order

HERE = Path(__file__).resolve().parent
PANEL = HERE / 'holdout'


def fake_logits():
    """Even a perfect signal can be masked by a constant first-slot bias."""
    items = {row['item']:row for row in order.read(PANEL/'items.jsonl')}
    for k in order.read(PANEL/'keys.jsonl'):
        if k['arm']=='control':
            delta = 1 if int(k['id'][-2:])%2==0 else -1
        else:
            x = items[k['item']]
            (a,b,n),(c,d,m) = x['inputs']
            # Compare using integer arithmetic, independently of the stored gold.
            steady = 1 if b-a>d-c else -1
            state = 1 if (n+1)*d < (m+1)*b else -1
            exact = state if x['scope']=='observed' else steady
            delta = 10 + dict(none=0,engine=steady,note=state,both=-exact)[k['arm']]
        label = 'A' if delta>0 else 'B'
        yield dict(id=k['id'], logits=[delta,0], label=label, top_text=label)


def read_fake(rows):
    with tempfile.TemporaryDirectory(dir=HERE) as folder:
        sample = Path(folder)/'fiction.jsonl'
        sample.write_text(''.join(json.dumps(row)+'\n' for row in rows))
        return order.panel(PANEL,sample,48)


class Mirror(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = list(fake_logits())
        cls.rows, cls.controls = read_fake(cls.inputs)
        cls.result = order.score(cls.rows, cls.controls, 48)

    def test_symmetry_and_offsets(self):
        # Unrelated common-mode shifts per layout, plus a shared slot bias.
        for x,y in product(range(-4,5),repeat=2):
            fwd,rev = (x,0),(0,-y)
            result = 'A' if x>y else ('B' if y>x else '-')
            self.assertEqual(order.decode(fwd,rev),result)
            self.assertEqual(order.decode(rev,fwd),{'A':'B','B':'A','-':'-'}[result])
            self.assertEqual(order.decode((x+309,9),(290,-y-10)),result)
        with self.assertRaises(AssertionError):
            order.decode((0,0),(0,float('nan')))

    def test_unseen_service_rates(self):
        def service(panel):
            return {r['request']['service_rate'] for r in order.read(panel/'calls.jsonl')}
        self.assertFalse(service(PANEL) & service(HERE/'design'))
        self.assertEqual(service(PANEL),{6,8,10,11,13,14})
        self.assertEqual(len({tuple(sorted(r['request'].items()))
                              for r in order.read(PANEL/'calls.jsonl')}),34)

    def test_full_cross_and_controls(self):
        self.assertEqual(Counter(r['block'] for r in self.rows),dict.fromkeys(range(48),8))
        self.assertEqual(len(self.controls),12)
        self.assertTrue(all(r['chosen']==r['expected'] for r in self.controls))
        self.assertEqual(sum(r['expected']=='B' for r in self.controls),6)
        self.assertEqual(self.result['cells']['all']['pairs'],384)
        self.assertFalse(any('control' in row['forward'] for row in self.rows))

    def test_bias_masks_signal(self):
        all_rows = self.result['cells']['all']
        for a in order.ARMS:
            self.assertEqual(all_rows[a]['raw_A'],768)
            self.assertEqual(all_rows[a]['raw_hits'],384)
        self.assertEqual(all_rows['none']['ties'],384)
        self.assertEqual([all_rows[a]['correct'] for a in order.ARMS],
                         [192,288,288,0,384])

    def test_direction_signs_and_transition_audit(self):
        for cell,diff,key,num in [('ordinary',50,'-AA',192), ('observed_oppose',-50,'-AB',96)]:
            c = self.result['contrasts'][cell]
            self.assertEqual([c[x+'_pp'] for x in ('delta','lower','upper')],[diff]*3)
            self.assertEqual(c['transitions'],{key:num})
            self.assertEqual((c['positive_blocks'],c['negative_blocks']),
                             (48,0) if diff>0 else (0,48))

    def test_strict_alignment(self):
        a,b,*rest = self.inputs
        with self.assertRaises(AssertionError):
            read_fake([b,a,*rest])
        with self.assertRaises(AssertionError):
            read_fake([a,a,*rest])
        with self.assertRaises(AssertionError):
            read_fake([dict(a,label='B'),b,*rest])
        with self.assertRaises(AssertionError):
            read_fake(self.inputs[:-1])


if __name__=='__main__':
    unittest.main()
