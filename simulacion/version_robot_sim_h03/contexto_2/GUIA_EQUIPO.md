# Guía de trabajo en equipo

Repositorio privado en GitHub. Plan y pruebas: [PLAN_AVANCE.md](PLAN_AVANCE.md). Registro: [pruebas/](pruebas/README.md).

## 1. Dueños de cada frente

Un archivo CAD binario (`.f3d`, `.SLDPRT`, `.SLDASM`, `.step`) **solo lo edita su dueño**. Git no puede combinar dos versiones de un binario: si dos personas lo editan a la vez, el trabajo de una se pierde.

| Frente | Archivos | Dueño | Valida (otra persona) |
|---|---|---|---|
| CAD brazo (script Fusion) | `Propuesta_brazo/CAD FIles/Brazo_4GDL/` | Gustavo | Renzo R |
| CAD carro (SolidWorks) | `CAD/` | Renzo R | Gustavo |
| Impresión 3D y ensamble mecánico sin electrónica (F1–F3) | `Brazo_4GDL/STL_impresion/`, perfiles del slicer | Gustavo + Renzo R | entre ellos |
| Esquemático y arquitectura electrónica (F0.4, F4.1) | `electronica/` | Cesar | Mauricio + Renzo C |
| Pruebas de electrónica en banco (F4.2–F4.3, `ELE-`) | `electronica/banco/`, `pruebas/` | Mauricio + Renzo C | Cesar |
| ROS 2 / Gazebo (F7) | `ros2_ws/` | Boni | Cesar |
| Modelo MATLAB, registro de pruebas y coordinación | `0_comun/`…`3_integracion/`, `pruebas/`, `PLAN_AVANCE.md` | Cesar | — |

**Quien valida no es quien diseñó.** El validador hace las pruebas `IMP-`/`MEC-`/`ELE-` y aprueba el Pull Request. Las tareas de cada uno están en `PLAN_AVANCE.md` §6.

## 2. Instalar y clonar (una sola vez)

1. Instalar [Git](https://git-scm.com/) (trae Git LFS) y crear una cuenta de GitHub.
2. Aceptar la invitación al repositorio.
3. En PowerShell:

```powershell
git lfs install
```

```powershell
git clone https://github.com/USUARIO/REPO.git
```

```powershell
git config user.name "Nombre Apellido"
```

## 3. Flujo diario

```powershell
git switch main
```

```powershell
git pull
```

```powershell
git switch -c cad/yugo-refuerzo
```

… trabajar …

```powershell
git add -A
```

```powershell
git commit -m "MEC-05: yugo_t 4 -> 5 mm por deflexión de 7 mm"
```

```powershell
git push -u origin cad/yugo-refuerzo
```

Luego, en GitHub, abrir un **Pull Request** hacia `main`, vincular el Issue (`Closes #12`) y pedir revisión al validador.

Nombres de ramas: `cad/…`, `carro/…`, `imp/…`, `ele/…`, `mat/…`, `ros/…`, `pruebas/…`.

## 4. Reglas para el CAD del brazo

El brazo **no se edita a mano en el ensamble**. Se genera con `generar_brazo_4gdl.py`:

1. Cambiar la medida en el diccionario `P` del script.
2. En Fusion: documento nuevo → *Utilities → Scripts* → ejecutar el script (llama a `build()`). Regenera el `.f3d`, el `.step` y los STL.
3. Si el cambio se hizo a mano en el documento del módulo (`generar_modulo_articulacion.py`), nombrar la operación con prefijo `MAN_` y anotarla en `CAMBIOS_MANUALES.md` para pasarla luego al script.
4. Subir en el mismo commit el script, los STL/3MF regenerados y la nota en `CAMBIOS_MANUALES.md`.
5. Si cambian longitudes o masas, actualizar `0_comun/parametros_robot.m` y correr `ejecutar_todo` en MATLAB.

El script importa `CAD FIles/Servo.f3d` y `CAD FIles/Potencimetro_1.f3d` (en la raíz): no moverlos.

## 5. Reglas para el CAD del carro

- Un solo dueño para `Robot_Movil_V0.SLDASM`. Si otro necesita tocar una pieza, primero la bloquea:

```powershell
git lfs lock "CAD/PRT_Chasis_01.SLDPRT"
```

  y al terminar (después del push):

```powershell
git lfs unlock "CAD/PRT_Chasis_01.SLDPRT"
```

- Exportar también un `.step` del ensamble en cada hito para quien no tenga SolidWorks.
- La interfaz con el brazo (placa de 130×130 mm, patrón de 110 mm, 4×M3) no se cambia sin avisar al dueño del brazo.

## 6. Tareas y validación en GitHub

- **Issues:** uno por tarea del plan (`F2.3 Módulo J2`) y uno por prueba (`MEC-02 Juego por articulación`).
- **Projects:** tablero con columnas *Por hacer → En curso → Probando → Hecho*. Una tarea pasa a **Hecho** solo con su prueba en `OK` en `pruebas/registro_pruebas.csv`.
- **Etiquetas de versión** al cerrar cada hito (las crea el coordinador):

```powershell
git tag v0.1-impresion
```

```powershell
git push origin --tags
```

  El registro de pruebas usa esa etiqueta en la columna `version_cad`, para saber con qué versión se imprimió o armó cada pieza.

## 7. Qué NO se sube

- Archivos del E14 (zip, `Joint Test v10.f3d`, `.step` original, `Individual STL Files/`) → Drive del equipo: _(pegar enlace)_
- Fotos y videos de pruebas → Drive (ver `pruebas/evidencias/README.md`).
- G-code, temporales de MATLAB/SolidWorks (ya están en `.gitignore`).

Cuota gratuita de Git LFS: 1 GB de almacenamiento y 1 GB de descarga al mes para todo el repo. No subir STL ni CAD de prueba sin necesidad.
