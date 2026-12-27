import json, hashlib, re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
FIELDS=('title','summary','body','seo_title','meta_description','image_alt')
CACHE=ROOT/'data/translations.json'
old=json.loads(CACHE.read_text()) if CACHE.exists() else {}
result={}
model=tokenizer=None

def translate(text):
    global model,tokenizer
    if not text.strip(): return ''
    if model is None:
        import torch
        from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
        torch.set_num_threads(2)
        name='facebook/nllb-200-distilled-600M'
        tokenizer=AutoTokenizer.from_pretrained(name,src_lang='pes_Arab')
        model=AutoModelForSeq2SeqLM.from_pretrained(name).eval()
    import torch
    def chunk(s):
        ids=tokenizer(s,add_special_tokens=False).input_ids
        if len(ids)>220:
            words=s.split(); mid=len(words)//2
            if mid: return chunk(' '.join(words[:mid]))+' '+chunk(' '.join(words[mid:]))
            raise ValueError('Unusually long token sequence')
        inputs=tokenizer(s,return_tensors='pt')
        with torch.inference_mode():
            out=model.generate(**inputs,forced_bos_token_id=tokenizer.convert_tokens_to_ids('eng_Latn'),max_new_tokens=512,num_beams=3)
        if out.shape[-1]>=512: raise ValueError('Translation exceeded output limit')
        return tokenizer.decode(out[0],skip_special_tokens=True)
    lines=[]
    for line in text.split('\n'):
        m=re.match(r'^(\s*(?:#{1,6}\s+|[-*]\s+|\d+\.\s+|>\s+))?(.*)$',line)
        prefix,content=m.groups()
        # Preserve URLs and Markdown link destinations.
        parts=re.split(r'(https?://[^\s)]+|`[^`]+`|\]\([^)]*\))',content)
        lines.append((prefix or '')+''.join(part if i%2 or not re.search('[\u0600-\u06ff]',part) else chunk(part) for i,part in enumerate(parts)))
    return '\n'.join(lines)

for p in json.loads((ROOT/'data/posts.json').read_text())['posts']:
    if p.get('published') is not True: continue
    fields={k:str(p.get(k) or '') for k in FIELDS}
    key=hashlib.sha256(json.dumps(fields,ensure_ascii=False,sort_keys=True).encode()).hexdigest()
    entry=old.get(p['slug'],{})
    if entry.get('hash')!=key:
        entry={'hash':key,'fields':{k:translate(v) for k,v in fields.items()}}
    result[p['slug']]=entry
CACHE.write_text(json.dumps(result,ensure_ascii=False,indent=2))
