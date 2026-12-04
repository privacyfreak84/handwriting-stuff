#!/usr/bin/env python3
"""Validate a glyph annotation sidecar against the exact raw capture."""
import argparse,json
from pathlib import Path
from glyph_annotations import DEFAULT_CAPTURE,DEFAULT_SIDECAR,new_annotation_document,validate_document
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--capture',type=Path,default=ROOT/DEFAULT_CAPTURE);p.add_argument('--annotations',type=Path,default=ROOT/DEFAULT_SIDECAR);p.add_argument('--json',action='store_true');a=p.parse_args()
    try: doc=json.loads(a.annotations.read_text(encoding='utf-8')) if a.annotations.exists() else new_annotation_document(a.capture);errors=validate_document(doc,a.capture)
    except Exception as e: doc={};errors=[str(e)]
    anns=doc.get('annotations',[]) if isinstance(doc,dict) else []
    result={'ok':not errors,'schema_version':doc.get('schema_version'),'revision':doc.get('revision'),'annotation_count':len(anns),'proposed_count':sum(x.get('review_status')=='proposed' for x in anns if isinstance(x,dict)),'reviewed_samples':sum(x.get('status')=='reviewed' for x in doc.get('sample_reviews',[]) if isinstance(x,dict)),'errors':errors}
    if a.json: print(json.dumps(result,ensure_ascii=False,indent=2))
    elif errors: print('Glyph annotation validation FAILED\n'+'\n'.join(' - '+e for e in errors))
    else: print(f"Validation passed · {result['annotation_count']} annotations ({result['proposed_count']} proposals) · {result['reviewed_samples']} samples reviewed · source SHA-256 matches")
    return 0 if not errors else 1
if __name__=='__main__': raise SystemExit(main())
