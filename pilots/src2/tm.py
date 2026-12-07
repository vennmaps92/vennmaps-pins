import math, re
a=6378137.0; f=1/298.257222101; e2=f*(2-f); ep2=e2/(1-e2)
def M(phi):
    return a*((1-e2/4-3*e2**2/64-5*e2**3/256)*phi-(3*e2/8+3*e2**2/32+45*e2**3/1024)*math.sin(2*phi)
              +(15*e2**2/256+45*e2**3/1024)*math.sin(4*phi)-(35*e2**3/3072)*math.sin(6*phi))
def fwd(lon,lat,lon0,lat0,k0=1.0):
    phi=math.radians(lat); lam=math.radians(lon-lon0)
    N=a/math.sqrt(1-e2*math.sin(phi)**2); T=math.tan(phi)**2; C=ep2*math.cos(phi)**2; A=lam*math.cos(phi)
    x=k0*N*(A+(1-T+C)*A**3/6+(5-18*T+T*T+72*C-58*ep2)*A**5/120)
    y=k0*(M(phi)-M(math.radians(lat0))+N*math.tan(phi)*(A*A/2+(5-T+9*C+4*C*C)*A**4/24+(61-58*T+T*T+600*C-330*ep2)*A**6/720))
    return x,y
def topix(p,lon,lat):
    lat0=float(re.search(r'lat_0=([-0-9.]+)',p['proj']).group(1)); lon0=float(re.search(r'lon_0=([-0-9.]+)',p['proj']).group(1))
    x,y=fwd(lon,lat,lon0,lat0); x0,y0,x1,y1=p['extent']; W,H=p['size']
    return (x-x0)/(x1-x0)*W,(y1-y)/(y1-y0)*H
