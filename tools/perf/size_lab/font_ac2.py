import os,sys; T=os.environ['TREE'].rstrip('/')+'/'; sys.path[:0]=[os.path.dirname(os.path.abspath(__file__)),T+'tools']; os.chdir(T)
from font_ac import *
D=dict(C)
D.update({
'lueul+uu':lambda l,u,ul,ur,ll,uu,*k:(cl(l),cl(u),cl(ul),l==ul,u==uu),
'lueul+ur0':lambda l,u,ul,ur,ll,uu,*k:(cl(l),cl(u),cl(ul),l==ul,ur==0),
'lueul+x0':lambda l,u,ul,ur,ll,uu,x,y,w,h:(cl(l),cl(u),cl(ul),l==ul,x==0),
'lueul+y0':lambda l,u,ul,ur,ll,uu,x,y,w,h:(cl(l),cl(u),cl(ul),l==ul,y==0),
'lue+uu':lambda l,u,ul,ur,ll,uu,*k:(cl(l),cl(u),l==ul,u==uu),
'luul+ll':lambda l,u,ul,ur,ll,uu,*k:(cl(l),cl(u),cl(ul),cl(ll)),
'luul+uu':lambda l,u,ul,ur,ll,uu,*k:(cl(l),cl(u),cl(ul),cl(uu)),
'g3':lambda l,u,ul,ur,ll,uu,*k:min(2,max(0,l+u-ul)//6),
'g2':lambda l,u,ul,ur,ll,uu,*k:int(l+u-ul>7),
'lgu':lambda l,u,ul,ur,ll,uu,*k:int(l>u),
'lt':lambda l,u,ul,ur,ll,uu,*k:(l+u)//10,
'u3':lambda l,u,ul,ur,ll,uu,*k:u//6,
'l3':lambda l,u,ul,ur,ll,uu,*k:l//6,
'g4':lambda l,u,ul,ur,ll,uu,*k:max(0,min(15,l+u-ul))//4,
'ur':lambda l,u,ul,ur,ll,uu,*k:cl(ur),
})
def show(n,e):
    t,k,d=pix(img,e); a=pix(['L'],e); print(f"{n:44} img {t:6.0f}+{k:4}={t+k:6.0f} dec {d}   L {a[0]:.0f}+{a[1]}={a[0]+a[1]:.0f}")
    return t+k
print('eq context'); 
for ce in ['lue','lueul','luulure','lueul+uu','lueul+ur0','lueul+x0','lueul+y0','lue+uu']: show('ce '+ce,eqm(D[ce],D['luul'],D['luul'],D['-']))
print('z,f context')
for c in ['l','lu','luul','luulur','luul+ll','luul+uu','lu5']: show('zf '+c,eqm(D['lueul'],D[c],D[c],D['-']))
print('mid')
for c in ['-','l','lu','g2','g3','g4','grad8','lgu','lt','u3','l3','l5','u5','ur','sum','sum4']: show('mid '+c,eqm(D['lueul'],D['luul'],D['luul'],D[c]))
