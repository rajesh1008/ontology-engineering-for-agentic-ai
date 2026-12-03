"""Download the two local models the labs use (about 1.2 GB in total, once)."""
from fastembed import TextEmbedding
from huggingface_hub import hf_hub_download
TextEmbedding("BAAI/bge-small-en-v1.5", cache_dir="models")          # 384-dim embeddings
print(hf_hub_download("Qwen/Qwen2.5-1.5B-Instruct-GGUF",
                      "qwen2.5-1.5b-instruct-q4_k_m.gguf", cache_dir="models"))
