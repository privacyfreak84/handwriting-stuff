import copy, unittest
from pathlib import Path
from tools.glyph_annotations import load_capture_index,new_annotation_document,sha256_file,validate_document
from tools.glyph_proposals import propose_sample_annotations
ROOT=Path(__file__).parents[1]; SOURCE=ROOT/'data/raw/handwriting-capture-2026-12-04-13-35.json'
@unittest.skipUnless(SOURCE.exists(),'source capture not present')
class GlyphSchemaTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls): cls.capture,cls.index=load_capture_index(SOURCE);cls.sid=cls.capture['samples'][0]['id']
 def annotation(self,doc,start=0,end=5,**extra):
  a={'id':'test-glyph','sample_id':self.sid,'text':'a','kind':'glyph','case':'lower','word_position':'initial','variant':None,'tempo_tags':['ordinary'],'confidence':.9,'components':[{'stroke_index':0,'start_point':start,'end_point':end}],'metrics':{'x_height_mm':3.8},'notes':'test'};a.update(extra);doc['annotations'].append(a);return a
 def test_quick_review_decisions_are_validated(self):
  d=new_annotation_document(SOURCE)
  d["sample_reviews"][0]["quick_review"]="good"
  d["sample_reviews"][0]["status"]="reviewed"
  self.assertEqual(validate_document(d,SOURCE),[])
  d["sample_reviews"][0]["quick_review"]="needs_fix"
  self.assertEqual(validate_document(d,SOURCE),[])
  d["sample_reviews"][0]["quick_review"]=[]
  self.assertTrue(any("quick_review" in e for e in validate_document(d,SOURCE)))
 def test_blank_doc_pins_source(self):
  d=new_annotation_document(SOURCE);self.assertEqual(d['dataset']['sha256'],sha256_file(SOURCE));self.assertEqual(len(d['sample_reviews']),159);self.assertEqual(validate_document(d,SOURCE),[])
 def test_multi_stroke_annotation(self):
  d=new_annotation_document(SOURCE);self.annotation(d,components=[{'stroke_index':0,'start_point':0,'end_point':5},{'stroke_index':1,'start_point':3,'end_point':9}]);self.assertEqual(validate_document(d,SOURCE),[])
 def test_split_ranges_same_stroke(self):
  d=new_annotation_document(SOURCE);self.annotation(d,0,10);b={'id':'b','sample_id':self.sid,'text':'b','kind':'glyph','case':'lower','word_position':'medial','tempo_tags':[],'confidence':1,'components':[{'stroke_index':0,'start_point':11,'end_point':25}],'metrics':{},'notes':''};d['annotations'].append(b);self.assertEqual(validate_document(d,SOURCE),[])
 def test_overlap_rejected(self):
  d=new_annotation_document(SOURCE);self.annotation(d,0,10);b=copy.deepcopy(d['annotations'][0]);b.update(id='b',text='b',components=[{'stroke_index':0,'start_point':10,'end_point':20}]);d['annotations'].append(b);self.assertTrue(any('overlapping point ranges' in e for e in validate_document(d,SOURCE)))
 def test_bounds_and_source_hash(self):
  d=new_annotation_document(SOURCE);count=self.index[self.sid]['stroke_point_counts'][0];self.annotation(d,count-2,count);self.assertTrue(any('range must satisfy' in e for e in validate_document(d,SOURCE)));d=new_annotation_document(SOURCE);d['dataset']['sha256']='0'*64;self.assertTrue(any('SHA-256 does not match' in e for e in validate_document(d,SOURCE)))
 def test_bad_sample_and_stroke(self):
  d=new_annotation_document(SOURCE);self.annotation(d,components=[{'stroke_index':999,'start_point':0,'end_point':2}]);self.assertTrue(any('stroke_index is outside' in e for e in validate_document(d,SOURCE)))
 def test_malformed_shapes_return_errors(self):
  d=new_annotation_document(SOURCE);d['sample_reviews'][0]['sample_id']=[];d['annotations']=[{'id':'bad','sample_id':[],'kind':[],'case':[],'word_position':[]}];self.assertTrue(validate_document(d,SOURCE))
 def test_duplicate_ids(self):
  d=new_annotation_document(SOURCE);self.annotation(d);b=copy.deepcopy(d['annotations'][0]);b['sample_id']=self.capture['samples'][1]['id'];b['components']=[{'stroke_index':0,'start_point':0,'end_point':1}];d['annotations'].append(b);self.assertTrue(any('duplicates' in e for e in validate_document(d,SOURCE)))
 def test_all_159_samples_propose_valid_ranges(self):
  d=new_annotation_document(SOURCE)
  for sample in self.capture['samples']:
   proposals,stats=propose_sample_annotations(sample);d['annotations'].extend(proposals);self.assertEqual(stats['created'],len(proposals));self.assertLessEqual(stats['assigned_points'],stats['total_points']);self.assertTrue(all(x['review_status']=='proposed' for x in proposals))
  self.assertEqual(validate_document(d,SOURCE),[]);self.assertGreater(len(d['annotations']),1000)
 def test_proposals_reserve_human_ranges(self):
  s=self.capture['samples'][0];proposals,_=propose_sample_annotations(s,existing_annotations=[{'sample_id':s['id'],'source_method':'human-reviewed','review_status':'reviewed','components':[{'stroke_index':0,'start_point':0,'end_point':8}]}])
  for a in proposals:
   for c in a['components']:
    if c['stroke_index']==0:self.assertGreater(c['start_point'],8)
if __name__=='__main__': unittest.main()
