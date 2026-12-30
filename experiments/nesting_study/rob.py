import srsly,io,torch,json
m=srsly.msgpack_loads(open('/home/claude/models/trf/transformer_model','rb').read())
sh=m['shims'][6][0]; s=srsly.msgpack_loads(sh) if isinstance(sh,bytes) else sh
print(type(s), list(s.keys()) if isinstance(s,dict) else '')
sd=torch.load(io.BytesIO(s['state']),map_location='cpu',weights_only=True)
print(len(sd));[print(k,tuple(v.shape)) for k,v in list(sd.items())[:16]];print(list(sd)[-3:])
p=m['attrs'][3]['byte_bpe_processor'];p=srsly.msgpack_loads(p) if isinstance(p,bytes) else p
print(type(p),{k:(type(v),len(v)) for k,v in p.items()} if isinstance(p,dict) else str(p)[:300])
if isinstance(p,dict):
    for k,v in p.items(): print(k, str(v)[:200])
print(m['attrs'][3])if len(str(m['attrs'][3]))<500 else None
torch.save(sd,'/home/claude/models/trf/sd.pt')
