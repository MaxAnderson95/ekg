import os,pty,sys,time,select,struct,fcntl,termios,signal,re,statistics
def run(argv,keys,marker,settle):
    pid,fd=pty.fork()
    if pid==0:
        os.environ.update(TERM='xterm-256color',COLORTERM='truecolor',KUBECONFIG='/tmp/opencode/kind/kubeconfig'); os.execvp(argv[0],argv)
    fcntl.ioctl(fd,termios.TIOCSWINSZ,struct.pack('HHHH',40,160,0,0)); os.kill(pid,signal.SIGWINCH)
    t0=time.time(); buf=b''; first=None
    def drain(sec):
        out=b''; end=time.time()+sec
        while time.time()<end:
            r,_,_=select.select([fd],[],[],max(0,end-time.time()))
            if r:
                try: out+=os.read(fd,65536)
                except OSError: break
        return out
    while time.time()-t0<20 and first is None:
        if select.select([fd],[],[],0.5)[0]:
            buf+=os.read(fd,65536)
            if re.search(marker,buf): first=time.time()-t0
    drain(settle); lats=[]
    for i in range(keys):
        while select.select([fd],[],[],0.03)[0]: os.read(fd,65536)
        t=time.time(); os.write(fd,b'j')
        lats.append((time.time()-t)*1000 if select.select([fd],[],[],2)[0] else 2000)
        time.sleep(0.05)
    os.kill(pid,signal.SIGKILL); os.waitpid(pid,0)
    return first,lats
argv=sys.argv[2:]; m=sys.argv[1].encode()
fs=[];ls=[]
for i in range(5):
    f,l=run(argv,20,m,2.5); fs.append(f); ls+=l
ls.sort(); print(argv[0],'first rows ms',[round(f*1000) if f else None for f in fs],'key->paint ms median %.2f p95 %.2f max %.2f'%(statistics.median(ls),ls[int(len(ls)*.95)],ls[-1]))
