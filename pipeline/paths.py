"""Smooth a person's scattered posts into a continuous path."""
import numpy as np

BANDWIDTH = 6.0  # weeks


def topic_positions(bank, vecs):
    """Place each bank post at the average position of its topic.

    How a post is worded moves its vector more than months of drift do. Without this step the
    detector finds none of the planted pairs.
    """
    topics = np.array([b["topic"] for b in bank])
    return np.array([vecs[topics == t].mean(0) for t in topics])


def smooth(weeks, vecs, at, bandwidth=BANDWIDTH):
    """Position and weekly velocity at each time in `at`.

    Fits a straight line around each time, weighting nearby posts more (Gaussian).
    A plain average would lag behind at the end of the history, which is where we predict from.
    """
    weeks, at = np.asarray(weeks, float), np.atleast_1d(np.asarray(at, float))
    pos, vel = [], []
    for t in at:
        dt = weeks - t
        w = np.exp(-0.5 * (dt / bandwidth) ** 2)
        w /= w.sum()
        mean_t, mean_x = w @ dt, w @ vecs
        centred = dt - mean_t
        slope = (w * centred) @ (vecs - mean_x) / (w @ centred**2)
        pos.append(mean_x - slope * mean_t)
        vel.append(slope)
    return np.array(pos), np.array(vel)
