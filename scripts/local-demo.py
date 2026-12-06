#!/usr/bin/env python3
"""Start a disposable demo and same-origin local preview; Ctrl-C stops both."""
import signal,socket,subprocess,sys,time
from runtime import Server,h,ROOT
with Server() as server:
 with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
 preview=subprocess.Popen([sys.executable,str(ROOT/'scripts/preview.py'),h.BASE,str(port)])
 try:
  (ROOT/'work').mkdir(exist_ok=True)
  (ROOT/'work/preview.json').write_text(__import__('json').dumps({'url':f'http://127.0.0.1:{port}','upstream':h.BASE,'work':str(h.WORK)}))
  print(f'PREVIEW http://127.0.0.1:{port}/',flush=True)
  signal.signal(signal.SIGTERM,lambda *_:sys.exit(0))
  while True:time.sleep(1)
 except KeyboardInterrupt:pass
 finally:preview.terminate();preview.wait(timeout=5)
