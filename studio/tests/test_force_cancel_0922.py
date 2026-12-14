import unittest,tempfile
from unittest.mock import patch
from farm_core import ensure,atomic_json,request_force_cancel,list_jobs,remove_finished_job,utc
import worker

class ForceCancel0922(unittest.TestCase):
    def test_force_request_durable_until_worker_ack(self):
        with tempfile.TemporaryDirectory() as t:
            root=ensure(t);jid='a'*32;f=root/'queue'/jid;f.mkdir();(f/'claim').mkdir()
            atomic_json(f/'job.json',{'id':jid,'kind':'comfy_video'})
            atomic_json(f/'state.json',{'state':'RUNNING','station':'station1','updated':utc()})
            with self.assertRaises(ValueError):request_force_cancel(t,jid)
            request_force_cancel(t,jid,True)
            row=list_jobs(t)[0]
            self.assertTrue(row['force_cancel_requested'])
            self.assertEqual(row['status']['state'],'CANCEL_REQUESTED')
            with self.assertRaises(ValueError):remove_finished_job(t,jid)
    def test_uncertain_gpu_stop_cannot_delete_without_confirmation(self):
        with tempfile.TemporaryDirectory() as t:
            root=ensure(t);jid='b'*32;f=root/'queue'/jid;f.mkdir()
            atomic_json(f/'job.json',{'id':jid})
            atomic_json(f/'state.json',{'state':'CANCELLED','gpu_stop_unconfirmed':True})
            with self.assertRaises(ValueError):remove_finished_job(t,jid)
    def test_confirmed_prompt_absence(self):
        with patch.object(worker,'cancel_running_prompt',return_value=True),patch.object(worker,'queue_prompt_state',return_value='absent'),patch.object(worker.time,'sleep'):
            result=worker.force_stop_prompt('p')
            self.assertTrue(result['cancelled']);self.assertFalse(result.get('gpu_stop_unconfirmed',False))
    def test_unreachable_or_running_not_claimed_stopped(self):
        with patch.object(worker,'cancel_running_prompt',return_value=False),patch.object(worker,'queue_prompt_state',return_value='running'),patch.object(worker,'_post') as post:
            self.assertTrue(worker.force_stop_prompt('p')['gpu_stop_unconfirmed'])
            post.assert_not_called()
        with patch.object(worker,'cancel_running_prompt',side_effect=TimeoutError):
            self.assertTrue(worker.force_stop_prompt('p')['gpu_stop_unconfirmed'])
