"""Does a LoRA GGUF load in llama-server, and does it change the answers?

  python -X utf8 eval/try_lora.py --gpu-free --lora untrained=path/a.gguf --lora trained=path/b.gguf

Starts the stock server once without and once with each adapter, asks the same few prompts greedily and prints for
every adapter how many answers differ from stock and how many have a leak. An untrained adapter must change
nothing (apart from rounding); a trained one must change something, otherwise its tensors were not applied.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)
import detect  # noqa: E402
import lfcore  # noqa: E402
import lfserver  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--lora", action="append", default=[], help="name=path, may be repeated")
    ap.add_argument("--langs", default="de,fr,hu,ru,ja,el")
    ap.add_argument("--server", default="clean")
    ap.add_argument("--max-tokens", type=int, default=300)
    ap.add_argument("--out", default=os.path.join(ROOT, "out", "try_lora"))
    ap.add_argument("--gpu-free", action="store_true")
    ap.add_argument("--local")
    a = ap.parse_args()
    if not a.gpu_free:
        sys.exit("this starts llama-server: pass --gpu-free when the GPU is free for it")
    cfg = lfcore.load_local(a.local)
    P = json.load(open(os.path.join(HERE, "prompts.json"), encoding="utf8"))
    prompts = [(lang, P["languages"][lang]["l1"]) for lang in a.langs.split(",") if lang in P["languages"]]
    os.makedirs(a.out, exist_ok=True)
    runs = [("stock", [])] + [(s.split("=", 1)[0], ["--lora", os.path.abspath(s.split("=", 1)[1])]) for s in a.lora]
    texts = {}
    for name, extra in runs:
        with lfserver.Server(cfg, a.server, extra_args=extra, log_path=os.path.join(a.out, f"{name}.server.log")) as base:
            texts[name] = []
            for lang, prompt in prompts:
                body = dict(stream=False, cache_prompt=False, seed=1, max_tokens=a.max_tokens, temperature=0,
                            chat_template_kwargs={"enable_thinking": False}, messages=[{"role": "user", "content": prompt}])
                r = lfserver.post(base + "/v1/chat/completions", body)
                texts[name].append((r["choices"][0]["message"].get("content") or "").strip())
    with open(os.path.join(a.out, "answers.json"), "w", encoding="utf8") as f:
        json.dump(dict(prompts=prompts, texts=texts), f, ensure_ascii=False, indent=1)
    for name, _ in runs:
        differ = sum(x != y for x, y in zip(texts[name], texts["stock"]))
        leaks = sum(detect.summarise(lang, detect.analyse(lang, t, prompt))[0] for t, (lang, prompt) in zip(texts[name], prompts))
        print(f"{name:12s} answers that differ from stock: {differ}/{len(prompts)}   with a leak: {leaks}/{len(prompts)}")


if __name__ == "__main__":
    main()
