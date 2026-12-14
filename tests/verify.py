"""离线验证预算页脚本及单轴控制状态机。需要 Python 3、Node.js、C++17 编译器。"""
from pathlib import Path
import subprocess,tempfile,os
root=Path(__file__).resolve().parents[1]
from pathlib import Path
import json,re
a=next((root/"budget").glob("*.html")).read_text()
g=[re.findall(r'id="(item[0-9]+)".*?value="([0-9]+)".*?value="([0-9]+)"',i.split("</section>")[0]) for i in a.split('class="g"')[1:]]
assert len(g)==4
js=('const gg='+json.dumps(g)+';'+'''
const elems={},groups=gg.map(rows=>{let s={};let lines=rows.map(([id,q,p])=>{let fields={'.q':{value:q},'.p':{value:p},'b':{},'.note':{},'span':{}};for(let k in fields)elems['#'+id+' '+k]=fields[k];return {querySelector:k=>fields[k]}});return {querySelectorAll:k=>lines,querySelector:k=>s}});
for(let k of ['#pair','#box','#total','#stages'])elems[k]={classList:{toggle:()=>{}}};
let document={querySelector:s=>elems[s],querySelectorAll:()=>groups,addEventListener:()=>{}};
'''+a.split("<script>")[1].split("</script>")[0]+'''
const assert=require("node:assert/strict");
console.log(d('#total').textContent,d('#stages').textContent);
assert.equal(d('#total').textContent,'¥811');
d('#box').onclick();console.log(d('#total').textContent);assert.equal(d('#total').textContent,'¥1,404.93');d('#pair').onclick();d('#item12 .p').value=0;calc();assert.equal(d('#total').textContent,'¥611');console.log('OK')
''')

subprocess.run(["node","-"],input=js,text=True,check=True)
with tempfile.TemporaryDirectory() as t:
    binary=str(Path(t)/"onetap")
    subprocess.run([os.environ.get("CXX","c++"),"-std=c++17","-I",str(root/"tests"),str(root/"tests/onetap.cpp"),"-o",binary],check=True)
    subprocess.run([binary],check=True)
print("OneTap host simulation OK")
