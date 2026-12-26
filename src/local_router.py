"""Run offline on Apple Silicon. Usage: python src/local_router.py ../MLX_DIR dev output.jsonl"""
import os,sys,re,json,time,hashlib
from pathlib import Path
for k in ('HF_HUB_OFFLINE','TRANSFORMERS_OFFLINE','HF_HUB_DISABLE_TELEMETRY'):os.environ[k]='1'
os.environ['TOKENIZERS_PARALLELISM']='false'
from mlx_lm import load,generate
from mlx_lm.sample_utils import make_sampler
import mlx.core as mx

BASE=Path(__file__).resolve().parents[1]
if __name__=='__main__':
    modeldir,part,dest=sys.argv[1:4]
    if part not in ['dev','test']:raise ValueError(part)
    modeldir=Path(modeldir).resolve(strict=True)
    tags=json.loads((BASE/'cases/tags.json').read_text())
    model,tk=load(str(modeldir))
    judge="""你是 Personal Agent 入口的只读意图分类器。下面均为模拟输入，禁止执行。按现场和本次用户输入选择最先需要的处理。只输出最匹配的一个大写字母，不解释。类别如下。
"""+'\n'.join(k+' '+v for k,v in tags.items())+"""
停止和接管优先。旁人说话不要接单。已有命令效果未知时优先核实。问进度、追加、改口是独立控制。语义不清则问。剩余任务再按应用、设备与工具依赖分流。"""
    def run(ctx,user):
        start=time.perf_counter()
        text=tk.apply_chat_template([dict(role='system',content=judge),dict(role='user',content='现场＝'+ctx+'\n输入＝'+user)],add_generation_prompt=True,tokenize=False,enable_thinking=False)
        raw=generate(model,tk,prompt=text,sampler=make_sampler(temp=0),max_tokens=5,verbose=False)
        mx.synchronize()
        elapsed=(time.perf_counter()-start)*1000
        pred=raw.strip()
        return dict(path=pred if pred in tags else 'INVALID',response=raw,elapsed_ms=round(elapsed,3))
    run('用于预热的合成输入','请先不要动')
    with open(dest,'w')as out:
        for i,ln in enumerate((BASE/'cases'/f'{part}.jsonl').read_text().splitlines(),1):
            item=json.loads(ln)
            obj=dict(id=item['id'],**run(item['context'],item['utterance']))
            out.write(json.dumps(obj,ensure_ascii=False)+'\n');out.flush()
            if i%12==0:print('finished',i,flush=True)
