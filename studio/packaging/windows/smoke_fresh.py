"""Windows CI: install actual extracted payload in an isolated temporary user location."""
import os,sys,tempfile,json,subprocess,time,socket
from pathlib import Path
from unittest.mock import patch
from urllib.request import urlopen
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import install
def main():
    with tempfile.TemporaryDirectory() as t:
        home=Path(t).resolve();desktop=home/'Desktop';desktop.mkdir()
        appdata=home/'AppData'/'Roaming';appdata.mkdir(parents=True)
        localappdata=home/'AppData'/'Local';localappdata.mkdir(parents=True)
        root=home/'RenderFarmStudioUnified'
        with patch.multiple(install,ROOT=root,STABLE=root/'app'),patch.object(install,'_windows_desktop',return_value=desktop),patch.dict(os.environ,{'USERPROFILE':str(home),'HOME':str(home),'APPDATA':str(appdata),'LOCALAPPDATA':str(localappdata)}):
            assert not install.find_target()[1]
            # A CI smoke test has its own user directory and private startup port.
            # Prove the production running-app guard first, then mock only the
            # host-wide port probe for the two isolated installer invocations.
            # Never stop or interfere with a real RenderFarm on the build host.
            with patch.object(install,'_app_ports_active',return_value=8765):
                try:
                    install.install('yes')
                except RuntimeError as exc:
                    assert 'Port 8765' in str(exc),str(exc)
                else:
                    raise AssertionError('Running-app protection did not stop installation')
                assert not root.exists()
            with patch.object(install,'_app_ports_active',return_value=None):
                dst=install.install('yes')
            assert (desktop/'RenderFarm Studio.lnk').is_file()
            assert (appdata/'Microsoft/Windows/Start Menu/Programs/RenderFarm Studio.lnk').is_file()
            assert (dst/'model_requirements.py').is_file()
            assert json.loads((dst/install.MARKER).read_text(encoding='utf-8'))['version']==install.VERSION
            with socket.socket() as sock:
                sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
            proc=subprocess.Popen([sys.executable,str(dst/'app.py'),'--no-browser','--port',str(port)],cwd=dst)
            try:
                for _ in range(60):
                    if proc.poll() is not None:raise RuntimeError('Fresh app exited')
                    try:
                        with urlopen(f'http://127.0.0.1:{port}/api/build-info',timeout=.5) as r:info=json.load(r)
                        assert info['version']==install.VERSION
                        assert Path(info['install_dir'])==dst
                        break
                    except OSError:time.sleep(.25)
                else:raise RuntimeError('Fresh app did not respond')
            finally:
                proc.terminate();proc.wait(timeout=10)
            keep=dst/'smoke-user-data.txt';keep.write_text('keep')
            with patch.object(install,'_app_ports_active',return_value=None):
                assert install.install('keep')==dst
            assert keep.read_text()=='keep'
            print('Fresh install, desktop/start-menu shortcuts, local startup and in-place update verified')
if __name__=='__main__':main()

