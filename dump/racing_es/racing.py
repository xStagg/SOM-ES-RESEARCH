"""Deterministic racing simulation. No graphics or optimizer dependency."""
from dataclasses import dataclass
import math
import numpy as np

POINTS = [(200,150),(720,150),(850,280),(800,500),(600,570),(350,500),(180,550),(120,350)]

class Track:
    def __init__(self, points=None, width=100):
        self.points = np.asarray(POINTS if points is None else points, dtype=float)
        self.width = float(width)
        if self.points.ndim != 2 or self.points.shape[1] != 2 or len(self.points) < 3:
            raise ValueError('Track requires at least three 2D points.')
        if not np.isfinite(self.points).all() or not math.isfinite(self.width) or self.width <= 0:
            raise ValueError('Track coordinates and width must be finite; width must be positive.')
        self.vectors = np.roll(self.points, -1, axis=0) - self.points
        self.lengths = np.linalg.norm(self.vectors, axis=1)
        if np.any(self.lengths <= 0):
            raise ValueError('Consecutive track points must differ.')
        self.offsets = np.r_[0., np.cumsum(self.lengths)[:-1]]
        self.length = float(self.lengths.sum())

    def project(self, position):
        p = np.asarray(position)
        t = np.clip(np.sum((p-self.points)*self.vectors, axis=1) / self.lengths**2, 0, 1)
        closest = self.points + t[:,None]*self.vectors
        distances = np.linalg.norm(closest-p, axis=1)
        i = int(np.argmin(distances))
        return float(distances[i]), float(self.offsets[i]+t[i]*self.lengths[i]), i

    def contains(self, position, radius=0):
        return self.project(position)[0] + radius <= self.width/2

    def raycast(self, position, angle, max_range=200., spacing=2.):
        direction = np.array([math.cos(angle), math.sin(angle)])
        origin = np.asarray(position)
        if not self.contains(origin):
            return 0.
        distances = np.arange(spacing, max_range, spacing)
        distances = np.r_[distances, max_range]
        samples = origin + distances[:,None]*direction
        relative = samples[:,None,:] - self.points[None,:,:]
        t = np.clip(np.sum(relative*self.vectors[None,:,:], axis=2)/self.lengths[None,:]**2, 0, 1)
        nearest = self.points[None,:,:] + t[:,:,None]*self.vectors[None,:,:]
        off = np.min(np.linalg.norm(samples[:,None,:]-nearest, axis=2), axis=1) > self.width/2
        hits = np.flatnonzero(off)
        if not len(hits):
            return float(max_range)
        j = int(hits[0])
        low = 0. if j == 0 else float(distances[j-1])
        high = float(distances[j])
        for _ in range(8):
            mid = (low+high)/2
            if self.contains(origin+mid*direction): low = mid
            else: high = mid
        return (low+high)/2

@dataclass
class Config:
    physics_dt: float = 1/120
    action_repeat: int = 4
    max_time: float = 60.
    stall_time: float = 8.
    time_penalty: float = 2.
    finish_bonus: float = 500.
    sensor_range: float = 200.
    max_speed: float = 280.
    acceleration: float = 160.
    braking: float = 300.
    drag: float = .5
    wheelbase: float = 24.
    max_steer: float = math.radians(25)

    def __post_init__(self):
        for name, value in vars(self).items():
            if not math.isfinite(value) or value < 0:
                raise ValueError(f'{name} must be finite and nonnegative.')
        for name in ('physics_dt','max_time','stall_time','sensor_range','max_speed','wheelbase'):
            if getattr(self,name) <= 0: raise ValueError(f'{name} must be positive.')
        if type(self.action_repeat) is not int or self.action_repeat < 1:
            raise ValueError('action_repeat must be a positive integer.')

