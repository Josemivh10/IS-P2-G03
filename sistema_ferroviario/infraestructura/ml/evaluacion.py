"""Métricas de evaluación (bloque 3).

Con clases tan desbalanceadas, la exactitud no sirve: un modelo que nunca
avisa acierta más del 99 %. Se informa de precisión, recall, F1, PR-AUC y la
matriz de confusión. El umbral de decisión se elige en validación (máximo F1),
nunca en la prueba.
"""

import numpy as np
from sklearn.metrics import average_precision_score, precision_recall_curve


def elegir_umbral(y: np.ndarray, probabilidades: np.ndarray) -> float:
    """Umbral que maximiza el F1. Sin positivos no hay nada que optimizar: 0,5."""
    y = np.asarray(y)
    if y.sum() == 0:
        return 0.5
    precision, recall, umbrales = precision_recall_curve(y, probabilidades)
    f1 = 2 * precision * recall / np.maximum(precision + recall, 1e-12)
    return float(umbrales[int(np.argmax(f1[:-1]))])


def evaluar(y: np.ndarray, probabilidades: np.ndarray, umbral: float) -> dict:
    y = np.asarray(y).astype(bool)
    prediccion = np.asarray(probabilidades) >= umbral
    vp = int((prediccion & y).sum())
    fp = int((prediccion & ~y).sum())
    fn = int((~prediccion & y).sum())
    vn = int((~prediccion & ~y).sum())
    precision = vp / (vp + fp) if vp + fp else 0.0
    recall = vp / (vp + fn) if vp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "umbral": float(umbral),
        "positivos": int(y.sum()),
        "muestras": int(len(y)),
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "pr_auc": float(average_precision_score(y, probabilidades)) if y.any() else None,
        "matriz": {"vp": vp, "fn": fn, "fp": fp, "vn": vn},
    }
