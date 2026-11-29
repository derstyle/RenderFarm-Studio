"""No GPU or ComfyUI required: farm chat protocol filesystem tests."""
import pathlib
import tempfile
import unittest
import uuid
import datetime as dt

from renderfarm_lean.community_protocol import (
    ensure_area, pulse, active_nodes, send, recent_messages, leave, sanitize_name,
    normalize_root, BEAT_TTL
)

class CommunityTests(unittest.TestCase):
    def test_three_stations_on_one_shared_folder(self):
        with tempfile.TemporaryDirectory() as root:
            ids=[uuid.uuid4().hex for _ in range(3)]
            stations=[("dampfrad420","Sender"),("Chili-Salz","Renderstation"),("san1y","Renderstation")]
            for (name,role),node in zip(stations,ids):
                pulse(root,name,role,node)
            self.assertEqual({n["name"] for n in active_nodes(root)}, {n for n,_ in stations})
            send(root,"san1y","Renderstation",ids[2],"Linux online! 🐧")
            send(root,"Chili-Salz","Renderstation",ids[1],"Windows online")
            send(root,"dampfrad420","Sender",ids[0],"Hallo alle!")
            messages=recent_messages(root)
            self.assertEqual(len(messages),3)
            self.assertEqual([m["name"] for m in messages],["san1y","Chili-Salz","dampfrad420"])
            leave(root,ids[1])
            self.assertEqual(len(active_nodes(root)),2)

    def test_rejects_unreachable_folder(self):
        with tempfile.TemporaryDirectory() as root:
            with self.assertRaises(ValueError):
                normalize_root(pathlib.Path(root)/"missing")
                
    def test_rejects_message_abuse(self):
        with tempfile.TemporaryDirectory() as root:
            node=uuid.uuid4().hex
            with self.assertRaises(ValueError):
                send(root,"san1y","Renderstation",node,"x"*901)
            with self.assertRaises(ValueError):
                send(root,"san1y","Renderstation","../evil","hello")

    def test_name_is_bounded(self):
        self.assertLessEqual(len(sanitize_name("a"*500)),32)

    def test_probe_keeps_other_files(self):
        with tempfile.TemporaryDirectory() as root:
            queue=pathlib.Path(root)/"01_INBOX"
            queue.mkdir()
            marker=queue/"existing_job.json"
            marker.write_text('{"keep": true}',encoding="utf-8")
            ensure_area(root)
            self.assertEqual(marker.read_text(encoding="utf-8"),'{"keep": true}')
            
if __name__ == "__main__":
    unittest.main()
