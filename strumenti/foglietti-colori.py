# post-it negli altri colori: la carta cambia tinta, puntina e ombra restano. Uso: colori.py cartella
import subprocess, sys
D=sys.argv[1]; BASE=(255,224,142); L=lambda r,g,b:.30*r+.59*g+.11*b
COL={"celeste":(158,208,250),"bianco":(246,247,250),"arancio":(255,190,130)}
for n,w,h in(("foglietto",648,360),("foglio",648,648)):
    raw=subprocess.run(["ffmpeg","-loglevel","error","-i",f"{D}/{n}.png","-f","rawvideo","-pix_fmt","rgba","-"],capture_output=True,check=True).stdout
    # carta di riferimento: il giallo più comune
    from collections import Counter
    c=Counter((raw[i],raw[i+1],raw[i+2]) for i in range(0,len(raw),4) if raw[i+3]==255); base=c.most_common(1)[0][0]; print(n,base,len(raw)==w*h*4)
    lb=L(*base)
    for k,t in COL.items():
        o=bytearray(raw)
        for i in range(0,len(raw),4):
            r,g,b,a=raw[i:i+4]
            if a==0: continue
            m=max(r,g,b); y=(min(r,g)-b)/m if m else 0; q=min(1,max(0,y/.16))
            if q==0: continue
            s=L(r,g,b)/lb
            for j,(p,x) in enumerate(zip((r,g,b),t)):
                v=x*s if s<=1 else x+(255-x)*min(1,(s-1)*3)
                if s<1: v=x*(s if k!="bianco" else s**.8)
                o[i+j]=int(max(0,min(255,p+(v-p)*q)))
        subprocess.run(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgba","-s",f"{w}x{h}","-i","-","-frames:v","1",f"{D}/{n}_{k}.png"],input=bytes(o),check=True)
