"""Genera consignas manuales; no mueve el hardware ni inventa lecturas."""
import argparse
P = {"P1": (76.95,26.10), "P2": (113,45), "P3": (108,163)}
def comandos(p, prueba):
    a,b=P[p]
    d=[-15,-10,-5,-2,-1,0,1,2,5,10,15]
    g=[-10,-5,0,5,10]
    if prueba=="servo1": return [(a+x,b) for x in d]
    if prueba=="servo2": return [(a,b+x) for x in d if 5<=b+x<=175]+([(a,175)] if p=="P3" else [])
    if prueba=="matriz": return [(a+x,b+y) for x in g for y in g if x!=0 and y!=0]
    if prueba=="repetibilidad": return [q for x in [(90,90),(a-10,b-10),(a+10,b+10),(a-10,b+10),(a+10,b-10)] for q in (x,(a,b))]
    return [(a,b)]
if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("objetivo",choices=P)
    parser.add_argument("prueba",choices=["servo1","servo2","matriz","repetibilidad","referencia"])
    args=parser.parse_args()
    for a,b in comandos(args.objetivo,args.prueba): print(f"{a:.2f} {b:.2f}")
