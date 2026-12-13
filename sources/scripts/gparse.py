import re,sys
def parse(text):
    i=0;n=len(text)
    ws=re.compile(r'\s+')
    bare=re.compile(r'[^\s;=,(){}"]+')
    def skip():
        nonlocal i
        while i<n:
            m=ws.match(text,i)
            if m: i=m.end()
            elif text.startswith('//',i):
                j=text.find('\n',i); i=n if j<0 else j
            else: break
    def val():
        nonlocal i
        skip()
        c=text[i]
        if c=='{':
            i+=1;d={}
            while True:
                skip()
                if text[i]=='}': i+=1;return d
                k=val();skip()
                assert text[i]=='=',(text[i-30:i+30],)
                i+=1;v=val();skip()
                assert text[i]==';',text[i-30:i+30]
                i+=1;d[k]=v
        if c=='(':
            i+=1;a=[]
            while True:
                skip()
                if text[i]==')': i+=1;return a
                a.append(val());skip()
                if text[i]==',': i+=1
        if c=='"':
            i+=1;s=[]
            while text[i]!='"':
                if text[i]=='\\':
                    s.append(text[i+1]);i+=2   # keep simple
                else: s.append(text[i]);i+=1
            i+=1;return ''.join(s)
        m=bare.match(text,i);i=m.end();t=m.group(0)
        return t
    skip()
    return val()
if __name__=="__main__":
    d=parse(open(sys.argv[1],encoding='utf-8').read())
    print(d.keys())
