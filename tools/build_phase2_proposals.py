#!/usr/bin/env python3
"""Create a clearly provisional first-pass sidecar plus per-sample report."""
import argparse,csv,json,os,tempfile
from pathlib import Path
from glyph_annotations import DEFAULT_CAPTURE,new_annotation_document,validate_document
from glyph_proposals import propose_sample_annotations
ROOT=Path(__file__).resolve().parents[1]
def atomic_json(path,payload):
    path.parent.mkdir(parents=True,exist_ok=True);fd,tmp=tempfile.mkstemp(prefix=path.name+'.',suffix='.tmp',dir=path.parent)
    try:
        with os.fdopen(fd,'w',encoding='utf-8',newline='\n') as f: json.dump(payload,f,ensure_ascii=False,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
    except Exception:
        try: os.unlink(tmp)
        except OSError: pass
        raise
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--capture',type=Path,default=ROOT/DEFAULT_CAPTURE);p.add_argument('--annotations',type=Path,default=ROOT/'data/annotations/glyph-annotations.json');p.add_argument('--report-dir',type=Path,default=ROOT/'reports/phase2');p.add_argument('--force',action='store_true',help='replace an existing sidecar; may discard human review');a=p.parse_args()
    if a.annotations.exists() and not a.force: p.error(f'{a.annotations} exists; refusing to overwrite without --force')
    capture=json.loads(a.capture.read_text(encoding='utf-8'));doc=new_annotation_document(a.capture);rows=[];missing=[];prompts=set();ncomp=nassigned=npoints=nskipped=0
    for sample in capture['samples']:
        proposals,stats=propose_sample_annotations(sample);doc['annotations'].extend(proposals);prompts.add(sample['prompt'])
        review=next(r for r in doc['sample_reviews'] if r['sample_id']==sample['id']);review['status']='in_progress' if proposals else 'unreviewed'
        ncomponents=sum(len(x['components']) for x in proposals);ncomp+=ncomponents;nassigned+=stats['assigned_points'];npoints+=stats['total_points'];nskipped+=stats['skipped_characters']
        used={int(x['id'].rsplit('-',1)[1]) for x in proposals};no=[(i,ch) for i,ch in enumerate(sample['prompt']) if not ch.isspace() and i not in used]
        for i,ch in no: missing.append((sample['id'],sample['pass'],i,ch))
        rows.append({'sample_id':sample['id'],'prompt':sample['prompt'],'pass':sample['pass'],'source_strokes':len(sample['strokes']),'source_points':stats['total_points'],'provisional_character_annotations':len(proposals),'components':ncomponents,'characters_without_assigned_points':' '.join(f'{i}:{ch}' for i,ch in no),'assigned_points':stats['assigned_points'],'unassigned_points':stats['total_points']-stats['assigned_points']})
    errors=validate_document(doc,a.capture)
    if errors: raise SystemExit('Generated proposal sidecar failed validation:\n'+'\n'.join(errors))
    a.report_dir.mkdir(parents=True,exist_ok=True);csv_path=a.report_dir/'proposal-baseline.csv'
    with csv_path.open('w',encoding='utf-8',newline='') as f: w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    miss='\n'.join(f'- `{sid}` pass {pas}, character index {i}: `{ch}` received no points' for sid,pas,i,ch in missing) or '- None.'
    report=f'''# Phase 2 provisional segmentation baseline

**Status:** machine-generated starting proposals; none has been visually accepted.  
**Source capture:** `{a.capture.name}`  
**Source SHA-256:** `{doc['dataset']['sha256']}`

## Aggregate proposal counts

| Measure | Result |
|---|---:|
| Source samples | {len(capture['samples'])} |
| Unique prompts | {len(prompts)} |
| Provisional per-character annotations | {len(doc['annotations'])} |
| Point-range components | {ncomp} |
| Source points assigned to proposals | {nassigned:,} / {npoints:,} ({100*nassigned/npoints:.2f}%) |
| Points in prompt-space / unassigned x intervals | {npoints-nassigned:,} |
| Character instances with no assigned range | {nskipped} |

The proposal engine distributes prompt characters across the measured x-extent using simple character-width weights, then partitions each source stroke into contiguous point ranges based on x-coordinate. Source point indexes are preserved exactly. Existing human-reviewed point ranges are reserved when proposals are regenerated.

These counts describe the heuristic only. They are **not verified glyph coverage** and do not establish that every range visually contains the named character. Small dots, crossbars, loops, cursive returns and stray marks may be assigned to neighbouring characters. All generated annotations are marked `proposed`, source method `geometry-x-width`, and confidence `0.25`.

## Characters with no assigned range

{miss}

## Files

- `proposal-baseline.csv`: per-sample proposed character and point assignment counts.
- `data/annotations/glyph-annotations.json`: the provisional sidecar opened by the workbench.

Human review remains the Phase 2 exit task: inspect each sample, correct ambiguous boundaries, preserve real joined sequences as ligatures where supported, accept only visually sound proposals, then generate a human-reviewed glyph coverage report.
'''
    (a.report_dir/'proposal-baseline.md').write_text(report,encoding='utf-8');atomic_json(a.annotations,doc)
    print(f"Provisional sidecar generated and schema-validated: {a.annotations}");print(f"Samples: {len(capture['samples'])} · prompts: {len(prompts)}");print(f"Proposals: {len(doc['annotations'])} · components: {ncomp}");print(f"Assigned points: {nassigned:,}/{npoints:,} · character instances without a range: {nskipped}");print(f"Report: {a.report_dir/'proposal-baseline.md'}")
    return 0
if __name__=='__main__': raise SystemExit(main())
