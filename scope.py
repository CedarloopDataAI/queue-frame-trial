"""Proposed caller-side contract, separate from the frozen model experiments.

Limited to the positive integer-rate, stable, single-server FIFO family in the
report. Assumes Poisson arrivals, exponential service, no loss or priorities.
Every input rate is per minute. All returned times include service.
"""
from dataclasses import dataclass
import math


@dataclass(frozen=True)
class Desk:
    arrivals_per_minute: int
    services_per_minute: int
    in_system_including_service: int | None = None

    def __post_init__(self):
        a,m,n=self.arrivals_per_minute,self.services_per_minute,self.in_system_including_service
        if type(a) is not int or type(m) is not int or not 0<a<m<=1_000_000_000:
            raise ValueError('expected stable integer rates per minute')
        if n is not None and (type(n) is not int or not 0<=n<=1_000_000_000):
            raise ValueError('expected a nonnegative integer count including any job in service')


@dataclass(frozen=True)
class Decision:
    target: str
    source: str
    total_minutes: tuple[float,float]
    choice: str | None


def decide(left: Desk,right: Desk,*,target: str,queue=None) -> Decision:
    """Explicit target is mandatory. None indicates equal or unresolved times."""
    pair=(left,right)
    if any(type(d) is not Desk for d in pair):
        raise ValueError('expected a pair of Desk records')
    if target=='observed':
        if any(d.in_system_including_service is None for d in pair):
            raise ValueError('missing current occupancy, including anyone in service')
        # A separate conditional estimator. Never request stationary output here.
        times=tuple((d.in_system_including_service+1)/d.services_per_minute for d in pair)
        source='exponential residual service and FIFO'
    elif target=='ordinary':
        if not callable(queue):
            raise ValueError('supply queue_mm1.queue or a verified replay')
        def estimate(d):
            value=queue(dict(arrival_rate=d.arrivals_per_minute,service_rate=d.services_per_minute))
            if (not isinstance(value,dict) or value.get('stable') is not True
                    or value.get('model')!='stationary M/M/1'):
                raise ValueError('expected a stable stationary M/M/1 response')
            t=value.get('mean_system_time')
            if type(t) not in (int,float) or not 0<t<=1_000_000_000 or not math.isfinite(t):
                raise ValueError('missing or invalid mean system time')
            return float(t)
        times=tuple(map(estimate,pair))
        source='stationary M/M/1 mean system time'
    else:
        raise ValueError('choose ordinary or observed explicitly')
    a,b=times
    # Conservative abstention at floating-point resolution.
    choice=None if abs(a-b)<=4*math.ulp(max(times)) else ('A' if a<b else 'B')
    return Decision(target,source,times,choice)
