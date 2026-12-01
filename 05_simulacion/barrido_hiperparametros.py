"""Barrido de hiperparámetros (resultados SIMULADOS): alpha, escala del acercamiento, exploración.

Mide, por configuración (4 objetivos x 5 semillas x 400 episodios): cuántas corridas terminan
en el camino óptimo, el exceso de pasos, episodios y movimientos hasta que la política greedy
llega siempre. Los movimientos son el costo de tiempo en el robot.

Uso: python3 05_simulacion/barrido_hiperparametros.py
Salida: 07_validacion/resultados/sim/barrido_2026-12-01/barrido.csv
"""
import csv, itertools, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
RAIZ = Path(__file__).resolve().parents[1]
from entorno import EntornoBrazo, Parametros
from q_learning import AgenteQ, epsilon_episodio
minp={'P1':21,'P2':25,'P3':33,'P4':18}
def run(alpha,escala,usar,emin,dec,q0=0,eps_n=400,seeds=5):
    P=Parametros.desde_json(); P.escala_phi=escala; P.usar_aproximacion=usar
    env=EntornoBrazo(P); res=[]
    for o in minp:
        for sem in range(seeds):
            rng=np.random.default_rng(sem); ag=AgenteQ(env.n_estados,4,alpha,P.gamma,rng,q0)
            tot=0; ok=[]; tots=[]; exitos=[]
            for k in range(eps_n):
                eps=epsilon_episodio(k,1.0,emin,dec); s=env.reset(o)
                while True:
                    si=env.indice_plano(s); a=ag.elegir_accion(si,eps); r=env.step(a)
                    ag.actualizar(si,a,r.recompensa,env.indice_plano(r.estado),r.terminado); s=r.estado
                    if r.terminado or r.truncado: break
                tot+=env.t; tots.append(tot); exitos.append(r.terminado)
                s=env.reset(o); n=0
                while n<150:
                    r=env.step(ag.accion_greedy(env.indice_plano(s))); n+=1; s=r.estado
                    if r.terminado: break
                ok.append((r.terminado, n))
            llega=[a for a,_ in ok]; opt=[a and n==minp[o] for a,n in ok]
            cl=next((i for i in range(eps_n) if all(llega[i:])),None)
            res.append(dict(opt=opt[-1],exceso=ok[-1][1]-minp[o] if ok[-1][0] else None,ep_llega=cl+1 if cl is not None else None,mov_llega=tots[cl] if cl is not None else None,mov_total=tot))
    f=lambda k:[r[k] for r in res if r[k] is not None]
    return sum(r['opt'] for r in res),len(res),np.mean(f('exceso')),np.median(f('ep_llega')),np.median(f('mov_llega')),np.median(f('mov_total'))
out = RAIZ / "07_validacion/resultados/sim/barrido_2026-12-01"; out.mkdir(parents=True, exist_ok=True)
filas = []
for alpha,(usar,escala),(emin,dec) in itertools.product([0.3,0.6,0.9],[(True,10),(True,40),(False,10)],[(0.05,0.98),(0.1,0.99)]):
    o,n,ex,ep,ml,mt=run(alpha,escala,usar,emin,dec)
    filas.append(dict(alpha=alpha, aproximacion=usar, escala_mm=escala if usar else "", eps_min=emin, eps_decaimiento=dec,
                      corridas_optimas=o, corridas=n, exceso_medio_pasos=round(ex, 3), episodios_hasta_llegar_med=ep,
                      movimientos_hasta_llegar_med=ml, movimientos_400ep_med=mt))
    print(filas[-1])
with open(out / "barrido.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(filas[0])); w.writeheader(); w.writerows(filas)
