# Inventario y auditoría de archivos mecánicos

Archivos aportados por la propietaria el 2026-12-01. Se guardan **sin modificar** (verificado byte a byte; hook de protección activo). Análisis reproducible: `python3 02_mecanica/scripts/analizar_stl.py 02_mecanica/stl/*.stl` → `02_mecanica/scripts/analisis_stl_resultado.json`.
Todas las dimensiones son **del modelo digital** (TEÓRICAS). Las de las piezas impresas se miden en G1.

## Inventario

| Archivo | Tipo | Encabezado / origen | SHA-256 (16) | Estado |
|---|---|---|---|---|
| `stl/Base.stl` | STL binario, 1152 tri. | «Robot 2GDL v2 - orientado» | 33e5016d7971b18e | Versión usada en el 3MF de impresión |
| `stl/Base_v2.stl` | STL binario, 1192 tri. | «Robot 2GDL - Base v2 salida cable lado eje» | eb8de98678f53236 | Variante; **requiere decisión** (D-11) |
| `stl/Eslabon_1.stl` | STL binario, 1338 tri. | «Robot 2GDL v2 - orientado» | 4a3cbe0d6f86baec | Impreso (G-code 2026-11-13) |
| `impresion/Base_y_Eslabon_1.3mf` | Proyecto Creality Print 7.3.1, 2026-11-25 | Objetos «Base» (= Base.stl, ±35 mm) y «Eslabon 1» | 9fdfbb4f1d89567c | Placa de impresión conjunta |
| `impresion/Eslabon_1_KE.gcode` | G-code, Ender-3 V3 KE | PLA 220 °C, capa 0,2 mm, boquilla 0,4 mm, 3 perímetros, relleno 30 %, 7,49 g, 19 min 54 s | d11b8b8effdd3a23 | Evidencia de fabricación |

## Geometría extraída (modelo digital)

### Eslabón 1 (121,83 × 24,0 × 5,0 mm; 8,62 cm³)
| Elemento | Posición x (mm) | Dimensión | Interpretación |
|---|---:|---|---|
| Perforación | −51,93 | Ø5,2 | Cubo/estría del servo del **hombro** (eje q1) |
| Perforaciones | −41,93 y −37,93 | Ø1,6 | Tornillos del horn, a 10 y 14 mm del eje |
| Rebaje | −55,9 … −32,5 | 23,4 × 7,9 (z < 1,6 mm) | Asiento del horn de un brazo |
| Ventana pasante | 31,3 … 57,5 | 26,2 × 12,6 | Alojamiento del cuerpo del SG90 del **codo** |
| Perforación | 28,82 | Ø1,8 | Tornillo de la pestaña del servo del codo |

**Longitud L1:** el STL **no define** el eje del codo; ese eje es el del servo alojado en la ventana. Si L1 = 100 mm, el eje del codo cae en x = 48,07 mm: dentro de la ventana, a 9,4 mm de su borde exterior. Eso es **geométricamente consistente** con un SG90, cuyo eje está desplazado hacia un extremo del cuerpo. Aun así, L1 = 100 mm sigue siendo **provisional** hasta medir la distancia entre ejes con el servo montado (PROT-01).

### Base (70 × 70 × 19,9 mm; 24,49 cm³)
| Elemento | Base.stl | Base_v2.stl |
|---|---|---|
| Orificios de anclaje Ø3,4 (M3) | (±29, ±29) | (±29; −36 y +22) |
| Torre (z = 4 … 19,9) | 18,6 × 33,8, y ∈ [−15,2; 18,6] | Igual, y ∈ [−22,2; 11,6] |
| Alojamiento SG90 | 12,6 × 26,2, y ∈ [−9,8; 16,4] | 12,6 × 26,2, y ∈ [−16,8; 9,4] |
| Tornillo de pestaña Ø1,8 | (0; −12,25) | (0; −19,25) |

**Diferencia entre versiones:** la v2 desplaza 7 mm toda la torre y el alojamiento del servo en −y. Según su nombre, el objetivo es sacar el cable por el lado del eje. En consecuencia, **la posición del eje del hombro respecto a los orificios del tablero cambia 7 mm** según la base instalada. Como las coordenadas P1–P4 se miden desde el eje del hombro, la versión de la base condiciona la ubicación de los objetivos en el tablero (DXF).

## Hallazgos

| # | Hallazgo | Clasificación |
|---|---|---|
| M-01 | Eslabón 1: 121,83 mm totales; el eje del hombro está a 8,99 mm del extremo; L1 = 100 mm es consistente con la ventana del servo del codo, pero no se puede medir desde el STL | Provisional |
| M-02 | Hay dos versiones de base con el eje desplazado 7 mm; el 3MF de impresión usa la v1 | Requiere decisión (D-11) |
| M-03 | El rango del hombro de 0–180° asume que el horn y la torre no interfieren con el eslabón: no verificable sin el ensamble | Pendiente de validación (G1) |
| M-04 | Faltan el **eslabón 2**, el soporte del LED, el botón/tapón con la LDR, los archivos F3D, el DXF del tablero y los scripts de geometría | Pendiente (B-03) |
| M-05 | El horn se fija con 2 tornillos de 1,6 mm; la holgura entre la estría del SG90 y el horn aporta un error angular (por medir) | Pendiente de validación (R-03) |
| M-06 | Pieza en PLA de 5 mm de espesor con relleno del 30 %: la rigidez a flexión para la carga del servo del codo (~9 g) se considera suficiente; no se calculó | Provisional |
