import unittest
import numpy as np
from racing import RacingEnv, Config, Track
from controller import NeuralPolicy, evaluate, rollout, DemoController

class Tests(unittest.TestCase):
    def test_geometry_and_sensors(self):
        env = RacingEnv()
        obs,_ = env.reset()
        self.assertEqual(obs.shape,(6,))
        env.position[:] = [400., 150.]
        env._observe()
        np.testing.assert_allclose(env.distances,[50,50*2**.5,200,50*2**.5,50],atol=.02)
        self.assertTrue(np.all((obs>=0)&(obs<=1)))
        self.assertFalse(env.track.contains((500,350)))

    def test_idle_reward_and_determinism(self):
        env = RacingEnv()
        a = rollout(lambda obs: [0,0],env)
        b = rollout(lambda obs: [0,0],env)
        self.assertEqual(a,b)
        self.assertEqual(a['reason'],'no_progress')
        self.assertAlmostEqual(a['fitness'],a['total_reward'])
        with self.assertRaises(RuntimeError): env.step([0,0])

    def test_straight_crash(self):
        result = rollout(lambda obs: [0,1])
        self.assertEqual(result['reason'],'crash')
        self.assertAlmostEqual(result['fitness'],result['total_reward'])

    def test_time_limit(self):
        env = RacingEnv(config=Config(max_time=.1))
        env.reset()
        while True:
            _,_,terminated,truncated,info = env.step([0,0])
            if terminated or truncated: break
        self.assertFalse(terminated)
        self.assertTrue(truncated)
        self.assertEqual(info['reason'],'time_limit')

    def test_action_validation(self):
        env = RacingEnv()
        with self.assertRaises(RuntimeError): env.step([0,0])
        env.reset()
        for action in ([0], [0,0,0], [float('nan'),0]):
            with self.assertRaises(ValueError): env.step(action)

    def test_policy_interface(self):
        theta = np.zeros(NeuralPolicy.parameter_count)
        policy = NeuralPolicy(theta)
        np.testing.assert_array_equal(policy(np.zeros(6)),[0,0])
        self.assertTrue(np.isfinite(evaluate(theta)))

    def test_demo_finishes(self):
        env = RacingEnv()
        result = rollout(DemoController(env),env)
        self.assertTrue(result['finished'],result)
        self.assertAlmostEqual(result['fitness'],result['total_reward'])

if __name__ == '__main__': unittest.main()
