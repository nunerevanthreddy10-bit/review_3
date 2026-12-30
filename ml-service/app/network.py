"""Runs the trained Keras network with NumPy, so the server does not need TensorFlow."""

import numpy as np


class DenseNetwork:
    """A stack of ReLU layers with one linear output, preceded by standard scaling."""

    def __init__(self, mean, scale, layers):
        self.mean = np.asarray(mean, dtype=float)
        self.scale = np.asarray(scale, dtype=float)
        self.layers = [(np.asarray(w, dtype=float), np.asarray(b, dtype=float)) for w, b in layers]

    @classmethod
    def from_keras(cls, model, scaler):
        weights = [layer.get_weights() for layer in model.layers if layer.get_weights()]
        return cls(scaler.mean_, scaler.scale_, weights)

    def predict(self, x):
        out = (np.asarray(x, dtype=float) - self.mean) / self.scale
        for i, (w, b) in enumerate(self.layers):
            out = out @ w + b
            if i < len(self.layers) - 1:
                out = np.maximum(out, 0.0)
        return out.ravel()
