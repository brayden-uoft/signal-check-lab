"""Start local services if needed. Close only processes owned by this launch."""
from pathlib import Path
import socket,sys,subprocess,os
from desktop import launch,HOME
def online(port):
    with socket.socket() as sock:
        sock.settimeout(.3)
        return sock.connect_ex(('127.0.0.1',port))==0
def main():
    owned=[]
    def start(args,path):
        owned.append(subprocess.Popen(args,cwd=path,creationflags=subprocess.CREATE_NO_WINDOW,
          stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL))
    try:
        if not online(8670) and os.getenv('INKLING_HOME'):
            base=Path(os.environ['INKLING_HOME'])
            exe=base/'new'/'llama-server.exe'
            if exe.is_file() and (base/'Inkling.gguf').is_file():
                start([exe,'-m','Inkling.gguf','-a','inkling','--host','127.0.0.1','--port','8670','--jinja','-c','8192','-np','1','-ngl','all','-ot','^blk[.]([0-9]|1[89]|2[0-3])[.]ffn_.*_exps[.]weight=CPU','-t','8','-fa','on','--device','CUDA0','-fit','off','--chat-template-file','chat.jinja','--temp','0','--repeat-penalty','1.1'],base)
        if not online(8770):start([sys.executable,'local.py'],HOME.parent)
        launch()
    finally:
        for proc in reversed(owned):
            if proc.poll() is None:proc.terminate()
if __name__=='__main__':main()
