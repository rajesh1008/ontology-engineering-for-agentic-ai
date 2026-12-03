"""Section 2.1 lab, part 1: how a tokenizer splits words (tiktoken encodings)."""
import tiktoken

WORDS = ["refrigerator", " refrigerator", "fridge", "FL340-2291", "रेफ्रिजरेटर"]
for name in ["cl100k_base", "o200k_base"]:
    enc = tiktoken.get_encoding(name)
    print(f"Encoding {name}")
    for w in WORDS:
        ids = enc.encode(w)
        pieces = [enc.decode_single_token_bytes(i) for i in ids]
        shown = " | ".join(p.decode("utf-8", errors="replace") for p in pieces)
        print(f"  {w!r:18} {len(ids):2} tokens   {shown}")
