"""Check real video output profiles and that the UI cannot invent render adapters."""
import tempfile,unittest
from pathlib import Path
from farm_core import create_job,load_json,ensure,list_jobs
from project_import import submit_project_shots
from worker import workflow,configure_video_output
from unittest.mock import patch

class SenderStudio090Tests(unittest.TestCase):
    def test_all_aspects_passed_into_wan_workflows(self):
        expected={'16:9':(512,288),'9:16':(288,512),'4:5':(320,400),'1:1':(384,384)}
        for kind in ('wan22_5b','wan21_gguf'):
            for aspect,size in expected.items():
                wf=workflow(kind)
                out=configure_video_output(wf,{'aspect_ratio':aspect,'render_quality':'detail'})
                self.assertEqual((out['width'],out['height']),size)
                self.assertEqual(wf['55']['inputs']['width'],size[0]);self.assertEqual(wf['55']['inputs']['height'],size[1])
                self.assertEqual(wf['3']['inputs']['steps'],32)
    def test_quality_presets_are_real_sampler_steps(self):
        for quality,steps in [('fast',16),('balanced',24),('detail',32)]:
            wf=workflow('wan22_5b')
            info=configure_video_output(wf,{'render_quality':quality,'aspect_ratio':'9:16'})
            self.assertEqual(info['steps'],steps)
            self.assertEqual(wf['3']['inputs']['steps'],steps)
        old=configure_video_output(workflow('wan22_5b'),{})
        self.assertEqual(old,{'width':512,'height':288,'steps':24})
    def test_job_metadata_saved_and_invalid_values_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            doc=create_job(temp,'NAS Probe','Uploadtest',kind='connectivity',aspect_ratio='4:5',render_quality='fast')
            saved=load_json(ensure(temp)/'queue'/doc['id']/'job.json')
            self.assertEqual((saved['aspect_ratio'],saved['render_quality']),('4:5','fast'))
            with self.assertRaises(ValueError):create_job(temp,'Bad','Bad',kind='connectivity',aspect_ratio='8:10')
            with self.assertRaises(ValueError):create_job(temp,'Bad','Bad',kind='connectivity',render_quality='ultra')
    def test_ui_explicitly_marks_unimplemented_media_modes(self):
        text=(Path(__file__).resolve().parents[1]/'web'/'index.html').read_text(encoding='utf-8')
        for key in ('mediaImage','mediaVideo','mediaAudio','senderSinglePane','senderProjectPane','senderSequencePane','outputAspect','outputQuality'):
            self.assertEqual(text.count('id="'+key+'"'),1)
        self.assertIn("senderMedia!=='video'",text)
        self.assertIn('Text-zu-Sprache',text)
        self.assertIn('16:9',text)
        self.assertIn('9:16',text)
        self.assertIn('4:5',text)
        self.assertIn('1:1',text)
if __name__=='__main__':unittest.main()
