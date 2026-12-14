import unittest,urllib.error
from unittest.mock import patch
import worker

class TargetCancel0921(unittest.TestCase):
    def test_scoped_cancel(self):
        with patch.object(worker,'_post',return_value={'cancelled':True}) as p:
            self.assertTrue(worker.cancel_running_prompt('abc-123','http://127.0.0.1:8188'))
            p.assert_called_once_with('/api/jobs/abc-123/cancel',{},timeout=12,base='http://127.0.0.1:8188')
    def test_legacy_never_interrupts_globally(self):
        with patch.object(worker,'_post',side_effect=urllib.error.HTTPError('url',404,'missing',{},None)) as p:
            self.assertFalse(worker.cancel_running_prompt('abc'))
            p.assert_called_once()
    def test_local_release_only_during_matching_monitor(self):
        w=worker.Worker(lambda:{})
        w.active_job='a'
        with self.assertRaises(ValueError):w.request_monitor_release('a')
        w.monitor_job='a'
        with self.assertRaises(ValueError):w.request_monitor_release('b')
        w.request_monitor_release('a')
        self.assertTrue(w.stop.is_set())
        self.assertTrue(w.release_monitor.is_set())
