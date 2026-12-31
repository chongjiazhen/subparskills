import json,sys,glob,re
sys.stdout.reconfigure(encoding='utf-8')
arm=sys.argv[1]
for p in sorted(glob.glob(f'results/*-m1-skill-{arm}*.state.json')):
    s=json.load(open(p,encoding='utf-8'));print('####',s['cell'],{k:s[k] for k in('void','seconds','calls','failed_calls','pytest','commits','status')})
    main=None;L=[json.loads(l) for l in open(p.replace('state.json','api.jsonl'),encoding='utf-8')]
    main=next(c['context'] for c in L if 'SKILL.md' in str(c['message']['tool_calls']))
    for c in L:
        for t in c['message']['tool_calls']:
            a=t['arguments'];w='MAIN' if c['context']==main else 'sub '+c['context'][:4]
            if t['name'] in('task','agent','send_message') or 'ledger' in a.lower() or 'review.md' in a or 'git commit' in a:
                print('  ',w,t['name'],re.sub(r'\s+',' ',a)[:330])
            elif t['name'] in('write','edit','write_file'): print('  ',w,t['name'],re.search(r'"file_?[pP]ath": ?"([^"]*)',a).group(1)[-30:] if re.search(r'"file_?[pP]ath": ?"([^"]*)',a) else '')
    fin=[c for c in L if c['context']==main and (c['message']['content'] or '').strip()]
    print('--final',fin[-1]['message']['content'][-1200:] if fin else None)
    d=open(p.replace('state.json','diff.txt'),encoding='utf-8').read()
    m=re.search(r'diff --git a/LEDGER.md b.*?(?=diff --git|\Z)',d,re.S);print(m and m.group(0)[:2000])
for p in sorted(glob.glob(f'results/sonnet/*-{arm}-*.stream.jsonl')):
    print('####',p)
    for l in open(p,encoding='utf-8'):
        e=json.loads(l)
        if e.get('type')=='assistant':
            sub=e.get('parent_tool_use_id')
            for b in e['message']['content']:
                if b.get('type')=='tool_use':
                    i=b['input'];w='   sub ' if sub else '   MAIN'
                    if b['name'] in('Agent','Task'): print(w,'DISPATCH',i.get('description'))
                    elif re.search(r'ledger\.py|review\.md',json.dumps(i)): print(w,b['name'],re.sub(r'\s+',' ',str(i.get('command') or i.get('file_path')))[-260:])
                    elif not sub and b['name'] in('Edit','Write'): print(w,b['name'],i['file_path'][-30:])
        if e.get('type')=='result': print('  ',list(e.get('modelUsage',{})),e.get('subtype'),e['result'][-700:])
    b=p.replace('.stream.jsonl','')
    for x in('gitlog','gitstat','pytest'): print('  ',x,open(f'{b}.{x}.txt',encoding='utf-8').read().strip().replace('\n',' / ')[-260:])
