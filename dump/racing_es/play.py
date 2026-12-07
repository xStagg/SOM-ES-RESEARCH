"""python play.py [--demo | --policy best.npy] [--record actions.npy]
Replay recorded actions: python play.py --replay actions.npy
"""
import argparse
import math
import numpy as np
import pygame
from racing import RacingEnv
from controller import NeuralPolicy, DemoController

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--demo',action='store_true')
    group.add_argument('--policy')
    group.add_argument('--replay')
    parser.add_argument('--record')
    args = parser.parse_args()
    env = RacingEnv()
    obs,info = env.reset()
    policy = NeuralPolicy.load(args.policy) if args.policy else DemoController(env) if args.demo else None
    replay = np.load(args.replay,allow_pickle=False) if args.replay else None
    if replay is not None and (replay.ndim != 2 or replay.shape[1] != 2 or not np.isfinite(replay).all()):
        raise ValueError('Replay must be an N x 2 finite action array.')
    pygame.init()
    screen = pygame.display.set_mode((1000,700))
    pygame.display.set_caption('Racing ES - environment only')
    font = pygame.font.Font(None,25)
    clock = pygame.time.Clock()
    accumulator = 0.
    running, sensors, circle, paused = True, True, False, False
    history = []
    replay_index = 0
    try:
        while running:
            frame = min(clock.tick(60)/1000,.1)
            for event in pygame.event.get():
                if event.type == pygame.QUIT: running = False
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE: running = False
                    if event.key == pygame.K_SPACE: paused = not paused
                    if event.key == pygame.K_s: sensors = not sensors
                    if event.key == pygame.K_c: circle = not circle
                    if event.key == pygame.K_r:
                        obs,info = env.reset()
                        accumulator, replay_index, history = 0.,0,[]
            if not paused: accumulator += frame
            keys = pygame.key.get_pressed()
            while accumulator >= env.control_dt:
                if not env.done:
                    if replay is not None:
                        action = replay[replay_index] if replay_index < len(replay) else None
                    elif policy is not None: action = policy(obs)
                    else:
                        action = [int(keys[pygame.K_RIGHT])-int(keys[pygame.K_LEFT]),
                                  int(keys[pygame.K_UP])-int(keys[pygame.K_DOWN])]
                    if action is not None:
                        obs,reward,terminated,truncated,info = env.step(action)
                        history.append(np.asarray(action).copy())
                        replay_index += 1
                accumulator -= env.control_dt
            screen.fill((38,105,58))
            points = [tuple(p) for p in env.track.points]
            for color,width in [((220,220,220),env.track.width+8),((65,68,75),env.track.width)]:
                pygame.draw.lines(screen,color,True,points,round(width))
                for p in points: pygame.draw.circle(screen,color,p,round(width/2))
            pygame.draw.lines(screen,(220,190,70),True,points,2)
            if not env.done:
                target = points[env.next_checkpoint%len(points)]
                pygame.draw.circle(screen,(190,100,255),target,round(env.track.width*.45),2)
            if sensors:
                for a,d in zip(env.sensor_angles,env.distances):
                    endpoint = env.position+d*np.array([math.cos(env.heading+a),math.sin(env.heading+a)])
                    color = (255,200,70) if d < env.config.sensor_range else (100,210,255)
                    pygame.draw.line(screen,color,env.position,endpoint,1)
                    pygame.draw.circle(screen,color,endpoint,3)
            f = np.array([math.cos(env.heading),math.sin(env.heading)])
            r = np.array([-f[1],f[0]])
            corners = [env.position+x*f+y*r for x,y in [(14,-8),(14,8),(-14,8),(-14,-8)]]
            pygame.draw.polygon(screen,(240,80,80) if env.reason=='crash' else (70,160,250),corners)
            pygame.draw.line(screen,'white',env.position,env.position+14*f,3)
            if circle: pygame.draw.circle(screen,'white',env.position,math.ceil(env.radius),1)
            status = env.reason or ('paused' if paused else 'driving')
            lines = [f'{status} | speed {env.speed:.1f} px/s | time {env.elapsed:.1f}s',
                     f'Fitness {env.fitness:.1f} | progress {100*env.progress/env.track.length:.1f}%',
                     f'Checkpoints {info["checkpoints"]}/{len(points)} | sensors '+ ' '.join(f'{v:.2f}' for v in obs[:5]),
                     'Arrows: drive | R: reset | Space: pause | S: sensors | C: clearance | Esc: quit']
            for i,line in enumerate(lines): screen.blit(font.render(line,True,'white'),(15,12+26*i))
            pygame.display.flip()
    finally:
        if args.record:
            np.save(args.record,np.asarray(history,dtype=float).reshape(-1,2))
        pygame.quit()

if __name__ == '__main__': main()
