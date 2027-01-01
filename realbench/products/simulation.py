"""Observe the upstream Gymnasium CartPole environment. No device control or app imitation."""

import hashlib
import math
import struct
import time

from ..encoding import require


def exercise():
    import gymnasium as gym

    require(gym.__version__ == "1.2.3", "install the pinned Gymnasium")
    env = gym.make("CartPole-v1", render_mode="rgb_array")
    episodes = []
    try:
        for seed in range(5):
            state, _ = env.reset(seed=seed)
            frames = set()
            trace = hashlib.sha256()
            reward = 0
            started = time.monotonic_ns()
            for step in range(1, 501):
                require(all(math.isfinite(float(n)) for n in state), "bad state")
                # The reference controller uses the observed pole angle and angular velocity.
                choice = int(state[2] + 0.22 * state[3] > 0)
                require(env.action_space.contains(choice), "invalid control")
                state, score, failed, limit, _ = env.step(choice)
                trace.update(struct.pack("<ffffi", *state, choice))
                reward += score
                if step in {1, 125, 250, 375, 500}:
                    image = env.render()
                    require(image.shape == (400, 600, 3), "render missing")
                    frames.add(hashlib.sha256(image.tobytes()).hexdigest())
                if failed or limit:
                    break
            require(
                limit and not failed and reward == step == 500 and len(frames) >= 3,
                "pole fell or no moving image",
            )
            episodes.append(
                dict(
                    seed=seed,
                    steps=step,
                    score=int(reward),
                    end="TimeLimit",
                    frames=len(frames),
                    trajectory=trace.hexdigest(),
                    duration_ms=round((time.monotonic_ns() - started) / 1e6, 3),
                )
            )
    finally:
        env.close()
    return dict(product="Gymnasium", version=gym.__version__, environment="CartPole-v1", episodes=episodes)
