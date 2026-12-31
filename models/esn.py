"""Echo state network in NumPy: fixed random reservoir, ridge-regression output.

Works on samples ESN_DT apart (every 4th simulator step).
"""
import numpy as np

ESN_DT = 0.02
WARMUP = 200


class ESN:
    def __init__(self, size=500, radius=0.9, input_scale=0.1, ridge=1e-6, seed=0):
        rng = np.random.default_rng(seed)
        weights = rng.uniform(-1, 1, (size, size)) * (rng.random((size, size)) < 0.05)
        self.w = weights * (radius / np.abs(np.linalg.eigvals(weights)).max())
        self.w_in = rng.uniform(-input_scale, input_scale, (size, 4))  # bias + x, y, z
        self.ridge = ridge
        self.mean = self.std = self.w_out = None

    def _update(self, r, u):
        return np.tanh(self.w @ r + self.w_in @ np.concatenate(([1.0], u)))

    def _features(self, r, u):
        # The squared states help with the symmetry of the Lorenz equations.
        return np.concatenate(([1.0], u, r, r * r))

    def fit(self, runs):
        """Fit the output weights on a list of separate runs of shape (n, 3)."""
        stacked = np.concatenate(runs)
        self.mean, self.std = stacked.mean(axis=0), stacked.std(axis=0)
        inputs, targets = [], []
        for run in runs:
            data = (run - self.mean) / self.std
            r = np.zeros(len(self.w))
            for i in range(len(data) - 1):
                r = self._update(r, data[i])
                if i >= WARMUP:
                    inputs.append(self._features(r, data[i]))
                    targets.append(data[i + 1])
        a, b = np.array(inputs), np.array(targets)
        gram = a.T @ a
        gram[np.diag_indices_from(gram)] += self.ridge
        self.w_out = np.linalg.solve(gram, a.T @ b).T
        return self

    def forecast(self, warmup, steps):
        """Drive the reservoir with the warm-up window, then run it on its own.

        Returns shape (steps + 1, 3); the first row is the last warm-up sample.
        """
        data = (np.asarray(warmup) - self.mean) / self.std
        r = np.zeros(len(self.w))
        for u in data[:-1]:
            r = self._update(r, u)
        out = np.empty((steps + 1, 3))
        out[0] = u = data[-1]
        with np.errstate(over="ignore", invalid="ignore"):
            for i in range(steps):
                r = self._update(r, u)
                u = out[i + 1] = self.w_out @ self._features(r, u)
            return out * self.std + self.mean

    def save(self, path):
        np.savez_compressed(path, w=self.w, w_in=self.w_in, w_out=self.w_out,
                            mean=self.mean, std=self.std)

    @classmethod
    def load(cls, path):
        model = cls.__new__(cls)
        with np.load(path) as data:
            for name in ("w", "w_in", "w_out", "mean", "std"):
                setattr(model, name, data[name])
        return model
