"""Build a local, blinded reviewer/usability worksheet. No observations are fabricated."""

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = r"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>MedAtlas — Independent review kit</title>
<style>body{font:16px/1.6 system-ui;background:#f4f7fa;color:#183440;max-width:1050px;margin:30px auto;padding:0 18px}button,input,select,textarea{font:inherit;padding:8px;border:1px solid #bbcbd1;border-radius:6px}button{cursor:pointer;background:#086b65;color:white}label{display:block;margin:12px 0 4px}input[type=radio]{margin-right:6px}textarea{width:96%;min-height:65px}article,.box{background:white;border:1px solid #d7e1e8;border-radius:10px;padding:18px;margin:16px 0}.notice{background:#e0f1ed;padding:14px}pre{white-space:pre-wrap;font:inherit;font-size:14px}a{color:#086b65}.grades{display:flex;gap:14px;flex-wrap:wrap}.grades label{display:inline-block}small{color:#536873}[hidden]{display:none!important}</style>
<h1>MedAtlas · Independent review kit</h1><p class="notice">Prepared worksheet — not completed validation. No machine grades or retrieval-method names are shown. Use participant/reviewer codes, not personal names or patient information. Work is stored only in this browser; export a JSON file before closing.</p>
<nav><button id="relevance-tab">Relevance review</button> <button id="usability-tab">Usability session</button></nav>
<section id="relevance"><h2>Blinded relevance review</h2><label for="reviewer">Reviewer code</label><input id="reviewer" placeholder="e.g. R1"><label for="expertise">Relevant expertise</label><input id="expertise" placeholder="e.g. postgraduate researcher in public health"><label for="question">Research question</label><select id="question"></select><p id="criterion"></p><p id="progress"></p><div id="candidates"></div><button id="export-review">Export reviewer judgments</button></section>
<section id="usability" hidden><h2>Observed usability session</h2><p>Open MedAtlas in a separate tab. Export session fields before reloading or closing this worksheet; usability fields are not autosaved. Use at least three actual participants. Do not report this worksheet or scripted browser tests as a completed user study. Do not coach participants; record help if it occurs.</p><label for="participant">Participant code</label><input id="participant" placeholder="e.g. P1"><label for="experience">Research experience</label><input id="experience" placeholder="Brief, non-identifying description"><label><input type="checkbox" id="real-session">I am recording an actual observed participant session.</label><div id="tasks"></div><label for="overall">What was confusing or useful? What feature was missing?</label><textarea id="overall"></textarea><button id="export-session">Export observed session</button></section>
<script type="application/json" id="dataset">__DATA__</script>
<script>
const data=JSON.parse(document.getElementById('dataset').textContent),$=id=>document.getElementById(id);
const key='medatlas-independent-review-'+data.corpus_sha256;
function read(){try{return JSON.parse(localStorage.getItem(key)||'{}')}catch{return {}}}
let state=read();state.ratings ||= {};
function save(){try{localStorage.setItem(key,JSON.stringify(state))}catch{}}
function download(name,value){const a=document.createElement('a'),url=URL.createObjectURL(new Blob([JSON.stringify(value,null,2)],{type:'application/json'}));a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)}
function node(tag,text){const e=document.createElement(tag);if(text!==undefined)e.textContent=text;return e}
$('reviewer').value=state.reviewer||'';$('expertise').value=state.expertise||'';
$('reviewer').oninput=()=>{state.reviewer=$('reviewer').value;save()};$('expertise').oninput=()=>{state.expertise=$('expertise').value;save()};
data.queries.forEach((q,i)=>{const option=node('option',q.id+' · '+q.query);option.value=i;$('question').append(option)});
function render(){
 const q=data.queries[Number($('question').value)||0];$('criterion').textContent='Criterion: '+q.criterion;$('candidates').replaceChildren();
 state.ratings[q.id] ||= {};
 for(const c of q.candidates){
  const card=node('article');card.append(node('h3',c.title));
  const details=node('details'),summary=node('summary','Read abstract');details.append(summary,node('pre',c.abstract));card.append(details);
  try{const url=new URL(c.url);if(['http:','https:'].includes(url.protocol)){const link=node('a','Open original source');link.href=url.href;link.target='_blank';link.rel='noopener noreferrer';card.append(link)}}catch{}
  const row=node('div');row.className='grades';const old=state.ratings[q.id][c.paper_id]||{};
  for(const [grade,label] of [['2','Directly relevant'],['1','Partial/background'],['0','Irrelevant'],['uncertain','Uncertain']]){
   const l=node('label'),input=node('input');input.type='radio';input.name=q.id+'-'+c.paper_id;input.value=grade;input.checked=grade==='uncertain'?Boolean(old.uncertain):String(old.grade)===grade;
   input.onchange=()=>{state.ratings[q.id][c.paper_id]={...state.ratings[q.id][c.paper_id],grade:grade==='uncertain'?null:Number(grade),uncertain:grade==='uncertain',reviewed_at:new Date().toISOString()};save();progress()};
   l.append(input,document.createTextNode(label));row.append(l)
  }
  const note=node('textarea');note.placeholder='Why does this study meet or miss the criterion?';note.value=old.note||'';
  note.oninput=()=>{state.ratings[q.id][c.paper_id]={...state.ratings[q.id][c.paper_id],note:note.value};save()};
  card.append(row,note);$('candidates').append(card)
 }
 progress()
}
function progress(){let rated=0,total=0;for(const q of data.queries){for(const c of q.candidates){total++;const r=state.ratings[q.id]?.[c.paper_id];if(r&&(r.grade!==undefined||r.uncertain))rated++}}$('progress').textContent=rated+' / '+total+' candidates recorded; uncertain labels remain unknown.'}
$('question').onchange=render;render();
$('export-review').onclick=()=>{if(!$('reviewer').value.trim()||!$('expertise').value.trim()){alert('Enter a reviewer code and relevant expertise first.');return}download('medatlas-review-'+$('reviewer').value.trim()+'.json',{kind:'independent_relevance_review',corpus_sha256:data.corpus_sha256,specification_version:data.specification_version,reviewer_code:$('reviewer').value.trim(),declared_expertise:$('expertise').value.trim(),exported_at:new Date().toISOString(),ratings:state.ratings})};
const tasks=[
 ['Find a relevant paper','Find a study about home telerehabilitation after stroke. Record its title, year and source. Explain relevance. Limit: 3 minutes.'],
 ['Verify one report claim','Generate an English report from three sources about machine learning for breast cancer detection. Open a cited study, record one assertion and assess its abstract support. Limit: 5 minutes.'],
 ['Interpret coverage and preferences','Find the primary-source distribution. Identify the dominant source and explain the implication. Change to dark mode and reload to verify persistence. Limit: 3 minutes.']
];
let starts={},observed={};
tasks.forEach(([title,description],i)=>{
 const card=node('article');card.append(node('h3',(i+1)+'. '+title),node('p',description));
 const start=node('button','Start timer'),stop=node('button','Stop timer'),seconds=node('input');seconds.type='number';seconds.min=0;seconds.placeholder='Observed seconds';
 start.onclick=()=>{starts[i]=performance.now();start.disabled=true};stop.onclick=()=>{if(starts[i]!==undefined){seconds.value=Math.round((performance.now()-starts[i])/1000);start.disabled=false;delete starts[i]}};
 const outcome=node('select');for(const [value,text] of [['','Outcome not recorded'],['completed','Completed'],['failed','Failed'],['unfinished','Unfinished']]){const o=node('option',text);o.value=value;outcome.append(o)}
 const confidence=node('select');for(const [value,text] of [['','Confidence not recorded'],['1','1 — very low'],['2','2'],['3','3'],['4','4'],['5','5 — very high']]){const o=node('option',text);o.value=value;confidence.append(o)}
 const note=node('textarea');note.placeholder='Observed errors, source/claim evidence, coaching and participant comments';
 card.append(start,document.createTextNode(' '),stop,node('p','Record the outcome independently of the timer.'),seconds,outcome,confidence,note);$('tasks').append(card);observed[i]={seconds,outcome,confidence,note}
});
$('export-session').onclick=()=>{
 if(!$('participant').value.trim()||!$('real-session').checked){alert('Enter a participant code and confirm this is an actual observed session.');return}
 const records=tasks.map(([title],i)=>({task:i+1,title,elapsed_seconds:observed[i].seconds.value===''?null:Number(observed[i].seconds.value),outcome:observed[i].outcome.value||null,confidence:observed[i].confidence.value===''?null:Number(observed[i].confidence.value),notes:observed[i].note.value}));
 download('medatlas-session-'+$('participant').value.trim()+'.json',{kind:'observed_usability_session',participant_code:$('participant').value.trim(),research_experience:$('experience').value,actual_observation_confirmed:true,recorded_at:new Date().toISOString(),tasks:records,comments:$('overall').value})
};
$('relevance-tab').onclick=()=>{$('relevance').hidden=false;$('usability').hidden=true};$('usability-tab').onclick=()=>{$('relevance').hidden=true;$('usability').hidden=false};
</script></html>"""


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--output", type=Path, default=ROOT / "evaluation/runs/pilot-1/review-kit.html"
    )
    args = p.parse_args()
    snapshot = json.loads((ROOT / "evaluation/runs/pilot-1/retrieval.json").read_text())
    packet = {
        "corpus_sha256": snapshot["corpus_sha256"],
        "specification_version": snapshot["specification_version"],
        "queries": [
            {k: v for k, v in q.items() if k not in ("rankings", "seconds")}
            for q in snapshot["queries"]
        ],
    }
    data = json.dumps(packet, ensure_ascii=True).replace(chr(60), chr(92) + "u003c")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(TEMPLATE.replace("__DATA__", data))
    print(
        json.dumps(
            {
                "questions": len(packet["queries"]),
                "candidates": sum(len(q["candidates"]) for q in packet["queries"]),
                "output": str(args.output),
            }
        )
    )


if __name__ == "__main__":
    main()
