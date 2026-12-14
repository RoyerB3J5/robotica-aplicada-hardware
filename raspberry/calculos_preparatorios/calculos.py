"""Cálculos de referencia aislados: sin ROS, puertos ni actuadores."""
from dataclasses import dataclass
from math import isfinite


def _numero(valor, nombre):
    if isinstance(valor, bool):
        raise ValueError(f"{nombre} debe ser numérico")
    try:
        valor = float(valor)
    except (TypeError, ValueError, OverflowError) as error:
        raise ValueError(f"{nombre} debe ser numérico") from error
    if not isfinite(valor):
        raise ValueError(f"{nombre} debe ser finito")
    return valor


@dataclass(frozen=True)
class ReferenciaArticular:
    posicion: tuple
    velocidad: tuple
    aceleracion: tuple


def trayectoria_quintica(inicio, destino, duracion, instante):
    """Genera q, dq y ddq con extremos en reposo; no son mediciones."""
    q0, q1 = tuple(inicio), tuple(destino)
    if len(q0) != 4 or len(q1) != 4:
        raise ValueError("Se requieren cuatro articulaciones")
    q0 = tuple(_numero(x, "inicio") for x in q0)
    q1 = tuple(_numero(x, "destino") for x in q1)
    T, t = _numero(duracion, "duracion"), _numero(instante, "instante")
    if T <= 0:
        raise ValueError("La duración debe ser positiva")
    s = min(1.0, max(0.0, t / T))
    f = s**3 * (10 + s * (-15 + 6*s))
    df = 30*s*s*(1-s)**2 / T
    ddf = 60*s*(1-s)*(1-2*s) / (T*T)
    return ReferenciaArticular(
        tuple(a + (b-a)*f for a, b in zip(q0, q1)),
        tuple((b-a)*df for a, b in zip(q0, q1)),
        tuple((b-a)*ddf for a, b in zip(q0, q1)),
    )


def ruedas_diferenciales(v, omega, via, radio):
    """Modelo ideal: referencias izquierda y derecha en rad/s, sin deslizamiento."""
    v, omega = _numero(v, "v"), _numero(omega, "omega")
    via, radio = _numero(via, "via"), _numero(radio, "radio")
    if via <= 0 or radio <= 0:
        raise ValueError("La vía y el radio deben ser positivos")
    return ((v - omega*via/2)/radio, (v + omega*via/2)/radio)
