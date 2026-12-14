import unittest
from unittest.mock import patch
import app

class StationAutostart0918(unittest.TestCase):
    def setUp(self):
        self.cfg=patch.dict(app.CONFIG,{'role':'worker','onboarded':True,'shared_root':'test-farm','station_paused':False})
        self.cfg.start();self.addCleanup(self.cfg.stop)
        self.w=patch.object(app,'WORKER').start();self.addCleanup(patch.stopall)
        self.w.running.return_value=False
        self.comfy=patch.object(app.COMFY_MANAGER,'start').start()
        self.write=patch.object(app,'atomic_json').start()
    def test_worker_auto_starts_engine_and_worker(self):
        self.assertTrue(app.station_action('auto'))
        self.comfy.assert_called_once();self.w.start.assert_called_once()
    def test_paused_station_stays_paused_after_login(self):
        app.station_action('stop')
        self.assertTrue(app.CONFIG['station_paused'])
        self.assertFalse(app.station_action('auto'))
        self.w.start.assert_not_called();self.comfy.assert_not_called()
        app.station_action('start')
        self.assertFalse(app.CONFIG['station_paused'])
        self.w.start.assert_called_once();self.comfy.assert_called_once()
    def test_solo_stays_manual(self):
        app.CONFIG['role']='solo'
        self.assertFalse(app.station_action('auto'))
        self.w.start.assert_not_called()
    def test_sender_never_starts(self):
        app.CONFIG['role']='sender'
        with self.assertRaises(ValueError):app.station_action('auto')
        self.comfy.assert_not_called()
    def test_no_farm_no_start(self):
        app.CONFIG['shared_root']=''
        self.assertFalse(app.station_action('auto'))
        self.w.start.assert_not_called()
    def test_already_running_is_not_restarted(self):
        self.w.running.return_value=True;self.w.stop.is_set.return_value=False
        self.assertTrue(app.station_action('auto'))
        self.comfy.assert_not_called();self.w.start.assert_not_called()
