import json,re,subprocess,html,time,hashlib
from pathlib import Path
urls=['https://arxiv.org/html/2410.05584v5', 'https://arxiv.org/html/2501.07301v2', 'https://arxiv.org/html/2502.00271v1', 'https://arxiv.org/html/2609.37145v1', 'https://arxiv.org/html/2606.29054v3', 'https://arxiv.org/html/2606.13221v2', 'https://arxiv.org/html/2505.12601v2', 'https://arxiv.org/html/2606.23448v1']
for i,url in enumerate(urls):
 raw=subprocess.run(['curl','-sSL','--max-time','24',url],capture_output=True).stdout.decode('utf-8','replace')
 src=re.sub(r'<(script|style|annotation|svg)\b.*?</\1>',' ',raw,flags=re.S)
 src=re.sub(r'<math\b[^>]*alttext="(.*?)".*?</math>',r' \1 ',src,flags=re.S)
 src=re.sub(r'<(?:p|h[1-6]|figcaption|li|tr)\b[^>]*>',r'\n',src)
 text=[re.sub(r'\s+',' ',html.unescape(re.sub('<[^>]*>','',l))).strip() for l in src.splitlines()];text=[s for s in text if s]
 print(i,len(raw),len(text),text[:2],text[-1][:80] if text else '-',flush=True)
 Path(__file__).with_name(str(i)+'.json').write_text(json.dumps(dict(url=url,sha256=hashlib.sha256(raw.encode()).hexdigest(),text=text),ensure_ascii=False,indent=1))
 time.sleep(3)
