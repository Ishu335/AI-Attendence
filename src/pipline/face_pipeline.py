
import time
import numpy as np
import streamlit as st  #type:ignore
from insightface.app import FaceAnalysis #type:ignore


@st.cache_resource
def load_detector_models():
    start = time.perf_counter()

    app = FaceAnalysis(
        name="buffalo_l", #large Model
        # name="buffalo_sc", #small Model
        providers=["CPUExecutionProvider"]
    )
    app.prepare(
        ctx_id=0,
        det_size=(512,512)
    )

    print(f"Model Loading Time: {time.perf_counter() - start:.3f} sec")
    return app



def check_face(img):
    start = time.perf_counter()

    detector = load_detector_models()
    faces = detector.get(img)

    print(f"Face Detection Time: {time.perf_counter() - start:.3f} sec")
    return faces



def match_face(embedding, candidates, threshold=0.5):
    sample = np.asarray(embedding, dtype=float)
    norm = np.linalg.norm(sample)
    if sample.ndim != 1 or not np.isfinite(norm) or norm == 0:
        return None

    best_id = None
    best_score = -1.0
    for student_id, vector in candidates.items():
        stored = np.asarray(vector, dtype=float)
        if stored.shape != sample.shape:
            continue
        stored_norm = np.linalg.norm(stored)
        if not np.isfinite(stored_norm) or stored_norm == 0:
            continue
        score = np.dot(sample, stored) / (norm * stored_norm)
        if score > best_score:
            best_score = score
            best_id = student_id
    return best_id if best_score >= threshold else None
