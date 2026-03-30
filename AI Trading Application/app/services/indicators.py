import numpy as np

def sma(data, window=5):
    return float(np.mean(data[-window:]))

def rsi(data, period=14):
    deltas = np.diff(data)
    gains = np.maximum(deltas, 0)
    losses = abs(np.minimum(deltas, 0))

    avg_gain = np.mean(gains[-period:])
    avg_loss = np.mean(losses[-period:])

    if avg_loss == 0:
        return 100

    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))