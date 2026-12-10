import unittest
from unittest.mock import patch
import service_manager

class Update096(unittest.TestCase):
    def test_idle_service_stops_without_prompt(self):
        with patch.object(service_manager,'other_renderfarms',return_value=[{'port':8765,'version':'0.9.5','managed':True}]),patch.object(service_manager,'read_record',return_value={'port':8765}),patch.object(service_manager,'stop_owned_service',return_value=(True,'OK')) as stop,patch('builtins.input',side_effect=AssertionError('unexpected prompt')):
            self.assertEqual(service_manager.update_handoff(),0)
            stop.assert_called_once_with()
    def test_busy_or_unconfirmed_stop_blocks_update(self):
        with patch.object(service_manager,'other_renderfarms',return_value=[{'port':8765,'version':'0.9.5','managed':True}]),patch.object(service_manager,'read_record',return_value={'port':8765}),patch.object(service_manager,'stop_owned_service',return_value=(False,'Renderjob aktiv')),patch('builtins.input',side_effect=AssertionError('unexpected prompt')):
            self.assertNotEqual(service_manager.update_handoff(),0)
    def test_unmanaged_service_not_stopped(self):
        with patch.object(service_manager,'other_renderfarms',return_value=[{'port':8765,'version':'legacy','managed':False}]),patch.object(service_manager,'read_record',return_value={'port':8765}),patch.object(service_manager,'stop_owned_service') as stop:
            self.assertNotEqual(service_manager.update_handoff(),0)
            stop.assert_not_called()
    def test_closed_app_updates_directly(self):
        with patch.object(service_manager,'other_renderfarms',return_value=[]),patch.object(service_manager,'stop_owned_service') as stop,patch('builtins.input',side_effect=AssertionError('unexpected prompt')):
            self.assertEqual(service_manager.update_handoff(),0)
            stop.assert_not_called()
