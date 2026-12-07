from resemblyzer import VoiceEncoder,preprocess_wav #type:ignore
import numpy as np
import io
import librosa #type:ignore
import streamlit as st  # type:ignore
import time


@st.cache_resource
def load_voice_encoder():
    return VoiceEncoder()

def get_voice_embedding(audio_bytes):
    try:
        encoder=load_voice_encoder()
        audio,sample_rate=librosa.load(io.BytesIO(audio_bytes),sr=16000)
        wav=preprocess_wav(audio)
        embedding=encoder.embed_utterance(wav)
        return embedding.tolist()
    except Exception as e:
        st.error("Voice Recog error")
        time.sleep(3)
        return None

def identify_speaker(new_embedding,candidates_dict,threshold=0.65):
    if new_embedding is None or not candidates_dict:
        return None,0.0
    best_sid=None
    best_score=-1.0

    for sid,stored_embedding in candidates_dict.items():
        if stored_embedding:
            similarity=np.dot(new_embedding,stored_embedding)
            if similarity>=best_score:
                best_score=similarity
                best_sid=sid
    if best_score>=threshold:
        return best_sid,best_score

    return  None,best_score


def process_bulk_audio(audio_bytes, candidates_dict, threshold=0.55):
    audio, sample_rate = librosa.load(io.BytesIO(audio_bytes), sr=16000)
    if not audio.size or not np.any(audio):
        raise ValueError("The recording contains no audio.")

    encoder = load_voice_encoder()
    results = {}
    analyzed = False
    for start, end in librosa.effects.split(audio, top_db=30):
        if end - start < sample_rate * 0.5:
            continue
        wav = preprocess_wav(audio[start:end])
        if not wav.size:
            continue
        analyzed = True
        embedding = encoder.embed_utterance(wav)
        student_id, score = identify_speaker(embedding, candidates_dict, threshold)
        if student_id is not None:
            results[student_id] = max(score, results.get(student_id, score))

    if not analyzed:
        raise ValueError("The recording contains no usable speech segments.")
    return results