class RacingEnv:
    """Six normalized observations; action=[steering, signed throttle]."""
    sensor_angles = np.radians([-90,-45,0,45,90])
    car_length, car_width = 28., 16.

    def __init__(self, track=None, config=None):
        self.track = Track() if track is None else track
        self.config = Config() if config is None else config
        self.control_dt = self.config.physics_dt*self.config.action_repeat
        self.radius = math.hypot(self.car_length/2, self.car_width/2)
        self._ready = False

    def reset(self):
        self.position = self.track.points[0].copy()
        v = self.track.vectors[0]
        self.heading = math.atan2(v[1],v[0])
        self.speed = 0.
        self.steps = 0
        self.progress = self.best_progress = self.anchor = 0.
        self.last_progress_time = 0.
        self.previous_s = self.track.project(self.position)[1]
        self.next_checkpoint = 1
        self.reason = None
        self.fitness = 0.
        self._ready = True
        if not self.track.contains(self.position,self.radius):
            raise ValueError('Car does not fit at the spawn point.')
        return self._observe(), self.info()

    @property
    def elapsed(self): return self.steps*self.config.physics_dt

    @property
    def done(self): return self.reason is not None

    def info(self):
        return dict(fitness=float(self.fitness), progress=float(self.progress),
                    progress_fraction=float(self.progress/self.track.length),
                    elapsed=self.elapsed, physics_steps=self.steps,
                    reason=self.reason, finished=self.reason=='finished',
                    checkpoints=min(self.next_checkpoint-1,len(self.track.points)))

    def _observe(self):
        self.distances = np.array([self.track.raycast(self.position,self.heading+a,self.config.sensor_range)
                                   for a in self.sensor_angles])
        return np.r_[self.distances/self.config.sensor_range,self.speed/self.config.max_speed].astype(np.float32)

    def step(self, action):
        if not self._ready or self.done:
            raise RuntimeError('Call reset() before starting or restarting an episode.')
        action = np.asarray(action,dtype=float)
        if action.shape != (2,) or not np.isfinite(action).all():
            raise ValueError('Action must be two finite values: [steering, acceleration].')
        steer, accel = np.clip(action,-1,1)
        c = self.config
        old_fitness = self.fitness
        for _ in range(c.action_repeat):
            self.speed = float(np.clip(self.speed + (max(accel,0)*c.acceleration
                - max(-accel,0)*c.braking - c.drag*self.speed)*c.physics_dt,0,c.max_speed))
            self.heading += self.speed/c.wheelbase*math.tan(steer*c.max_steer)*c.physics_dt
            self.heading = (self.heading+math.pi)%(2*math.pi)-math.pi
            self.position += self.speed*c.physics_dt*np.array([math.cos(self.heading),math.sin(self.heading)])
            self.steps += 1
            if not self.track.contains(self.position,self.radius):
                self.reason = 'crash'
            else:
                _, s, _ = self.track.project(self.position)
                delta = (s-self.previous_s+self.track.length/2)%self.track.length-self.track.length/2
                self.progress += delta
                self.previous_s = s
                self.best_progress = max(self.best_progress,self.progress)
                if self.best_progress >= self.anchor+5:
                    self.anchor = self.best_progress
                    self.last_progress_time = self.elapsed
                n = len(self.track.points)
                if self.next_checkpoint <= n:
                    target = self.track.points[self.next_checkpoint%n]
                    if np.linalg.norm(self.position-target) <= self.track.width*.45:
                        self.next_checkpoint += 1
                if self.next_checkpoint > n and self.progress >= self.track.length:
                    self.reason = 'finished'
                elif self.elapsed >= c.max_time:
                    self.reason = 'time_limit'
                elif self.elapsed-self.last_progress_time >= c.stall_time:
                    self.reason = 'no_progress'
            self.fitness = min(self.progress,self.track.length)-c.time_penalty*self.elapsed
            if self.reason == 'finished': self.fitness += c.finish_bonus
            if self.done: break
        terminated = self.reason in ('crash','finished','no_progress')
        truncated = self.reason == 'time_limit'
        return self._observe(), float(self.fitness-old_fitness), terminated, truncated, self.info()
