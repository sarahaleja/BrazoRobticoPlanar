"""Procesamiento reproducible de los CSV experimentales, sin alterar datos crudos."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parent
DATA=ROOT/"datos_crudos"/"caracterizacion_ldr"
OUT=ROOT/"graficas"/"caracterizacion_ldr"
PRO=ROOT/"datos_procesados"
def load(name): return pd.read_csv(DATA/(name+".csv"))
def main():
    OUT.mkdir(parents=True,exist_ok=True); PRO.mkdir(exist_ok=True)
    off,on,s1,s2,joint,rep=[load(n) for n in ("iluminacion_ambiental","led_encendido","barrido_servo1","barrido_servo2","caracterizacion_conjunta","reproducibilidad")]
    stats=[]; maxima=[]
    for p in ("P1","P2","P3"):
        q=joint[joint.objetivo==p].pivot(index="servo1_deg",columns="servo2_deg",values="adc").sort_index().sort_index(axis=1)
        q.to_csv(PRO/f"matriz_{p}.csv")
        z=q.to_numpy(); x,y=np.meshgrid(q.columns,q.index)
        fig,ax=plt.subplots()
        im=ax.imshow(z,origin="lower",vmin=1400,vmax=4095,cmap="viridis",aspect="auto")
        ax.set(xticks=range(5),yticks=range(5),xticklabels=q.columns,yticklabels=q.index,xlabel="Servo 2 (°)",ylabel="Servo 1 (°)",title=f"Mapa ADC {p}")
        for i,j in np.ndindex(z.shape): ax.text(j,i,f"{z[i,j]:.2f}",ha="center",va="center",fontsize=7,color="white" if z[i,j]<3200 else "black")
        fig.colorbar(im,ax=ax,label="ADC");fig.tight_layout();fig.savefig(OUT/f"mapa_{p}.png",dpi=200);plt.close(fig)
        fig=plt.figure();ax=fig.add_subplot(projection="3d")
        surf=ax.plot_surface(x,y,z,cmap="viridis",vmin=1400,vmax=4095,edgecolor="gray",linewidth=.4)
        ax.scatter(x,y,z,s=10);ax.set(xlabel="Servo 2 (°)",ylabel="Servo 1 (°)",zlabel="ADC",title=f"Superficie {p}",zlim=(1400,4095))
        fig.colorbar(surf,ax=ax,shrink=.6);fig.tight_layout();fig.savefig(OUT/f"superficie_{p}.png",dpi=200);plt.close(fig)
        row={"objetivo":p,"fondo_media":off.loc[off.objetivo==p,"adc"].mean(),"led_media":on.loc[on.objetivo==p,"adc"].mean(),"matriz_min":z.min(),"matriz_max":z.max(),"matriz_rango":np.ptp(z),"matriz_saturados":int((z==4095).sum())}
        fig,ax=plt.subplots()
        for k,df in enumerate((s1,s2),1):
            t=df[df.objetivo==p].sort_values("desviacion_deg")
            ax.plot(t.desviacion_deg,t.adc,"o-",label=f"Servo {k}")
            v=t.set_index("desviacion_deg").adc
            row[f"sensibilidad_s{k}_adc_deg"]=(abs(v[-5]-v[0])+abs(v[5]-v[0]))/10
        ax.axhline(4095,linestyle="--");ax.axhline(row["fondo_media"],linestyle=":")
        ax.set(xlabel="Desviación angular (°)",ylabel="ADC",title=f"Barridos {p}",ylim=(0,4200));ax.legend();fig.tight_layout();fig.savefig(OUT/f"barridos_{p}.png",dpi=200);plt.close(fig)
        r=rep[rep.objetivo==p];row.update(retorno_media=r.adc_retorno.mean(),retorno_sd=r.adc_retorno.std(ddof=1),alejado_media=r.adc_alejado.mean(),incremento_media=(r.adc_retorno-r.adc_alejado).mean(),retornos_saturados=int((r.adc_retorno==4095).sum()),retornos_mayor_4000=int((r.adc_retorno>4000).sum()))
        fig,ax=plt.subplots();ax.bar(r.ciclo-.18,r.adc_alejado,.36,label="Alejado");ax.bar(r.ciclo+.18,r.adc_retorno,.36,label="Retorno");ax.set(xlabel="Ciclo",ylabel="ADC",title=f"Repetibilidad {p}",ylim=(0,4200));ax.legend();fig.tight_layout();fig.savefig(OUT/f"repetibilidad_{p}.png",dpi=200);plt.close(fig)
        for i,j in np.ndindex(z.shape):
            neighbors=[z[a,b] for a,b in ((i-1,j),(i+1,j),(i,j-1),(i,j+1)) if 0<=a<5 and 0<=b<5]
            if all(z[i,j]>v for v in neighbors): maxima.append({"objetivo":p,"servo1_deg":q.index[i],"servo2_deg":q.columns[j],"adc":z[i,j],"global_matriz":bool(z[i,j]==z.max())})
        stats.append(row)
    pd.DataFrame(stats).to_csv(PRO/"estadisticas_objetivos.csv",index=False)
    pd.DataFrame(maxima).to_csv(PRO/"maximos_locales.csv",index=False)
if __name__=="__main__": main()
