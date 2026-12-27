"""Secondary analysis of a single decision at independence and equilibrium.

Inputs are the two frozen sets of engine calls. No predictions, curated
snapshots or generated text enter this calculation. Rates are per minute.
"""
import csv
from fractions import Fraction as F
import json
from math import gcd, isclose, lcm
from pathlib import Path
import sys

CAPS = (0, 1, 2, 3, 4, 6, 7, 8, 12, 15, 16, 24, 31, 32)


def tail(p, m, q, n):
    """P(T1>T2), P(T1=T2) and E[(T1-T2)+], including all counts.

    T1=(1+N1)/m and T2=(1+N2)/n denote conditional means.
    P(N1>=i)=p**i and P(N2>=j)=q**j for nonnegative integers.
    """
    if not (0 < p < 1 and 0 < q < 1 and m > 0 and n > 0):
        raise ValueError('expected stable positive rates')
    g = gcd(m, n)
    u, v = m // g, n // g
    factor = 1 - p**u * q**v
    worse, loss = F(), F()
    for j in range(1, v + 1):
        k = (j * m) // n
        weight = (1 - q) * q**(j - 1) * p**k / factor
        worse += weight
        loss += weight * ((k + 1 / (1 - p)) / m - F(j, n))
    tie = (1 - p) * (1 - q) * p**(u - 1) * q**(v - 1) / factor
    return worse, tie, loss


def oracle_mean(p, m, q, n):
    """Independent cross-check by integrating the survival function."""
    d = lcm(m, n)
    g = gcd(m, n)
    cells = (p**(m * i // d) * q**(n * i // d) for i in range(d // g))
    return sum(cells, F()) / d / (1 - p**(m // g) * q**(n // g))


def bins(p, m, k):
    """Exact probabilities and means for a counter clipped at k."""
    if not isinstance(k, int) or k < 0:
        raise ValueError('invalid cap')
    values = [((1 - p) * p**i, F(i + 1, m)) for i in range(k)]
    values.append((p**k, (k + 1 / (1 - p)) / m))
    assert sum(w for w, value in values) == 1
    assert sum(w * value for w, value in values) == 1 / ((1 - p) * m)
    return values


def limited(p, m, q, n, k):
    left, right = bins(p, m, k), bins(q, n, k)
    return sum(a * b * min(x, y) for a, x in left for b, y in right)


def literal(p, m, q, n, k):
    """Mistakenly read K+ as K. On forecast ties choose the fixed faster desk."""
    left, right = bins(p, m, k), bins(q, n, k)
    # Compare the two naive forecasts, then charge the true conditional cost.
    return sum(a * b * (x if (i+1)*n <= (j+1)*m else y)
               for i, (a, x) in enumerate(left) for j, (b, y) in enumerate(right))


def calculate(panel, size):
    # Within each block the first engine response has the lower mean.
    calls = [json.loads(x) for x in (Path(panel) / 'calls.jsonl').read_text().splitlines()]
    assert len(calls) == 2 * size

    def unpack(call, ordinal):
        assert call['block'] == ordinal
        ask, answer = call['request'], call['response']
        a, m = ask['arrival_rate'], ask['service_rate']
        assert 0 < a < m and answer['stable'] is True
        assert isclose(answer['utilization'], a/m, rel_tol=1e-12)
        assert isclose(answer['mean_system_time'], 1/(m-a), rel_tol=1e-12)
        return F(a, m), m

    for i in range(size):
        p, m = unpack(calls[2*i], i)
        q, n = unpack(calls[2*i+1], i)
        baseline = 1 / ((1 - p) * m)
        other = 1 / ((1 - q) * n)
        assert baseline < other
        worse, tie, loss = tail(p, m, q, n)
        better, same, reverse_loss = tail(q, n, p, m)
        best = oracle_mean(p, m, q, n)
        assert tie == same and worse + tie + better == 1
        assert baseline - loss == other - reverse_loss == best
        assert 0 < loss < baseline
        costs = [limited(p, m, q, n, k) for k in CAPS]
        assert costs[0] == baseline and all(x >= y for x, y in zip(costs, costs[1:] + [best]))
        row = dict(panel=panel, block=i, lambda_fast=int(m*p), mu_fast=m,
                   lambda_other=int(n*q), mu_other=n, p_reverse=worse, p_tie=tie,
                   fixed_seconds=60*baseline, full_seconds=60*best, saved_seconds=60*loss)
        row.update({f'save_k{k}_seconds':60*(baseline-cost) for k, cost in zip(CAPS, costs)})
        for k in (1, 3, 7, 15):
            missed = literal(p, m, q, n, k) - costs[CAPS.index(k)]
            assert missed >= 0
            row[f'literal_penalty_k{k}_seconds'] = 60*missed
        yield row


def summarize(rows):
    def avg(k):
        return sum(r[k] for r in rows) / len(rows)
    print(rows[0]['panel'], len(rows), 'rate pairs')
    for k in ('p_reverse', 'p_tie', 'fixed_seconds', 'full_seconds', 'saved_seconds'):
        print(f'{k:>20}', f'{float(avg(k)):.8f}')
    print(' cap   mean saving (s)   share of gain    lowest share')
    for cap in CAPS:
        key = f'save_k{cap}_seconds'
        low = min(r[key] / r['saved_seconds'] for r in rows)
        print(f'{cap:4d} {float(avg(key)):17.8f} {float(avg(key)/avg("saved_seconds")):15.5%} {float(low):15.5%}')

    for k in (1, 3, 7, 15):
        name = f'literal_penalty_k{k}_seconds'
        print('naive minus calibrated', k, float(avg(name)), 'affected', sum(r[name] > 0 for r in rows))


if __name__ == '__main__':
    rows = []
    for name, size in (('design', 24), ('holdout', 48)):
        part = list(calculate(name, size))
        summarize(part)
        rows.extend(part)
    if sys.argv[1:] == ['--csv']:
        with Path('equilibrium.csv').open('w', newline='') as out:
            writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator='\n')
            writer.writeheader()
            for row in rows:
                writer.writerow({k: f'{float(v):.12f}' if isinstance(v, F) else v for k, v in row.items()})
