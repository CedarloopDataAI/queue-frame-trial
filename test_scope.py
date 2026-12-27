"""Check the post-experiment adapter and measure target-label sensitivity.

This reuses frozen engine records and never reads predictions. Run it as a
program to see the uniform-grid decision costs in seconds per ticket.
"""
from fractions import Fraction as F
from pathlib import Path
from statistics import mean
import json
import unittest

from scope import Desk,decide


def records(root,name):
    return [json.loads(s) for s in (root/(name+'.jsonl')).read_text().splitlines()]


def replay(root):
    items=records(root,'items')
    calls=records(root,'calls')
    cache={}
    for c in calls:
        q=c['request']
        key=q['arrival_rate'],q['service_rate']
        if cache.setdefault(key,c['response'])!=c['response']:
            raise ValueError('inconsistent duplicate call')
    def queue(q):
        return cache[q['arrival_rate'],q['service_rate']]
    out=[]
    for row in items:
        target=row['scope']
        left,right=desks=[Desk(*r) for r in row['inputs']]
        # Independent no-engine baseline using integer cross products.
        (a,b,n),(c,d,m)=row['inputs']
        code='AB'[int(b-a<d-c)] if target=='ordinary' else 'AB'[int((n+1)*d>(m+1)*b)]
        decisions={k:decide(*desks,target=k,queue=queue) for k in ('observed','ordinary')}
        choices={k:v.choice for k,v in decisions.items()}
        choices['matched']=choices[target]
        choices['formula']=code
        choices['wrong_flag']=choices['observed' if target=='ordinary' else 'ordinary']
        values=list(map(F,row['times']))
        if choices['matched']!=row['gold'] or code!=row['gold']:
            raise ValueError('unexpected disagreement on frozen fixture')
        if [float(t) for t in values]!=list(decisions[target].total_minutes):
            raise ValueError('time differs from rational reference')
        penalties={k:60*(values['AB'.index(v)]-min(values)) for k,v in choices.items()}
        out.append(dict(item=row['item'],scope=target,relation=row['relation'],seconds=penalties))
    return out


class Scope(unittest.TestCase):
    def test_missing_flag_or_count(self):
        for flag in ['now?',None,'observed']:
            with self.assertRaises(ValueError):
                decide(Desk(2,7,3),Desk(11,15),target=flag,queue=lambda _:self.fail('unexpected call'))

    def test_no_calls_for_known_state(self):
        q=decide(Desk(2,7,3),Desk(11,15,2),target='observed',queue=lambda _:self.fail('unexpected call'))
        self.assertEqual(q.choice,'B')
        self.assertEqual(q.total_minutes,(4/7,3/15))
        self.assertEqual(decide(Desk(2,3,0),Desk(1,4,0),target='observed').total_minutes,(1/3,1/4))

    def test_ordinary_output_names_and_ties(self):
        def records_with_misleading_wait(q):
            self.assertEqual(set(q),{'arrival_rate','service_rate'})
            return dict(model='stationary M/M/1',stable=True,mean_wait_queue=0,
                        mean_system_time=1/(q['service_rate']-q['arrival_rate']))
        r=decide(Desk(2,7),Desk(11,15),target='ordinary',queue=records_with_misleading_wait)
        self.assertEqual((r.choice,r.total_minutes),('A',(1/5,1/4)))
        z=decide(Desk(2,7),Desk(3,8),target='ordinary',queue=records_with_misleading_wait)
        self.assertIsNone(z.choice)

    def test_bad_response(self):
        valid=dict(stable=True,model='stationary M/M/1',mean_system_time=1)
        for patch in [dict(stable=False),dict(model='other'),dict(mean_system_time=None),
                      dict(mean_system_time=float('nan')),dict(mean_system_time=True)]:
            with self.assertRaises(ValueError):
                decide(Desk(2,4),Desk(2,3),target='ordinary',queue=lambda _:{**valid,**patch})

    def test_invalid_inputs(self):
        for x in [(1,1,0),(2,1,4),(1,3,True),(1,3,-1),(True,4,2),(1,3,2.5)]:
            with self.assertRaises(ValueError):
                Desk(*x)

    def test_both_panels(self):
        for root,count in [('design',384),('holdout',768)]:
            rows=replay(Path(__file__).resolve().parent/root)
            self.assertEqual(len(rows),count)
            self.assertTrue(all(r['seconds']['matched']==r['seconds']['formula']==0 for r in rows))
            for method,errors in [('ordinary',count//4),('observed',count//4),('wrong_flag',count//2)]:
                self.assertEqual(sum(r['seconds'][method]>0 for r in rows),errors)


if __name__=='__main__':
    for folder in ['design','holdout']:
        rows=replay(Path(__file__).resolve().parent/folder)
        print(folder,len(rows),'items')
        for method in ['matched','formula','ordinary','observed','wrong_flag']:
            costs=[r['seconds'][method] for r in rows]
            print(method,'wrong',sum(v>0 for v in costs),
                  'mean seconds lost',round(float(mean(costs)),5),'worst',round(float(max(costs)),5))
