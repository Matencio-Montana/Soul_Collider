"""Turn texts into vectors, on a Modal GPU or on this computer."""
import modal
import numpy as np

import config

image = (
    modal.Image.debian_slim(python_version="3.13")
    .uv_sync(groups=["embed"], uv_version="0.13.16")
    .add_local_python_source("config", "pipeline")
)
app = modal.App("soul-collider", image=image)


def encode(texts):
    from sentence_transformers import SentenceTransformer

    model = SentenceTransformer(config.EMBED_MODEL, revision=config.EMBED_REVISION)
    return model.encode(texts, normalize_embeddings=True).astype(np.float32)


@app.function(gpu="T4", timeout=600, retries=2)
def encode_on_gpu(texts):
    return encode(texts)


def embed(texts, local=False, batch=256):
    """One 384-number vector per text, in the same order."""
    if local:
        return encode(texts)
    batches = [texts[i:i + batch] for i in range(0, len(texts), batch)]
    with modal.enable_output(), app.run():
        return np.concatenate(list(encode_on_gpu.map(batches)))
