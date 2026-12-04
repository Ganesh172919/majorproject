"""A refreshed public-data snapshot must invalidate the compiled website."""
from contextlib import redirect_stdout
from importlib.util import module_from_spec, spec_from_file_location
from io import StringIO
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import subprocess

ROOT=Path(__file__).resolve().parents[2]
spec=spec_from_file_location('platform_asset_test',ROOT/'submission/scripts/platform_launcher.py')
launcher=module_from_spec(spec);spec.loader.exec_module(launcher)


class LauncherAssetTests(unittest.TestCase):
    def test_new_public_snapshot_rebuilds_frontend_and_skip_build_warns(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            for name in ['frontend/src/app.tsx','frontend/dist/index.html','backend/node-api/src/server.ts',
                         'backend/node-api/dist/server.js','Approch-1/webapp/static/project-mark.svg',
                         'frontend/public/data/public_evidence.json']:
                p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text('fixture')
                os.utime(p,(100,100))
            public=root/'frontend/public/data/public_evidence.json';os.utime(public,(200,200))
            with patch.object(launcher,'ROOT',root),patch.object(launcher.shutil,'which',return_value='fixture-npm'),patch.object(launcher.subprocess,'run') as run:
                launcher.build_if_needed(False)
                run.assert_called_once_with(['fixture-npm','run','build'],cwd=root/'frontend',check=True)
                run.reset_mock();output=StringIO()
                with redirect_stdout(output):launcher.build_if_needed(True)
                run.assert_not_called()
                self.assertIn('older output in frontend',output.getvalue())


class ShutdownOrderTests(unittest.TestCase):
    def fixture(self, delays=None):
        clock=[0.];events=[];processes=[]
        class Process:
            def __init__(self,name):self.name=name;self.returncode=None
            def poll(self):return self.returncode
            def wait(self,timeout):
                events.append(('wait',self.name,timeout))
                if self.returncode is not None:return self.returncode
                delay=(delays or {}).get(self.name,1.)
                if delay>timeout:
                    clock[0]+=timeout;raise subprocess.TimeoutExpired(self.name,timeout)
                clock[0]+=delay;self.returncode=0;events.append(('drained',self.name));return 0
            def send_signal(self,value):events.append(('signal',self.name))
            def terminate(self):events.append(('terminate',self.name));self.returncode=-1
        class Stop:
            def __init__(self,name):self.name=name
            def write_text(self,text):events.append(('stop',self.name))
        class Job:
            def close(self):
                events.append(('containment',))
                # Windows Job containment may return zero for a forced child.
                for _,process in processes:
                    if process.returncode is None:process.returncode=0
        names=['ml-1','portal-1','agentic','gateway']
        processes.extend((name,Process(name)) for name in names)
        return clock,events,processes,{name:Stop(name) for name in names},Job()

    def test_ingress_finishes_before_any_dependency_is_stopped(self):
        clock,events,processes,stops,job=self.fixture()
        with patch.object(launcher.time,'monotonic',side_effect=lambda:clock[0]):
            rows=launcher.drain_children(processes,job,stops,True)
        self.assertEqual([e[1] for e in events if e[0]=='stop'],['gateway','agentic','portal-1','ml-1'])
        self.assertLess(events.index(('drained','gateway')),events.index(('stop','agentic')))
        self.assertLess(events.index(('drained','portal-1')),events.index(('stop','ml-1')))
        self.assertTrue(all(row['graceful'] and row['final_exit_code']==0 for row in rows))

    def test_deadline_is_shared_and_forced_zero_exit_is_not_called_graceful(self):
        clock,events,processes,stops,job=self.fixture({'gateway':58,'agentic':3})
        with patch.object(launcher.time,'monotonic',side_effect=lambda:clock[0]):
            rows=launcher.drain_children(processes,job,stops,True,60)
        self.assertEqual(clock[0],60)
        self.assertIn(('wait','agentic',2),events)
        agent=next(row for row in rows if row['service']=='agentic')
        self.assertFalse(agent['graceful']);self.assertFalse(agent['exited_before_deadline'])
        self.assertIsNone(agent['exit_code']);self.assertEqual(agent['final_exit_code'],0)

    def test_exited_nonzero_child_is_not_signalled_or_mislabelled(self):
        clock,events,processes,stops,job=self.fixture();processes[-1][1].returncode=7
        with patch.object(launcher.time,'monotonic',side_effect=lambda:clock[0]):
            rows=launcher.drain_children(processes,job,stops,True)
        self.assertNotIn(('stop','gateway'),events)
        self.assertEqual(rows[-1]['final_exit_code'],7);self.assertFalse(rows[-1]['graceful'])

    def test_failed_stop_file_falls_back_only_to_the_owned_child(self):
        clock,events,processes,stops,job=self.fixture()
        with patch.object(stops['gateway'],'write_text',side_effect=OSError('fixture')), \
             patch.object(launcher.time,'monotonic',side_effect=lambda:clock[0]):
            rows=launcher.drain_children(processes,job,stops,True)
        self.assertIn(('signal','gateway'),events)
        self.assertEqual(rows[-1]['stop_request_error'],'OSError')
        self.assertEqual(events.count(('containment',)),1)


if __name__=='__main__':unittest.main()
