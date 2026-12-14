import unittest,tempfile
from unittest.mock import patch
from farm_core import ensure,atomic_json,utc,finalize_stale_cancel,load_job_state
import worker

class CancelRecovery0920(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=ensure(self.temp.name);self.jid='b'*32
        self.folder=self.root/'queue'/self.jid;self.folder.mkdir()
        (self.folder/'claim').mkdir()
        atomic_json(self.folder/'job.json',{'id':self.jid,'kind':'comfy_video'})
        atomic_json(self.folder/'cancel.json',{'requested':utc()})
        atomic_json(self.folder/'state.json',{'state':'RUNNING','station':'rfold','updated':'2020-01-01T00:00:00+00:00','progress':0})
    def test_confirmed_stale_cancel_only_changes_state(self):
        result=finalize_stale_cancel(self.temp.name,self.jid,True)
        self.assertEqual(result['state'],'CANCELLED')
        self.assertTrue((self.folder/'claim').exists())
        self.assertTrue((self.folder/'job.json').exists())
    def test_requires_confirmation(self):
        with self.assertRaises(ValueError):finalize_stale_cancel(self.temp.name,self.jid)
    def test_active_worker_blocks_recovery(self):
        atomic_json(self.root/'stations'/'rfold.json',{'station':'rfold','last_seen':utc(),'busy':self.jid})
        with self.assertRaises(ValueError):finalize_stale_cancel(self.temp.name,self.jid,True)
    def test_local_active_blocks_recovery(self):
        with self.assertRaises(ValueError):finalize_stale_cancel(self.temp.name,self.jid,True,self.jid)
    def test_fresh_job_blocks_recovery(self):
        atomic_json(self.folder/'state.json',{'state':'RUNNING','updated':utc()})
        with self.assertRaises(ValueError):finalize_stale_cancel(self.temp.name,self.jid,True)
    def test_queue_snapshot(self):
        for data,expected in [({'queue_running':[],'queue_pending':[]},'absent'),({'queue_running':[[0,'p']],'queue_pending':[]},'running'),({'queue_running':[],'queue_pending':[[0,'p']]},'pending'),({},'unknown')]:
            with patch.object(worker,'_get',return_value=data):
                self.assertEqual(worker.queue_prompt_state('p'),expected)
