"""Controller interface only. There is intentionally no training algorithm."""
import numpy as np
from racing import RacingEnv

class NeuralPolicy:
    input_size, hidden_size, output_size = 6, 16, 2
    parameter_count = 6*16+16+16*2+2  # 146

    def __init__(self, theta):
        theta = np.asarray(theta,dtype=float)
        if theta.shape != (self.parameter_count,) or not np.isfinite(theta).all():
            raise ValueError(f'Expected {self.parameter_count} finite parameters.')
        self.theta = theta.copy()
        self.w1 = self.theta[:96].reshape(6,16)
        self.b1 = self.theta[96:112]
        self.w2 = self.theta[112:144].reshape(16,2)
        self.b2 = self.theta[144:146]

    def __call__(self, observation):
        return np.tanh(np.tanh(np.asarray(observation)@self.w1+self.b1)@self.w2+self.b2)

    def save(self, path): np.save(path,self.theta)

    @classmethod
    def load(cls,path): return cls(np.load(path,allow_pickle=False))


def rollout(policy, env=None, record=False):
    env = RacingEnv() if env is None else env
    observation, info = env.reset()
    actions = []
    total_reward = 0.
    while True:
        action = np.asarray(policy(observation),dtype=float)
        observation, reward, terminated, truncated, info = env.step(action)
        total_reward += reward
        if record: actions.append(action.copy())
        if terminated or truncated: break
    result = dict(info)
    result['total_reward'] = total_reward
    if record: result['actions'] = np.asarray(actions)
    return result


def evaluate(theta, env=None):
    """Maximize this scalar with your own ES. Reuse env for repeated calls."""
    return rollout(NeuralPolicy(theta),env)['fitness']


class DemoController:
    """Privileged waypoint follower for simulator checks, NOT a learned policy."""
    def __init__(self, env): self.env = env

    def __call__(self, observation):
        e = self.env
        _,s,i = e.track.project(e.position)
        target_s = (s+65)%e.track.length
        j = int(np.searchsorted(e.track.offsets,target_s,side='right')-1)
        t = (target_s-e.track.offsets[j])/e.track.lengths[j]
        target = e.track.points[j]+t*e.track.vectors[j]
        direction = target-e.position
        error = (np.arctan2(direction[1],direction[0])-e.heading+np.pi)%(2*np.pi)-np.pi
        steer = np.clip(2.2*error,-1,1)
        target_speed = 65.
        accel = np.clip((target_speed-e.speed)/30,-1,1)
        return np.array([steer,accel])
