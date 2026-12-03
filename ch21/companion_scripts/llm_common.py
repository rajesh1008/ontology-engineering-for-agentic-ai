"""Shared helpers for Labs 8-12: the local language model, the bulletin texts, and the Saffron graph."""
import glob, re, yaml
from rdflib import Graph, Namespace

SAF = Namespace("https://example.org/saffron#")
MODEL_PATH = glob.glob("models/models--Qwen--Qwen2.5-1.5B-Instruct-GGUF/snapshots/*/qwen2.5-1.5b-instruct-q4_k_m.gguf")[0]
_llm = None

def llm():
    global _llm
    if _llm is None:
        from llama_cpp import Llama
        _llm = Llama(model_path=MODEL_PATH, n_ctx=4096, seed=7, verbose=False)
    return _llm

def ask(system, user, max_tokens=220, json_schema=None):
    """One chat turn at temperature 0, so reruns give the same text."""
    kw = {"response_format": {"type": "json_object", "schema": json_schema}} if json_schema else {}
    out = llm().create_chat_completion(messages=[{"role": "system", "content": system},
                                                 {"role": "user", "content": user}],
                                       temperature=0.0, max_tokens=max_tokens, **kw)
    return out["choices"][0]["message"]["content"].strip()

def bulletins():
    """{id: {'meta': front-matter dict, 'text': body}} for docs/SB-*.md"""
    docs = {}
    for path in sorted(glob.glob("pack/docs/SB-*.md")):
        _, front, body = open(path).read().split("---", 2)
        meta = yaml.safe_load(front)
        docs[meta["id"]] = {"meta": meta, "text": body.strip()}
    return docs

def saffron_graph():
    g = Graph()
    for f in ["pack/saffron-core.ttl", "pack/data.ttl", "pack/bulletins.ttl"]:
        g.parse(f)
    return g

def tokens(text):
    return re.findall(r"[a-z0-9]+", text.lower())
