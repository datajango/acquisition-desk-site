"""Isolated runtime fixture; no production host or database is supported."""
from pathlib import Path
import json,os,socket,sys,tempfile
import yaml
ROOT=Path(__file__).resolve().parents[1]
KALOS=Path(os.environ.get('KALOS_REPO',ROOT.parent/'kalos')).resolve()
RUNTIME=Path(os.environ.get('KALOS_RUNTIME',Path.home()/'.cache/isdg-runtime/0.29.14-657b1fb70')).resolve()
sys.path.insert(0,str(KALOS/'tools/repro/adl'))
import _harness as h
h.WORK=Path(tempfile.mkdtemp(prefix='acquisition-qa-'))
h.DB='kalos_acquisition_qa'
with socket.socket() as sock:sock.bind(('127.0.0.1',0));h.PORT=sock.getsockname()[1]
h.BASE=f'http://127.0.0.1:{h.PORT}'
os.environ['LD_LIBRARY_PATH']=str(RUNTIME/'lib')
h.binary=lambda:RUNTIME/'bin/kalosd.exe'
seed=yaml.safe_load((ROOT/'seeds/seed.yaml').read_text())
seed['roles'].append({'name':'member'})
seed['users'].append({'username':'bob','email':'bob@qa.example.invalid','password':'Bob12345!'})
seed['assignments'].append({'username':'bob','roles':['member']})
h.SEED=yaml.safe_dump(seed,sort_keys=False)
h.PASSWORDS.update({u['username']:u['password'] for u in seed['users']})
files={p:(ROOT/p).read_text() for p in ['suite.yaml','backend/domain.yaml']}
class Server(h.Server):
 def __init__(self):super().__init__(files,'suite.yaml','postgres')
 def _config(self):
  c=super()._config();c['core']['plugin_dirs']=[str(RUNTIME/'plugins')];c['adl']['domain_files'][0]=str(RUNTIME/'adl/identity.yaml');return c
 def seed_report(self):return json.loads((h.WORK/'tmp/seeder-state.json').read_text())
