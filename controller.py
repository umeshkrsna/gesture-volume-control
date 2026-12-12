"""Camera-free gesture state machine. All times use monotonic seconds."""
from dataclasses import dataclass
import math

@dataclass(frozen=True)
class Config:
    min_ratio: float = 0.25
    max_ratio: float = 2.0
    smoothing_seconds: float = 0.15
    fist_hold_seconds: float = 0.3
    release_seconds: float = 0.25
    max_change_per_second: float = 0.5
    deadband: float = 0.01
    def __post_init__(self):
        if any(not math.isfinite(v) for v in vars(self).values()): raise ValueError('Configuration values must be finite')
        if not 0 <= self.min_ratio < self.max_ratio: raise ValueError('Calibration minimum must be below maximum')
        if min(self.smoothing_seconds,self.fist_hold_seconds,self.release_seconds,self.max_change_per_second)<=0: raise ValueError('Times and slew rate must be positive')
        if not 0 <= self.deadband < 1: raise ValueError('Deadband must be in [0,1)')

def distance(a,b): return math.hypot(a[0]-b[0],a[1]-b[1])

def pinch_ratio(points):
    """Normalize thumb/index distance by palm width; reject degenerate geometry."""
    if len(points)!=21 or any(len(p)<2 or not all(math.isfinite(x) for x in p[:2]) for p in points):
        raise ValueError('Expected 21 finite 2D landmarks')
    palm=distance(points[5],points[17])
    if palm<1e-6:raise ValueError('Palm width too small')
    return distance(points[4],points[8])/palm

def closed_fist(points):
    """Orientation-independent 2D heuristic, not a trained fist classifier."""
    if len(points)!=21:return False
    return sum(distance(points[t],points[0])<distance(points[pip],points[0])*0.85 for t,pip in [(8,6),(12,10),(16,14),(20,18)])>=3

class Controller:
    def __init__(self, config=None, initial_volume=0.35, initial_muted=False):
        self.config=config or Config()
        if not math.isfinite(initial_volume) or not 0<=initial_volume<=1:raise ValueError('Invalid initial volume')
        self.volume=initial_volume;self.muted=bool(initial_muted);self.armed=True
        self.last_time=None;self.fist_since=None;self.open_since=None;self.last_emitted=initial_volume
    def update(self, timestamp, ratio=None, fist=False, detected=True, paused=False):
        if not math.isfinite(timestamp) or (self.last_time is not None and timestamp<self.last_time):raise ValueError('Timestamps must be finite and monotonic')
        dt=0 if self.last_time is None else min(timestamp-self.last_time,0.1)
        self.last_time=timestamp
        if not detected or paused:
            self.fist_since=self.open_since=None
            return dict(volume=self.volume,muted=self.muted,emit=False,event='paused' if paused else 'no-hand')
        changed=False;event='tracking'
        if fist:
            self.open_since=None
            if self.fist_since is None:self.fist_since=timestamp
            if self.armed and timestamp-self.fist_since>=self.config.fist_hold_seconds:
                self.muted=not self.muted;self.armed=False;changed=True;event='mute-toggle'
        else:
            self.fist_since=None
            if self.open_since is None:self.open_since=timestamp
            if timestamp-self.open_since>=self.config.release_seconds:self.armed=True
            if ratio is not None and not self.muted:
                if not math.isfinite(ratio) or ratio<0:raise ValueError('Ratio must be finite and nonnegative')
                raw=max(0,min(1,(ratio-self.config.min_ratio)/(self.config.max_ratio-self.config.min_ratio)))
                target=self.volume+(1-math.exp(-dt/self.config.smoothing_seconds))*(raw-self.volume)
                step=self.config.max_change_per_second*dt
                self.volume=max(0,min(1,self.volume+max(-step,min(step,target-self.volume))))
                if abs(self.volume-self.last_emitted)>=self.config.deadband:
                    self.last_emitted=self.volume;changed=True
        return dict(volume=round(self.volume,6),muted=self.muted,emit=changed,event=event)
