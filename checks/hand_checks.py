"""Independent hand checks of the headline numbers (no package code)."""
from math import pi, sqrt, hypot, atan, degrees
import json, sys
G=9.80665
def atm(h,dT=15):
    Ti=288.15-0.0065*h; p=101325*(Ti/288.15)**(G/(287.05*0.0065)); T=Ti+dT
    return p/(287.05*T), sqrt(1.4*287.05*T)
rho,a=atm(0)
R=8.2; A=pi*R**2; Om=248*2*pi/60; U=Om*R
r=json.load(open(sys.argv[1]))
h=r['hover']; m=r['mass']
T=h['T']*1000 if h['T']<1000 else h['T']
rows=[]
def add(name,mine,model,unit,tol=0.005):
    ok=abs(mine-model)<=tol*abs(model)+1e-9
    rows.append((name,mine,model,unit,'OK' if ok else 'CHECK')); 
add('rho SL ISA+15',rho,1.1644,'kg/m3')
add('Disk area',A,211.24,'m2')
add('Tip speed',U,212.96,'m/s')
add('Mass/disk area',m/A,49.11,'kg/m2')
CT=T/(rho*A*U**2); CP=h['shaft']*1000/(rho*A*U**3)
add('C_T',CT,0.00942,'-',0.01); add('C_P',CP,0.000891,'-',0.01)
add('FM = C_T^1.5/(sqrt2 C_P)',CT**1.5/(sqrt(2)*CP),0.726,'-',0.01)
add('Ideal induced power',T*sqrt(T/(2*rho*A))/1000,h['ideal'],'kW',0.01)
add('Installed hover',(h['shaft']+h['tail'])/0.97+45,2466.6,'kW')
sig=6*0.49/(pi*R); add('sigma_e',sig,0.114,'-',0.01)
D=R+hypot(R+0.35+3.30,0.25); add('D-value (Ø3.30 TR)',D,20.053,'m',0.001)
add('Deck margin',20.88-D,0.827,'m',0.01)
D168=8.4+hypot(8.4+0.35+3.30,0.25); add('Deck margin Ø16.80',20.88-D168,0.43,'m',0.03)
RT=1.65; sT=4*0.26/(pi*RT); cap=rho*pi*RT**2*(1200*2*pi/60*RT)**2*sT*0.12/1000
add('Tail capacity Ø3.30',cap,10.308,'kN')
cap338=cap*(3.38/3.30)**3; add('Tail capacity Ø3.38',cap338,11.0763,'kN',0.001)
add('Margin Ø3.30 calm',0.75*cap-7.986,-0.255,'kN',0.05)
add('Margin Ø3.38 0.5 kt',(0.75*cap338-8.300467)*1000,6.78,'N',0.05)
add('Gap Ø3.38 (TR hub fixed)',10.20-8.2-1.69,0.31,'m',0.01)
nd=2*R*(0.1348+0.0071*0.2048161436*m/A); add('NDARC tail Ø',nd,3.382,'m',0.001)
add('Gear mass',0.0325*m*1.08*1.14,415.1,'kg',0.002)
add('Payload',181.4+16*115.6,2031.0,'kg')
add('MGW = empty+payload+fuel',7030.13+2031.0+1313.45,m,'kg',1e-4)
Q=h['shaft']/Om; add('Hover torque',Q,81.46,'kN m',0.005)
add('Tail thrust calm (Q/l)',Q/10.2,7.986,'kN',0.01)
add('Thrust tilt 135 KTAS',degrees(atan(0.5*atm(1830)[0]*(135*0.5144444)**2*3.4/(m*G))),4.47,'deg',0.01)
add('OEI 30s installed',1.37*1736*0.955*0.96,2180.4,'kW',0.001)
add('M1 deck mass < 12 t',r['m1']['deck'],9897.4,'kg',1e-4)
for x in rows: print(f"{x[0]:28s} {x[1]:12.5g} {x[2]:12.5g} {x[3]:6s} {x[4]}")
json.dump(rows,open('hand_checks.json','w'),indent=1)
