# -*- coding: utf-8 -*-
"""
Brazo 4GDL con ACOPLE DIRECTO (estilo E14 "Servo Plate" + "Servo Arm"), sin engranaje
ni potenciometro. Genera el ensamble completo en un documento NUEVO de Fusion 360.

  J1  cintura (giro z)  : servo vertical en la base -> acople -> tornamesa; la tornamesa gira
                          sobre un rodamiento de bolas de 6 mm (J0: pista interior en su falda,
                          pista exterior partida = Base_Carcasa + Anillo_Rodamiento_Sup)
  J2  hombro  (pitch y) : caja de servo sobre la tornamesa -> yugo en U L1
  J3  codo    (pitch y) : caja de servo sobre el yugo L1   -> yugo en U L2
  J4  muneca  (pitch y) : caja de servo sobre el yugo L2   -> yugo en U L3 -> garra
  Garra                 : 2 dedos con engranajes rectos (m=1, z=20) movidos por un MG90S

Cada yugo en U: lado servo = placa atornillada al ACOPLE (disco en el estriado del servo,
tornillo M3 central + 4 M3x6), lado opuesto = BRAZO DEL POTENCIOMETRO (como el "Potentiometer
Arm" del E14): el potenciometro (Potencimetro_1.f3d, rotativo 16 mm, M7) va alojado bajo el servo,
coaxial con su eje, y el yugo abraza su eje con una abrazadera (ranura + M3). La carga NO pasa
por el eje del pot: el yugo gira sobre un buje impreso d25 alrededor del alojamiento.
Los pots de J2..J4 son los de eje 5 mm mas corto; el cubo del yugo esta acortado para ellos.
J1 (base) no lleva potenciometro coaxial (su eje queda del lado fijo): su angulo lo mide el pot
"largo" montado en una torre de la Base_Carcasa, con un pinon z=60 que engrana con dientes
z=92 (m=1) tallados en el borde de la tornamesa (180 deg de cintura = 276 deg de pot, sentido
inverso). En Fusion el pinon esta enlazado a J1 con un motion link.
La caja con pot y la tapa llevan los empalmes que el usuario hizo a mano (funcion empalmes()).

Uso: en Fusion, Utilities > Scripts (o exec desde MCP) y llamar build().
Todas las medidas en mm (Fusion trabaja en cm internamente).
"""
import adsk.core, adsk.fusion, math, os

AQUI = os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() else \
    r'C:/CEJU/UNT/CICLO X/ROBOTICA_APLICADA/UNIDAD 3/robot_movil_4gdl_Robotica/Propuesta_brazo/CAD FIles/Brazo_4GDL'
SERVO_F3D = os.path.join(AQUI, '..', '..', '..', 'CAD FIles', 'Servo.f3d')
POT_F3D = os.path.join(AQUI, '..', '..', '..', 'CAD FIles', 'Potencimetro_1.f3d')

# ----------------------------------------------------------------------------- parametros
P = dict(
    # servo 1.8 N m (medido en Servo.f3d, marco propio S: x ancho, y alto, z largo)
    sx0=0.0, sx1=20.0, sz0=-40.0, sz1=0.0,     # cuerpo
    # 2026-11-19: el usuario midio 29 mm (no 27) del fondo del servo a la cara inferior de las orejas;
    # se asume que todo lo que esta sobre las orejas sube igual (+2: orejas, estriado, tapa, acople)
    s_ala_y0=29.0, s_ala_y1=31.5,              # orejas (cara inferior / superior)
    s_eje_x=10.0, s_eje_z=-10.0,               # eje de salida
    s_estriado_y0=44.0, s_estriado_y1=48.0,    # estriado d6
    holg=0.3,                                  # holgura caja-servo por lado
    # caja del servo
    pared_x=4.8, piso=3.0, caja_z0=-50.0, caja_z1=10.0,
    # potenciometro (Potencimetro_1.f3d): marco propio z = eje (eje hacia +z), cara de montaje
    # en z=2.5, centro (x=0, y=8.55); cuerpo d17 x 8.5 detras de la cara; buje M7 x 6.3;
    # eje d6 moleteado que sobresale 12.2 del buje; terminales radiales hacia -y (placa 15 mm);
    # pestana antirrotacion 0.9x2 a r 8.0 en +x (alto 1.5); tuerca M7 de 2 mm + arandela
    # pot_buje_d 7.4 -> 10.5 y pot_term_l 17 -> 22 (terminales + canal de cables 5 mm mas hondos):
    # cambios manuales del usuario (2026-11-19, Modulo_Articulacion). Luego pot_buje_d -> 11.0 y
    # pot_pin_lado=-1: en los pots reales la pestana esta al lado opuesto al del modelo (-x / -v)
    pot_cara_y=-9.0, pot_panel_t=2.0, pot_r=9.0, pot_buje_d=11.0, pot_pin_r=8.0, pot_pin_d=3.0,
    pot_pin_lado=-1,
    pot_term_l=22.0,
    # eje del pot: en Potencimetro_1.f3d (pot "largo") la punta esta en z=21 y la cara de la tuerca
    # en z=7 (14 mm medidos). Los pots de J2..J4 tienen el eje 5 mm mas corto (punta en S y=-22.5)
    pot_tip_z=21.0, pot_eje_corto=5.0, pot_buje_fin_z=9.1,   # fin del buje roscado M7 (z del pot)
    buje_ri=9.5, buje_re=12.5, buje_y0=-16.5,  # buje impreso de giro (lleno de grasa)
    # acople (disco sobre el estriado)
    tapa_y1=46.0,                              # cara superior de la tapa (debajo del yugo)
    ac_r=10.0, ac_y0=44.3, ac_y1=48.3, ac_estriado_d=6.0, ac_pcd=14.0,
    # tornillos acople <-> yugo/tornamesa: M3 (antes M2; el usuario no consigue M2). Rosca en el
    # acople (d2.5), paso d3.4 y cabeza d6.2 x 3 en la placa. Largo: M3x6
    ac_tor_d=2.5, ac_paso_d=3.4, ac_cab_d=6.2, ac_cab_h=3.0,
    # yugo
    yugo_r=16.0, placa_servo_t=5.0, pivote_y0=-18.5, pivote_y1=-11.5, travesano_t=6.0,
    # cubo-abrazadera del eje del pot: termina 1.5 mm pasada la punta del eje corto (y=-22.5)
    cubo_r=8.0, cubo_y0=-24.0, eje_pot_d=6.1,
    # patron de tornillos caja/travesano/tornamesa (e, a) en marco J
    patron=[(-11.5, 2.0), (11.5, 2.0), (-11.5, 11.0), (11.5, 11.0)],
    a0=18.4,                                   # plano del brazo (a del centro del yugo)
    # longitudes (eje a eje) - parametros.csv
    L1=110.0, L2=100.0, L3=60.0,              # L3 = eje J4 -> cara de montaje de la garra
    # base
    base_lado=130.0, base_t=5.0, base_patron=110.0,
    torna_r=47.7, torna_t=6.0,                 # torna_r <= labio interior (deja cargar las bolas)
    # rodamiento de bolas de la cintura (J0 / 'J1_cintura'), estilo Base Joint del E14:
    # pista interior de una pieza = falda de la tornamesa (gira); pista exterior partida en el
    # plano de las bolas: mitad inferior en la Base_Carcasa + Anillo_Rodamiento_Sup atornillado.
    # Ranuras en V de 90 deg con fondo plano (contacto a 45 deg en 4 puntos, se imprime sin soportes)
    bola_d=6.0, bola_holg=0.15,                # diametro de bola medido / holgura normal al flanco
    rod_rp=49.5,                               # radio del circulo de bolas
    rod_labio=1.8,                             # labios a rp -/+ 1.8 (>=1.6 para poder cargar las bolas)
    rod_fondo=3.3,                             # fondo plano de la V a rp -/+ 3.3
    rod_dz=9.0,                                # plano de bolas 9 mm debajo de la cara inf. de la tornamesa
    falda_ri=43.6, falda_bajo=2.0,             # falda: radio interior; labio inferior bajo la ranura
    rod_pared=3.0,                             # pared detras del fondo de la pista exterior
    rod_sup_t=5.0,                             # espesor del anillo superior
    rod_n=50,                                  # bolas (caben 51)
    rod_torn_r=59.5, rod_oreja_r=4.5, rod_torn_n=6,   # 6 x M3 anillo sup -> base (orejas exteriores)
    # pot de la cintura (J0): pot "largo" en una torre de la base, pinon z=60 en su eje que engrana
    # con dientes tallados en el borde de la tornamesa (z=92, m=1) -> 180 deg de cintura = 276 deg de pot
    j0_m=1.0, j0_z_torna=92, j0_z_pot=60, j0_holg=0.2,    # holg: juego extra en la distancia entre ejes
    j0_ang=30.0,                               # direccion de la torre (entre orejas del anillo y tornillos del carro)
    j0_t=5.0, j0_gap=0.5,                      # espesor del pinon; separacion sobre la cara inf. de la tornamesa
    j0_cubo_r=6.0, j0_eje_d=6.0,               # cubo del pinon (a presion sobre el eje moleteado)
    torre_a=12.0, torre_bolsillo_r=9.5,        # media anchura de la torre; bolsillo del cuerpo del pot
    # calza del pot J0: tubo suelto que se mete por la ventana bajo el cuerpo del pot ya atornillado
    calza_r=8.0, calza_ri=4.0, calza_holg=0.2, calza_lengua=3.0,
    # garra
    m_engr=1.0, z_engr=20, c_engr=20.1, palma_t=4.0, dedo_w0=4.5, dedo_w1=14.5,
    # masas
    densidad_pla=1.24, relleno_ef=0.55, masa_servo=60.0, masa_mg90s=13.4, masa_pot=9.4, carga_g=150.0,
)

tb = adsk.fusion.TemporaryBRepManager.get()
BT = adsk.fusion.BooleanTypes


def P3(x, y, z):
    return adsk.core.Point3D.create(x / 10.0, y / 10.0, z / 10.0)


def V3(x, y, z):
    return adsk.core.Vector3D.create(x, y, z)


def box(x0, x1, y0, y1, z0, z1):
    obb = adsk.core.OrientedBoundingBox3D.create(
        P3((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), V3(1, 0, 0), V3(0, 1, 0),
        abs(x1 - x0) / 10, abs(y1 - y0) / 10, abs(z1 - z0) / 10)
    return tb.createBox(obb)


def obox(c, dl, dw, L, W, H):
    obb = adsk.core.OrientedBoundingBox3D.create(P3(*c), V3(*dl), V3(*dw), L / 10, W / 10, H / 10)
    return tb.createBox(obb)


def cyl(p0, p1, r):
    return tb.createCylinderOrCone(P3(*p0), r / 10, P3(*p1), r / 10)


def U(a, *bs):
    for b in bs:
        tb.booleanOperation(a, b, BT.UnionBooleanType)
    return a


def D(a, *bs):
    for b in bs:
        tb.booleanOperation(a, b, BT.DifferenceBooleanType)
    return a


def hexa_y(cx, cz, y0, y1, F):
    """Hexagono (tuerca) de entre-caras F con eje y."""
    s = F / math.sqrt(3)
    h = None
    for k in range(3):
        t = math.radians(60 * k)
        b = obox((cx, (y0 + y1) / 2, cz), (math.cos(t), 0, math.sin(t)), (0, 1, 0), F, abs(y1 - y0), s)
        h = b if h is None else U(h, b)
    return h


def add_body(comp, body, name):
    bf = comp.features.baseFeatures.add()
    bf.startEdit()
    comp.bRepBodies.add(body, bf)
    bf.finishEdit()
    b = bf.bodies.item(0)
    b.name = name
    return b


SERVO_ALA_MODELO = 27.0     # cara inferior de las orejas en Servo.f3d


def subir_servo(comp):
    """El servo real mide s_ala_y0 (29) del fondo a las orejas y Servo.f3d 27: se sube el modelo
    para que orejas y estriado coincidan con la caja/tapa/acople (abajo queda el hueco de 2 mm)."""
    dy = P['s_ala_y0'] - SERVO_ALA_MODELO
    if abs(dy) < 1e-6:
        return
    comps = [comp] + [o.component for o in comp.allOccurrences]
    hechos = set()
    for c in comps:
        if c.entityToken in hechos or not c.bRepBodies.count:
            continue
        hechos.add(c.entityToken)
        col = adsk.core.ObjectCollection.create()
        for b in c.bRepBodies:
            col.add(b)
        mv = adsk.core.Matrix3D.create()
        mv.translation = V3(0, dy / 10.0, 0)
        mi = c.features.moveFeatures.createInput2(col)
        mi.defineAsFreeMove(mv)
        c.features.moveFeatures.add(mi)


def mat_trans(x, y, z):
    m = adsk.core.Matrix3D.create()
    m.translation = V3(x / 10, y / 10, z / 10)
    return m


def mat_cs(o, xa, ya, za):
    m = adsk.core.Matrix3D.create()
    m.setWithCoordinateSystem(P3(*o), V3(*xa), V3(*ya), V3(*za))
    return m


# ============================================================================ PIEZAS
def pieza_caja(con_pot=True):
    """Caja del servo, en el marco S del servo. con_pot=True: alojamiento del potenciometro
    coaxial bajo el servo (J2..J4); con_pot=False: caja de la base (J1)."""
    h = P['holg']
    x0, x1 = P['sx0'] - P['pared_x'], P['sx1'] + P['pared_x']
    ytop = P['s_ala_y0']
    ex, ez = P['s_eje_x'], P['s_eje_z']
    yfondo = P['pot_cara_y'] - P['pot_panel_t'] if con_pot else -h - P['piso']
    b = box(x0, x1, yfondo, ytop, P['caja_z0'], P['caja_z1'])
    # cavidad del servo
    D(b, box(P['sx0'] - h, P['sx1'] + h, -h, ytop + 5, P['sz0'] - h, P['sz1'] + h))
    # ranura para el prensacables del servo (sale 7 mm por el extremo del eje, y 2.5..7.5)
    D(b, box(6.4, 13.6, 1.5, ytop + 5, P['sz1'], P['caja_z1'] + 1))
    if con_pot:
        yc = P['pot_cara_y']
        # buje de giro del yugo (anillo alrededor de la tuerca del pot)
        U(b, D(cyl((ex, P['buje_y0'], ez), (ex, yfondo + 0.01, ez), P['buje_re']),
               cyl((ex, P['buje_y0'] - 1, ez), (ex, yfondo + 0.02, ez), P['buje_ri'])))
        # bolsillo del cuerpo del pot (se mete desde la cavidad, antes que el servo)
        D(b, cyl((ex, yc, ez), (ex, 0.5, ez), P['pot_r']))
        # terminales radiales (hacia -z) y canal de cables hacia la pared -x
        tl = P['pot_term_l']
        D(b, box(ex - 8.8, ex + 8.8, yc - 0.2, 0.5, ez - tl, ez))      # placa de terminales
        D(b, box(x0 - 1, 15.5, yc - 0.2, -3.0, ez - tl, ez - 11.0))
        # panel: buje M7 + pestana antirrotacion (a 90 deg de los terminales, lado pot_pin_lado*x)
        D(b, cyl((ex, yfondo - 1, ez), (ex, yc + 0.1, ez), P['pot_buje_d'] / 2))
        xp = ex + P['pot_pin_lado'] * P['pot_pin_r']
        D(b, cyl((xp, yfondo - 1, ez), (xp, yc + 0.1, ez), P['pot_pin_d'] / 2))
    # tornillos de las orejas (M3 autorroscante d2.5) + rebaje para ojales de goma
    for xo in (5.0, 15.0):
        for zo in (-43.5, 3.5):
            D(b, cyl((xo, ytop - 10, zo), (xo, ytop + 1, zo), 1.25))
            D(b, cyl((xo, ytop - 2, zo), (xo, ytop + 1, zo), 3.3))
    # patron inferior (cara z0) para el travesano / tornamesa: M3 autorroscante d2.7 prof. 9
    for (e, a) in P['patron']:
        D(b, cyl((ex + e, a, P['caja_z0'] - 1), (ex + e, a, P['caja_z0'] + 9), 1.35))
    # acceso para llave (tornillo central del servo de abajo) en el eje de giro de la base
    D(b, cyl((ex, P['a0'], P['caja_z0'] - 1), (ex, P['a0'], P['sz0'] + 1), 2.0))
    if not con_pot:
        # tornillos del piso (fijacion a la base) prof. 9
        for zo in (-45.0, 5.0):
            D(b, cyl((ex, yfondo - 1, zo), (ex, yfondo + 9, zo), 1.35))
    return b


def pieza_tapa():
    """Tapa de la caja del servo (como la 'Joint Box Lid' del E14). Marco S.
    Se apoya en el borde de la caja (y=s_ala_y0), aprisiona las orejas del servo con los mismos
    4 tornillos (M3x16 con cabeza embutida), encierra el cuerpo del servo que sobresale y
    deja un agujero para el acople (gira libre)."""
    h = P['holg']
    ex, ez = P['s_eje_x'], P['s_eje_z']
    x0, x1 = P['sx0'] - P['pared_x'], P['sx1'] + P['pared_x']
    y0, y1 = P['s_ala_y0'], P['tapa_y1']
    ysup = y0 + 14.0                    # cara superior del cuerpo del servo (14 sobre las orejas)
    b = box(x0, x1, y0, y1, P['caja_z0'], P['caja_z1'])
    # cuerpo del servo que sobresale del borde (hasta su cara superior)
    D(b, box(P['sx0'] - h, P['sx1'] + h, y0 - 1, ysup + h, P['sz0'] - h, P['sz1'] + h))
    # orejas + ojales (3.5 sobre la cara inferior de las orejas): la tapa apoya sobre los ojales
    D(b, box(P['sx0'] - h, P['sx1'] + h, y0 - 1, y0 + 3.5, P['sz0'] - 7.0 - h, P['sz1'] + 7.0 + h))
    # nervadura central de 1 mm en los extremos del cuerpo del servo (z -41.5 / +1.5)
    D(b, box(8.5, 11.5, y0 - 1, ysup + h, P['sz0'] - h - 1.5, P['sz1'] + h + 1.5))
    # agujero para el resalte del servo y el acople (r10, gira libre)
    D(b, cyl((ex, y0, ez), (ex, y1 + 1, ez), P['ac_r'] + 1.0))
    # tornillos de las orejas: pasantes d3.4 + cabeza embutida d6.2 desde 7 sobre las orejas
    for xo in (5.0, 15.0):
        for zo in (-43.5, 3.5):
            D(b, cyl((xo, y0 - 1, zo), (xo, y1 + 1, zo), 1.7))
            D(b, cyl((xo, y0 + 7.0, zo), (xo, y1 + 1, zo), 3.1))
    # salida del cable: sigue la ranura del prensacables de la caja
    D(b, box(6.4, 13.6, y0 - 1, y0 + 3.5, P['sz1'], P['caja_z1'] + 1))
    return b


def _mm(p):
    return (p.x * 10, p.y * 10, p.z * 10)


def _cerca(a, b, tol=0.05):
    return abs(a - b) < tol


def _aristas(body, rectas=(), circulos=()):
    """Aristas del cuerpo que cumplen alguna condicion.
    rectas: [(eje, {coord: valor})] -> recta paralela al eje 'x'/'y'/'z' con esas coordenadas fijas.
    circulos: [(radio, centro)] -> circulo/arco con ese radio y centro (mm)."""
    col = adsk.core.ObjectCollection.create()
    for e in body.edges:
        g = e.geometry
        if isinstance(g, adsk.core.Line3D):
            p, q = _mm(e.startVertex.geometry), _mm(e.endVertex.geometry)
            for eje, fijos in rectas:
                i = 'xyz'.index(eje)
                if all(_cerca(p[j], q[j]) for j in range(3) if j != i) and \
                        all(_cerca(p['xyz'.index(c)], v) for c, v in fijos.items()):
                    col.add(e)
                    break
        elif isinstance(g, (adsk.core.Circle3D, adsk.core.Arc3D)):
            c = _mm(g.center)
            for r, cc in circulos:
                if _cerca(g.radius * 10, r) and all(_cerca(c[j], cc[j]) for j in range(3)):
                    col.add(e)
                    break
    return col


def _empalme(comp, nombre, radio, aristas):
    if aristas.count == 0:
        raise RuntimeError('%s: no se encontraron aristas para %s' % (comp.name, nombre))
    fi = comp.features.filletFeatures.createInput()
    fi.edgeSetInputs.addConstantRadiusEdgeSet(aristas, adsk.core.ValueInput.createByString('%g mm' % radio), False)
    f = comp.features.filletFeatures.add(fi)
    f.name = nombre
    return f


def empalmes(comp):
    """Empalmes (features reales, editables) de las cajas con pot y la tapa, tal como los hizo el
    usuario a mano en Modulo_Articulacion: r2 en las aristas del fondo y del extremo z1, r1 en el
    extremo z0 y en el pie del buje. Se llama despues de add_body; marco S."""
    x0, x1 = P['sx0'] - P['pared_x'], P['sx1'] + P['pared_x']
    z0, z1 = P['caja_z0'], P['caja_z1']
    if comp.name == 'Caja_Servo_Pot':
        yb = P['pot_cara_y'] - P['pot_panel_t']
        b = comp.bRepBodies.item(0)
        _empalme(comp, 'Empalme_r2_fondo_z1', 2.0, _aristas(b, rectas=[
            ('y', {'x': x0, 'z': z1}), ('y', {'x': x1, 'z': z1}),
            ('x', {'y': yb, 'z': z1}), ('z', {'x': x0, 'y': yb}), ('z', {'x': x1, 'y': yb})]))
        _empalme(comp, 'Empalme_r1_pie_buje', 1.0, _aristas(
            comp.bRepBodies.item(0), circulos=[(P['buje_re'], (P['s_eje_x'], yb, P['s_eje_z']))]))
        _empalme(comp, 'Empalme_r1_z0', 1.0, _aristas(comp.bRepBodies.item(0), rectas=[
            ('y', {'x': x0, 'z': z0}), ('y', {'x': x1, 'z': z0}), ('x', {'y': yb, 'z': z0})]))
    elif comp.name == 'Tapa_Caja_Servo':
        _empalme(comp, 'Empalme_r2_z1', 2.0, _aristas(comp.bRepBodies.item(0), rectas=[
            ('y', {'x': x0, 'z': z1}), ('y', {'x': x1, 'z': z1})]))


def pieza_acople():
    """Acople (Servo Plate): disco sobre el estriado. Marco S."""
    ex, ez = P['s_eje_x'], P['s_eje_z']
    y0, y1 = P['ac_y0'], P['ac_y1']
    b = cyl((ex, y0, ez), (ex, y1, ez), P['ac_r'])
    D(b, cyl((ex, y0 - 1, ez), (ex, y1 + 1, ez), P['ac_estriado_d'] / 2))
    for k in range(4):
        t = math.radians(45 + 90 * k)
        x, z = ex + P['ac_pcd'] / 2 * math.cos(t), ez + P['ac_pcd'] / 2 * math.sin(t)
        D(b, cyl((x, y0 - 1, z), (x, y1 + 1, z), P['ac_tor_d'] / 2))
    return b


def pieza_yugo(L):
    """Yugo en U. Marco J (e, a, d): eje de la articulacion = a, por el origen.
    La cara exterior del travesano queda en d = L - 40 (base de la caja siguiente)."""
    R = P['yugo_r']
    dc = L - 40.0                       # cara exterior del travesano
    ys0, ys1 = P['ac_y1'], P['ac_y1'] + P['placa_servo_t']
    yp0, yp1 = P['pivote_y0'], P['pivote_y1']

    def placa(a0, a1):
        p = cyl((0, a0, 0), (0, a1, 0), R)
        return U(p, box(-R, R, a0, a1, 0, dc))

    b = placa(ys0, ys1)
    U(b, placa(yp0, yp1))
    U(b, box(-R, R, yp0, ys1, dc - P['travesano_t'], dc))
    # lado servo: M3 central (+cabeza) y 4 x M3 del acople
    D(b, cyl((0, ys0 - 1, 0), (0, ys1 + 1, 0), 1.7))
    D(b, cyl((0, ys1 - 3, 0), (0, ys1 + 1, 0), 3.25))
    for k in range(4):
        t = math.radians(45 + 90 * k)
        x, z = P['ac_pcd'] / 2 * math.cos(t), P['ac_pcd'] / 2 * math.sin(t)
        D(b, cyl((x, ys0 - 1, z), (x, ys1 + 1, z), P['ac_paso_d'] / 2))
        D(b, cyl((x, ys1 - P['ac_cab_h'], z), (x, ys1 + 1, z), P['ac_cab_d'] / 2))
    # lado potenciometro ("Potentiometer Arm" del E14):
    #  - agujero de giro sobre el buje de la caja (+0.2 de holgura)
    D(b, cyl((0, P['buje_y0'] - 0.3, 0), (0, yp1 + 1, 0), P['buje_re'] + 0.2))
    #  - cubo con abrazadera para el eje d6 del pot (ranura + M3 con tuerca atrapada)
    cy0, cr = P['cubo_y0'], P['cubo_r']
    U(b, cyl((0, cy0, 0), (0, yp0 + 0.01, 0), cr))
    U(b, box(-5, 5, cy0, yp0 + 0.01, -cr - 7, 0))
    D(b, cyl((0, cy0 - 1, 0), (0, yp1, 0), P['eje_pot_d'] / 2))
    D(b, box(-0.5, 0.5, cy0 - 1, yp0, -cr - 8, 0))
    ym = (cy0 + yp0) / 2
    D(b, cyl((-6, ym, -cr - 3), (6, ym, -cr - 3), 1.6))
    D(b, cyl((-6, ym, -cr - 3), (-3.2, ym, -cr - 3), 3.0))
    s_n = 5.7 / math.sqrt(3)
    for kk in range(3):
        t = math.radians(60 * kk + 30)
        D(b, obox((4.2, ym, -cr - 3), (1, 0, 0), (0, math.cos(t), math.sin(t)), 2.6, 5.7, s_n))
    # travesano: 4 x M3 pasantes con cabeza por dentro + pasacables
    for (e, a) in P['patron']:
        D(b, cyl((e, a, dc - P['travesano_t'] - 1), (e, a, dc + 1), 1.7))
        D(b, cyl((e, a, dc - P['travesano_t'] - 1), (e, a, dc - 3), 3.25))
    D(b, cyl((0, 30, dc - P['travesano_t'] - 1), (0, 30, dc + 1), 5.0))
    D(b, box(-5, 5, 24, 36, dc - P['travesano_t'] - 1, dc + 1))
    return b


def cono(z0, r0, z1, r1):
    return tb.createCylinderOrCone(P3(0, 0, z0), r0 / 10, P3(0, 0, z1), r1 / 10)


def rod_geo(zt):
    """Cotas del rodamiento de la cintura (marco mundo, eje z)."""
    rp = P['rod_rp']
    v = (P['bola_d'] / 2 + P['bola_holg']) * math.sqrt(2)   # vertice de la V desde el centro de bola
    h = zt - P['rod_dz']                                     # plano de las bolas
    lab = P['rod_labio']
    return dict(rp=rp, v=v, h=h, lab=lab, dzl=v - lab,       # dzl: semialtura de la ranura en el labio
                r_li=rp - lab, r_le=rp + lab,                # labios interior / exterior
                r_ext=rp + P['rod_fondo'] + P['rod_pared'])


def ranura_v(rp, h, lado):
    """Solido a restar para la ranura en V (90 deg, fondo plano) de una pista.
    lado=-1: pista interior (material en r < superficie); +1: pista exterior."""
    v, f = (P['bola_d'] / 2 + P['bola_holg']) * math.sqrt(2), P['rod_fondo']
    if lado < 0:
        rv, R = rp - v, rp + 6.0
        H = R - rv + 1.0
        g = cyl((0, 0, h - H), (0, 0, h + H), R)
        D(g, cyl((0, 0, h - H - 1), (0, 0, h + H + 1), rp - f))
        D(g, cono(h, rv, h + H + 1, rv + H + 1), cono(h, rv, h - H - 1, rv + H + 1))
    else:
        rv, R = rp + v, rp - 6.0
        H = rv - R + 1.0
        g = D(cyl((0, 0, h - H), (0, 0, h + H), rp + f), cyl((0, 0, h - H - 1), (0, 0, h + H + 1), R))
        Rb = rv + 2.0
        D(g, D(cyl((0, 0, h), (0, 0, h + H + 1), Rb), cono(h, rv, h + H + 1, rv - H - 1)))
        D(g, D(cyl((0, 0, h - H - 1), (0, 0, h), Rb), cono(h, rv, h - H - 1, rv - H - 1)))
    return g


def orejas_rod(z0, z1):
    """Orejas exteriores de los tornillos del anillo superior (a 0, 60, ... deg; ninguna en -Y)."""
    o = None
    for k in range(P['rod_torn_n']):
        a = math.radians(360.0 * k / P['rod_torn_n'])
        x, y = P['rod_torn_r'] * math.cos(a), P['rod_torn_r'] * math.sin(a)
        c = cyl((x, y, z0), (x, y, z1), P['rod_oreja_r'])
        o = c if o is None else U(o, c)
    return o


def agujeros_rod(z0, z1, rad):
    for k in range(P['rod_torn_n']):
        a = math.radians(360.0 * k / P['rod_torn_n'])
        x, y = P['rod_torn_r'] * math.cos(a), P['rod_torn_r'] * math.sin(a)
        yield cyl((x, y, z0), (x, y, z1), rad)


def j0_geo(zt):
    """Cotas del pot de la cintura (marco mundo). u = radial hacia la torre, v = tangencial."""
    m = P['j0_m']
    C = m * (P['j0_z_torna'] + P['j0_z_pot']) / 2 + P['j0_holg']
    th = math.radians(P['j0_ang'])
    u, v = (math.cos(th), math.sin(th), 0.0), (-math.sin(th), math.cos(th), 0.0)
    zp0 = zt + P['j0_gap']
    zp1 = zp0 + P['j0_t']
    dz = zp1 - P['pot_tip_z']                   # pot largo: la punta del eje queda al ras del pinon
    zc = dz + 2.5                                # cara de montaje del pot = cara inferior del panel
    return dict(C=C, th=th, u=u, v=v, cx=C * u[0], cy=C * u[1], zp0=zp0, zp1=zp1, dz=dz,
                z_cara=zc, z_panel=zc + P['pot_panel_t'], z_tuerca=dz + 7.0)


def _uv(j, du, dv, z):
    """Punto (du radial, dv tangencial, z) en el marco de la torre."""
    return (j['u'][0] * du + j['v'][0] * dv, j['u'][1] * du + j['v'][1] * dv, z)


def torre_pot_j0(zt):
    """Torre que sostiene el pot de la cintura (de una pieza con la base) + oreja de la placa."""
    j = j0_geo(zt)
    C, a, t = j['C'], P['torre_a'], P['base_t']
    u, v, z = j['u'], j['v'], (0, 0, 1)
    def ob(du0, du1, dv0, dv1, z0, z1):
        return obox(_uv(j, (du0 + du1) / 2, (dv0 + dv1) / 2, (z0 + z1) / 2), u, v,
                    du1 - du0, dv1 - dv0, z1 - z0)
    # oreja de la placa base (rectangulo + punta redonda)
    b = ob(P['base_lado'] / 2 - 15, C, -a - 6, a + 6, 0, t)
    U(b, cyl(_uv(j, C, 0, 0), _uv(j, C, 0, t), a + 6))
    # torre: bloque con bolsillo para el cuerpo del pot y ventana hacia afuera (terminales/cables)
    U(b, ob(C - a, C + a, -a, a, t - 0.01, j['z_panel']))
    zb0 = t + 2.0
    D(b, cyl(_uv(j, C, 0, zb0), _uv(j, C, 0, j['z_cara']), P['torre_bolsillo_r']))
    D(b, ob(C, C + a + 1, -P['torre_bolsillo_r'], P['torre_bolsillo_r'], zb0, j['z_cara']))
    # panel: buje del pot + pestana antirrotacion (pestana del pot = pot_pin_lado*v)
    D(b, cyl(_uv(j, C, 0, j['z_cara'] - 1), _uv(j, C, 0, j['z_panel'] + 1), P['pot_buje_d'] / 2))
    vp = P['pot_pin_lado'] * P['pot_pin_r']
    D(b, cyl(_uv(j, C, vp, j['z_cara'] - 1), _uv(j, C, vp, j['z_panel'] + 1),
             P['pot_pin_d'] / 2))
    return b


def pieza_calza_j0(zt):
    """Apoyo suelto bajo el cuerpo del pot J0 (marco mundo). Va del piso del bolsillo hasta
    calza_holg debajo del cuerpo (cuerpo d17 x 8.5 detras de la cara). Se mete por la ventana
    despues de apretar la tuerca; la lengua sobresale de la torre para empujarla / sacarla."""
    j = j0_geo(zt)
    C, a = j['C'], P['torre_a']
    z0 = P['base_t'] + 2.0                          # piso del bolsillo de la torre
    z1 = j['z_cara'] - 8.5 - P['calza_holg']        # fondo del cuerpo del pot - holgura
    b = D(cyl(_uv(j, C, 0, z0), _uv(j, C, 0, z1), P['calza_r']),
          cyl(_uv(j, C, 0, z0 - 1), _uv(j, C, 0, z1 + 1), P['calza_ri']))
    du0, du1 = C + P['calza_r'] - 1.0, C + a + P['calza_lengua']
    U(b, obox(_uv(j, (du0 + du1) / 2, 0, z0 + 2.5), j['u'], j['v'], du1 - du0, 8.0, 5.0))
    return b


def pieza_base(zt):
    """Placa base + carcasa cilindrica con la mitad inferior de la pista exterior + torre del pot J0.
    Marco mundo."""
    g = rod_geo(zt)
    t = P['base_t']
    l = P['base_lado'] / 2
    r = 8.0
    b = box(-l + r, l - r, -l, l, 0, t)
    U(b, box(-l, l, -l + r, l - r, 0, t))
    for sx in (-1, 1):
        for sy in (-1, 1):
            U(b, cyl((sx * (l - r), sy * (l - r), 0), (sx * (l - r), sy * (l - r), t), r))
    U(b, torre_pot_j0(zt))
    # carcasa (mitad inferior de la pista exterior) hasta el plano de las bolas + orejas
    U(b, D(cyl((0, 0, t - 0.01), (0, 0, g['h']), g['r_ext']), cyl((0, 0, t - 1), (0, 0, g['h'] + 1), g['r_le'])))
    U(b, orejas_rod(t - 0.01, g['h']))
    D(b, ranura_v(g['rp'], g['h'], +1))
    D(b, *agujeros_rod(g['h'] - 12, g['h'] + 1, 1.25))      # M3 autorroscante prof. 12
    # tornillos al carro (patron cuadrado) y de la caja
    q = P['base_patron'] / 2
    for sx in (-1, 1):
        for sy in (-1, 1):
            D(b, cyl((sx * q, sy * q, -1), (sx * q, sy * q, t + 1), 1.7))
    for Y in (35.0, -15.0):
        D(b, cyl((0, Y, -1), (0, Y, t + 1), 1.7))
        D(b, cyl((0, Y, -1), (0, Y, 3.0), 3.25))
    # salida de cables: tunel bajo la pista por -Y
    D(b, box(-7, 7, -g['r_ext'] - 5, -g['r_le'] + 2, t, t + 12))
    return b


def pieza_anillo_rod(zt):
    """Mitad superior de la pista exterior (se atornilla despues de cargar las bolas)."""
    g = rod_geo(zt)
    z0, z1 = g['h'], g['h'] + P['rod_sup_t']
    b = D(cyl((0, 0, z0), (0, 0, z1), g['r_ext']), cyl((0, 0, z0 - 1), (0, 0, z1 + 1), g['r_le']))
    U(b, orejas_rod(z0, z1))
    D(b, ranura_v(g['rp'], g['h'], +1))
    D(b, *agujeros_rod(z0 - 1, z1 + 1, 1.7))
    return b


def bolas(zt):
    g = rod_geo(zt)
    out = []
    for k in range(P['rod_n']):
        a = 2 * math.pi * k / P['rod_n']
        out.append(tb.createSphere(P3(g['rp'] * math.cos(a), g['rp'] * math.sin(a), g['h']), P['bola_d'] / 20))
    return out


def pieza_tornamesa(zt):
    g = rod_geo(zt)
    t = P['torna_t']
    b = cyl((0, 0, zt), (0, 0, zt + t), P['torna_r'])
    # falda = pista interior del rodamiento (una pieza)
    zf = g['h'] - g['dzl'] - P['falda_bajo']
    U(b, D(cyl((0, 0, zf), (0, 0, zt + 0.01), g['r_li']), cyl((0, 0, zf - 1), (0, 0, zt + 0.02), P['falda_ri'])))
    D(b, ranura_v(g['rp'], g['h'], -1))
    # acople J1 (centro): M3 + 4 M3 con cabeza por arriba
    D(b, cyl((0, 0, zt - 1), (0, 0, zt + t + 1), 1.7))
    D(b, cyl((0, 0, zt + t - 3), (0, 0, zt + t + 1), 3.25))
    for k in range(4):
        a = math.radians(45 + 90 * k)
        x, y = P['ac_pcd'] / 2 * math.cos(a), P['ac_pcd'] / 2 * math.sin(a)
        D(b, cyl((x, y, zt - 1), (x, y, zt + t + 1), P['ac_paso_d'] / 2))
        D(b, cyl((x, y, zt + t - P['ac_cab_h']), (x, y, zt + t + 1), P['ac_cab_d'] / 2))
    # caja J2: M3 con cabeza por abajo  (e -> X, a -> Y = a - a0)
    for (e, a) in P['patron']:
        Y = a - P['a0']
        D(b, cyl((e, Y, zt - 1), (e, Y, zt + t + 1), 1.7))
        D(b, cyl((e, Y, zt - 1), (e, Y, zt + 3), 3.25))
    return b


# ------------------------------------------------------------------------- garra (u,v,w)
GA = (-P['c_engr'] / 2, 20.0)       # eje engranaje A (servo MG90S)
GB = (P['c_engr'] / 2, 20.0)        # eje engranaje B (libre, tornillo M3)


def pieza_garra_base():
    pt = P['palma_t']
    b = box(-35, 22, 0, 33, 0, pt)                       # palma (plano u-v, espesor w)
    U(b, box(-35, 22, 0, 8, -24, 20))                    # brida de montaje (normal v)
    U(b, box(16, 20, 8, 30, -10, 0.01))                  # nervios bajo la palma
    U(b, box(-35, -32, 8, 30, -10, 0.01))
    for u in (-29.2, -1.4):                              # postes para las orejas del MG90S
        U(b, cyl((u, 20, -4.3), (u, 20, 0.01), 2.2))
        D(b, cyl((u, 20, -5), (u, 20, 3), 0.9))
    D(b, cyl((GA[0], GA[1], -1), (GA[0], GA[1], pt + 1), 6.25))   # paso del estriado/hub
    D(b, cyl((GB[0], GB[1], -11), (GB[0], GB[1], pt + 1), 1.35))  # tornillo del engranaje B
    # tornillos al travesano del yugo (w = a0 - a)
    for (e, a) in P['patron']:
        w = P['a0'] - a
        D(b, cyl((e, -1, w), (e, 8, w), 1.35))
    return b


def gear_points(cx, cy, rot, m=None, z=None, n=6):
    m = m or P['m_engr']
    z = z or P['z_engr']
    al = math.radians(20)
    r = m * z / 2
    rb, ra, rf = r * math.cos(al), r + m, r - 1.25 * m
    inv = lambda x: math.tan(x) - x
    psi = math.pi / (2 * z) + inv(al)
    pts = []
    for k in range(z):
        th = rot + 2 * math.pi * k / z
        pts.append((rf, th - psi))
        for i in range(n + 1):
            rho = rb + (ra - rb) * i / n
            pts.append((rho, th - (psi - inv(math.acos(min(1.0, rb / rho))))))
        for i in range(n, -1, -1):
            rho = rb + (ra - rb) * i / n
            pts.append((rho, th + (psi - inv(math.acos(min(1.0, rb / rho))))))
        pts.append((rf, th + psi))
        pts.append((rf, th + math.pi / z))
    return [(cx + p[0] * math.cos(p[1]), cy + p[0] * math.sin(p[1])) for p in pts]


def dedo_tb(sgn):
    """Dedo (sin engranaje) como TBRep; sgn=-1 dedo A (izq), +1 dedo B (der)."""
    cx, cy = (GA if sgn < 0 else GB)
    w0, w1 = P['dedo_w0'], P['dedo_w1']
    wm = (w0 + w1) / 2
    tip = (sgn * 6.0, 75.0)
    st = (cx, 26.0)
    dx, dy = tip[0] - st[0], tip[1] - st[1]
    L = math.hypot(dx, dy)
    b = obox(((st[0] + tip[0]) / 2, (st[1] + tip[1]) / 2, wm), (dx / L, dy / L, 0), (0, 0, 1), L, w1 - w0, 8)
    U(b, cyl((tip[0], tip[1], w0), (tip[0], tip[1], w1), 4.0))
    U(b, cyl((cx, cy, w0 + 5), (cx, cy, w1), 7.0))                     # tapa del cubo
    pad = box(sgn * 3.5, sgn * 1.0, 52, 77, w0, w1)                       # almohadilla de agarre
    U(b, pad)
    for k in range(5):                                                    # estrias
        D(b, box(sgn * 1.6, sgn * 0.6, 55 + 4 * k, 56.2 + 4 * k, w0 - 1, w1 + 1))
    if sgn < 0:   # A: cubo al estriado del MG90S
        U(b, cyl((cx, cy, 1.0), (cx, cy, w0 + 0.01), 5.5))
    else:         # B: arandela integrada
        U(b, cyl((cx, cy, 4.1), (cx, cy, w0 + 0.01), 4.5))
    return b


def dedo_huecos(sgn):
    cx, cy = (GA if sgn < 0 else GB)
    w0, w1 = P['dedo_w0'], P['dedo_w1']
    if sgn < 0:
        h = cyl((cx, cy, 0), (cx, cy, 5.9), 2.35)          # estriado MG90S d4.7
        U(h, cyl((cx, cy, 0), (cx, cy, w1 + 1), 1.2))
        U(h, cyl((cx, cy, w1 - 2), (cx, cy, w1 + 1), 2.3))
    else:
        h = cyl((cx, cy, 0), (cx, cy, w1 + 1), 1.7)
        U(h, cyl((cx, cy, w1 - 2.5), (cx, cy, w1 + 1), 3.0))
    return h


def construir_dedo(comp, sgn, nombre):
    cx, cy = (GA if sgn < 0 else GB)
    rot = 0.0 if sgn < 0 else math.radians(180.0 / P['z_engr'])
    pts = gear_points(cx, cy, rot)
    pl_in = comp.constructionPlanes.createInput()
    pl_in.setByOffset(comp.xYConstructionPlane, adsk.core.ValueInput.createByReal(P['dedo_w0'] / 10))
    pl = comp.constructionPlanes.add(pl_in)
    sk = comp.sketches.add(pl)
    sk.isComputeDeferred = True
    lines = sk.sketchCurves.sketchLines
    q = [adsk.core.Point3D.create(x / 10, y / 10, 0) for (x, y) in pts]
    ln = lines.addByTwoPoints(q[0], q[1])
    first = ln.startSketchPoint
    prev = ln.endSketchPoint
    for p in q[2:]:
        prev = lines.addByTwoPoints(prev, p).endSketchPoint
    lines.addByTwoPoints(prev, first)
    sk.isComputeDeferred = False
    ext = comp.features.extrudeFeatures
    ei = ext.createInput(sk.profiles.item(0), adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
    ei.setDistanceExtent(False, adsk.core.ValueInput.createByReal(0.5))
    eng = ext.add(ei).bodies.item(0)
    eng.name = nombre
    dedo = add_body(comp, dedo_tb(sgn), 'tmp_dedo')
    tools = adsk.core.ObjectCollection.create()
    tools.add(dedo)
    ci = comp.features.combineFeatures.createInput(eng, tools)
    ci.operation = adsk.fusion.FeatureOperations.JoinFeatureOperation
    comp.features.combineFeatures.add(ci)
    hue = add_body(comp, dedo_huecos(sgn), 'tmp_huecos')
    tools = adsk.core.ObjectCollection.create()
    tools.add(hue)
    ci = comp.features.combineFeatures.createInput(eng, tools)
    ci.operation = adsk.fusion.FeatureOperations.CutFeatureOperation
    comp.features.combineFeatures.add(ci)
    return eng


def _boceto_engranaje(comp, z_mm, pts, r_circulo=None, centro=(0.0, 0.0)):
    """Boceto en el plano z=z_mm del componente con el perfil del engranaje (y un circulo opcional)."""
    pl_in = comp.constructionPlanes.createInput()
    pl_in.setByOffset(comp.xYConstructionPlane, adsk.core.ValueInput.createByReal(z_mm / 10))
    sk = comp.sketches.add(comp.constructionPlanes.add(pl_in))
    sk.isComputeDeferred = True
    lines = sk.sketchCurves.sketchLines
    q = [adsk.core.Point3D.create(x / 10, y / 10, 0) for (x, y) in pts]
    ln = lines.addByTwoPoints(q[0], q[1])
    first, prev = ln.startSketchPoint, ln.endSketchPoint
    for p in q[2:]:
        prev = lines.addByTwoPoints(prev, p).endSketchPoint
    lines.addByTwoPoints(prev, first)
    if r_circulo:
        sk.sketchCurves.sketchCircles.addByCenterRadius(
            adsk.core.Point3D.create(centro[0] / 10, centro[1] / 10, 0), r_circulo / 10)
    sk.isComputeDeferred = False
    return sk


def dentar_tornamesa(comp, zt):
    """Talla los dientes (m, z=j0_z_torna) en el borde del disco de la tornamesa (z = zt..zt+torna_t);
    la falda (debajo de zt) no se toca. Un diente apunta a la torre del pot J0."""
    j = j0_geo(zt)
    pts = gear_points(0.0, 0.0, j['th'], P['j0_m'], P['j0_z_torna'], n=4)
    sk = _boceto_engranaje(comp, zt, pts, r_circulo=P['torna_r'] + 1.0)
    sk.name = 'perfil_dientes_tornamesa'
    prof = min(sk.profiles, key=lambda p: p.areaProperties().area)     # anillo entre circulo y dientes
    ext = comp.features.extrudeFeatures
    ei = ext.createInput(prof, adsk.fusion.FeatureOperations.CutFeatureOperation)
    ei.setDistanceExtent(False, adsk.core.ValueInput.createByReal((P['torna_t'] + 1) / 10))
    ei.participantBodies = [comp.bRepBodies.item(0)]
    f = ext.add(ei)
    f.name = 'Dientes_z%d' % P['j0_z_torna']
    return f


def construir_engranaje_pot(comp, zt):
    """Pinon del pot J0 (z=j0_z_pot) con cubo hacia abajo que entra a presion en el eje moleteado."""
    j = j0_geo(zt)
    cx, cy = j['cx'], j['cy']
    # diente del pinon desfasado medio paso respecto al hueco que mira al eje de la tornamesa
    rot = j['th'] + math.pi + math.pi / P['j0_z_pot']
    sk = _boceto_engranaje(comp, j['zp0'], gear_points(cx, cy, rot, P['j0_m'], P['j0_z_pot'], n=5))
    sk.name = 'perfil_pinon'
    ext = comp.features.extrudeFeatures
    ei = ext.createInput(sk.profiles.item(0), adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
    ei.setDistanceExtent(False, adsk.core.ValueInput.createByReal(P['j0_t'] / 10))
    eng = ext.add(ei).bodies.item(0)
    eng.name = 'Engranaje_Pot_J0'
    zc0 = j['dz'] + P['pot_buje_fin_z'] + 0.5    # el cubo baja hasta 0.5 mm sobre el fin del buje roscado
    for op, body in ((adsk.fusion.FeatureOperations.JoinFeatureOperation,
                      cyl((cx, cy, zc0), (cx, cy, j['zp0'] + 0.01), P['j0_cubo_r'])),
                     (adsk.fusion.FeatureOperations.CutFeatureOperation,
                      cyl((cx, cy, zc0 - 1), (cx, cy, j['zp1'] + 1), P['j0_eje_d'] / 2))):
        tmp = add_body(comp, body, 'tmp')
        tools = adsk.core.ObjectCollection.create()
        tools.add(tmp)
        ci = comp.features.combineFeatures.createInput(eng, tools)
        ci.operation = op
        comp.features.combineFeatures.add(ci)
    return eng


def pieza_mg90s():
    b = box(-26.7, -3.9, 13.9, 26.1, -22.7, 0)
    U(b, D(box(-31.4, 0.8, 13.9, 26.1, -6.8, -4.3),
           cyl((-29.2, 20, -8), (-29.2, 20, 0), 1.0), cyl((-1.4, 20, -8), (-1.4, 20, 0), 1.0)))
    U(b, cyl((GA[0], GA[1], -0.01), (GA[0], GA[1], 1.0), 5.9))
    U(b, cyl((GA[0], GA[1], 0.99), (GA[0], GA[1], 5.7), 2.35))
    return b


# ============================================================================ ENSAMBLE
ESLABONES = ('L0_Base', 'L1_Torreta', 'L2_Brazo', 'L3_Antebrazo', 'L4_Muneca_Garra')


def build(salida=True):
    """Todas las piezas son ocurrencias en la raiz; cada eslabon es un grupo rigido y las
    articulaciones son juntas de revolucion 'as-built' entre piezas de eslabones vecinos."""
    app = adsk.core.Application.get()
    app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
    des = adsk.fusion.Design.cast(app.activeProduct)
    des.designType = adsk.fusion.DesignTypes.ParametricDesignType
    root = des.rootComponent
    occs = root.occurrences

    zb = P['base_t'] + P['holg'] + P['piso']           # cota del plano y=0 del servo J1
    L = [[] for _ in ESLABONES]                        # ocurrencias de cada eslabon
    pieza = {}                                         # nombre -> primera ocurrencia

    def nueva_pieza(k, nombre, body, m):
        o = occs.addNewComponent(m)
        o.component.name = nombre
        add_body(o.component, body, nombre)
        empalmes(o.component)
        L[k].append(o)
        pieza.setdefault(nombre, o)
        return o

    def copia(k, comp, m):
        o = occs.addExistingComponent(comp, m)
        L[k].append(o)
        return o

    # servo importado (se reubica copiandolo y borrando la ocurrencia original)
    im = app.importManager
    opt = im.createFusionArchiveImportOptions(os.path.normpath(SERVO_F3D))
    servo_comp = im.importToTarget2(opt, root).item(0).component
    servo_comp.name = 'Servo_1p8Nm'
    subir_servo(servo_comp)
    imp = [o for o in occs if o.component == servo_comp]
    # potenciometro importado de Potencimetro_1.f3d (un componente con todo su contenido)
    pot_occ = occs.addNewComponent(adsk.core.Matrix3D.create())
    pot_comp = pot_occ.component
    pot_comp.name = 'Potenciometro'
    im.importToTarget2(im.createFusionArchiveImportOptions(os.path.normpath(POT_F3D)), pot_comp)
    imp.append(pot_occ)
    # el modelo trae la tuerca y la arandela apoyadas en la cara: se corren el espesor del panel
    for o in pot_comp.allOccurrences:
        if o.component.name.startswith('Fusion008') and o.component.bRepBodies.count:
            col = adsk.core.ObjectCollection.create()
            for b in o.component.bRepBodies:
                col.add(b)
            mv = adsk.core.Matrix3D.create()
            mv.translation = V3(0, 0, P['pot_panel_t'] / 10.0)
            mi = o.component.features.moveFeatures.createInput2(col)
            mi.defineAsFreeMove(mv)
            o.component.features.moveFeatures.add(mi)

    # transformaciones (posicion HOME: brazo vertical)
    ex, ez = P['s_eje_x'], P['s_eje_z']
    T_base = mat_cs((-ex, ez, zb), (1, 0, 0), (0, 0, 1), (0, -1, 0))   # S -> mundo (servo J1)
    zt = zb + P['ac_y1']                               # cara sup. del acople J1 = cara inf. tornamesa
    Z2 = zt + P['torna_t'] + 40.0
    Z = {2: Z2, 3: Z2 + P['L1'], 4: Z2 + P['L1'] + P['L2']}
    Zg = Z[4] + P['L3']

    def T_mod(k):   # S -> mundo, modulo de pitch k
        return mat_trans(-ex, -P['a0'], -ez + Z[k])

    def T_J(k):     # J -> mundo
        return mat_trans(0, -P['a0'], Z[k])

    T_G = mat_cs((0, 0, Zg), (1, 0, 0), (0, 0, 1), (0, -1, 0))         # garra (u,v,w) -> mundo
    I = adsk.core.Matrix3D.create()

    # pot -> marco S: eje +z -> -y, terminales -y -> -z, pestana +x -> +x;
    # cara de montaje (x=0, y=8.55, z=2.5) -> (ex, pot_cara_y, ez)
    yc = P['pot_cara_y']
    T_pot_S = mat_cs((ex, yc + 2.5, ez - 8.55), (1, 0, 0), (0, 0, 1), (0, -1, 0))

    def T_pot(k):
        m = T_pot_S.copy()
        m.transformBy(T_mod(k))
        return m

    # pot J0 (largo) en la torre: eje +z (hacia el pinon), terminales hacia afuera (+u), pestana +v
    jg = j0_geo(zt)
    T_pot_J0 = mat_cs((jg['cx'] + 8.55 * jg['u'][0], jg['cy'] + 8.55 * jg['u'][1], jg['dz']),
                      jg['v'], tuple(-c for c in jg['u']), (0, 0, 1))
    copia(0, pot_comp, T_pot_J0)

    copia(0, servo_comp, T_base)
    nueva_pieza(0, 'Caja_Servo_Base', pieza_caja(con_pot=False), T_base)
    tapa_comp = nueva_pieza(0, 'Tapa_Caja_Servo', pieza_tapa(), T_base).component
    caja_comp = nueva_pieza(1, 'Caja_Servo_Pot', pieza_caja(con_pot=True), T_mod(2)).component
    copia(1, pot_comp, T_pot(2))
    for o in imp:
        o.deleteMe()
    nueva_pieza(0, 'Base_Carcasa', pieza_base(zt), I)
    nueva_pieza(0, 'Calza_Pot_J0', pieza_calza_j0(zt), I)
    nueva_pieza(0, 'Anillo_Rodamiento_Sup', pieza_anillo_rod(zt), I)
    ob = occs.addNewComponent(I)
    ob.component.name = 'Bolas_%gmm' % P['bola_d']
    for i, s in enumerate(bolas(zt)):
        add_body(ob.component, s, 'Bola_%02d' % i)
    L[0].append(ob)

    ac_comp = nueva_pieza(1, 'Acople', pieza_acople(), T_base).component
    dentar_tornamesa(nueva_pieza(1, 'Tornamesa', pieza_tornamesa(zt), I).component, zt)
    o_pin = occs.addNewComponent(I)                    # pinon del pot J0 (gira solo, con motion link)
    o_pin.component.name = 'Engranaje_Pot_J0'
    construir_engranaje_pot(o_pin.component, zt)
    caja = {2: pieza['Caja_Servo_Pot']}
    copia(1, servo_comp, T_mod(2))
    copia(1, tapa_comp, T_mod(2))

    yugo = {}
    for (k, Lk, nom) in ((2, P['L1'], 'Yugo_L1_110'), (3, P['L2'], 'Yugo_L2_100'),
                         (4, P['L3'] + 40.0, 'Yugo_L3_60')):
        yugo[k] = nueva_pieza(k, nom, pieza_yugo(Lk), T_J(k))
        copia(k, ac_comp, T_mod(k))
        if k < 4:
            caja[k + 1] = copia(k, caja_comp, T_mod(k + 1))
            copia(k, servo_comp, T_mod(k + 1))
            copia(k, pot_comp, T_pot(k + 1))
            copia(k, tapa_comp, T_mod(k + 1))

    gb = nueva_pieza(4, 'Garra_Base', pieza_garra_base(), T_G)
    nueva_pieza(4, 'MG90S', pieza_mg90s(), T_G)
    dedos = []
    for sgn, nom in ((-1, 'Garra_Dedo_A_motor'), (1, 'Garra_Dedo_B_libre')):
        o = occs.addNewComponent(T_G)
        o.component.name = nom
        construir_dedo(o.component, sgn, nom)
        dedos.append(o)

    # ---------------------------------------------------------------- juntas
    if des.snapshots.hasPendingSnapshot:
        des.snapshots.add()
    for o in L[0]:
        o.isGrounded = True
    for k in range(1, 5):
        col = adsk.core.ObjectCollection.create()
        for o in L[k]:
            col.add(o)
        rg = root.rigidGroups.add(col, True)
        rg.name = 'RG_' + ESLABONES[k]

    sk = root.sketches.add(root.xYConstructionPlane)
    sk.name = 'ejes_articulaciones'
    pts = sk.sketchPoints

    def revoluta(o1, o2, p, eje, nombre):
        sp = pts.add(P3(*p))
        g = adsk.fusion.JointGeometry.createByPoint(sp)
        ji = root.asBuiltJoints.createInput(o1, o2, g)
        ji.setAsRevoluteJointMotion(eje)
        j = root.asBuiltJoints.add(ji)
        j.name = nombre
        return j

    JD = adsk.fusion.JointDirections
    j1 = revoluta(pieza['Tornamesa'], pieza['Base_Carcasa'], (0, 0, zt), JD.ZAxisJointDirection, 'J1_cintura')
    j2 = revoluta(yugo[2], caja[2], (0, 0, Z[2]), JD.YAxisJointDirection, 'J2_hombro')
    j3 = revoluta(yugo[3], caja[3], (0, 0, Z[3]), JD.YAxisJointDirection, 'J3_codo')
    j4 = revoluta(yugo[4], caja[4], (0, 0, Z[4]), JD.YAxisJointDirection, 'J4_muneca')
    # limites verificados con analisis de interferencias: J2 choca con la tornamesa a 120 deg y,
    # con J1 apuntando a la torre del pot J0 (J1 ~ -10..70 deg), con el pinon a partir de ~103 deg
    for j, lim in ((j2, 100), (j3, 135), (j4, 135)):
        lm = j.jointMotion.rotationLimits
        lm.isMinimumValueEnabled = True
        lm.minimumValue = -math.radians(lim)
        lm.isMaximumValueEnabled = True
        lm.maximumValue = math.radians(lim)
    # pinon del pot J0: gira sobre la torre y queda enlazado a la cintura (relacion z_torna/z_pot)
    jP = revoluta(o_pin, pieza['Base_Carcasa'], (jg['cx'], jg['cy'], jg['zp0']), JD.ZAxisJointDirection,
                  'J0_pot_engranaje')
    mli = root.motionLinks.createInput(j1, jP)
    mli.valueOne = adsk.core.ValueInput.createByString('%d deg' % P['j0_z_pot'])
    mli.valueTwo = adsk.core.ValueInput.createByString('%d deg' % P['j0_z_torna'])
    mli.isReversed = True
    root.motionLinks.add(mli).name = 'Engranaje_J0'
    jA = revoluta(dedos[0], gb, (GA[0], 0, Zg + GA[1]), JD.YAxisJointDirection, 'Garra_A')
    jB = revoluta(dedos[1], gb, (GB[0], 0, Zg + GB[1]), JD.YAxisJointDirection, 'Garra_B')
    for j, lo, hi in ((jA, -40, 40), (jB, -40, 40)):
        lm = j.jointMotion.rotationLimits
        lm.isMinimumValueEnabled = True
        lm.minimumValue = math.radians(lo)
        lm.isMaximumValueEnabled = True
        lm.maximumValue = math.radians(hi)

    sk.isLightBulbOn = False
    L[4] += dedos
    colorear(des, app)
    info = dict(zt=zt, Z=Z, Zg=Zg)
    info['masas'] = masas_y_pares(L, Z, Zg)
    # pose de demostracion (pinza hacia abajo, delante del robot)
    for j, a in ((j1, 30), (j2, 40), (j3, 70), (j4, 70)):
        j.jointMotion.rotationValue = math.radians(a)
    if salida:
        exportar(des, app)
    return des, (j1, j2, j3, j4, jA, jB), info


COLORES = {   # pieza -> (nombre ES, nombre EN) de la biblioteca de aspectos
    'Base_Carcasa': ('Plástico - Brillante (gris)', 'Plastic - Glossy (Grey)'),
    'Tornamesa': ('Plástico - Brillante (gris)', 'Plastic - Glossy (Grey)'),
    'Anillo_Rodamiento_Sup': ('Plástico - Brillante (rojo)', 'Plastic - Glossy (Red)'),
    'Bolas_6mm': ('Acero - Satinado', 'Steel - Satin'),
    'Caja_Servo_Base': ('Plástico - Brillante (azul)', 'Plastic - Glossy (Blue)'),
    'Caja_Servo_Pot': ('Plástico - Brillante (azul)', 'Plastic - Glossy (Blue)'),
    'Tapa_Caja_Servo': ('Plástico - Brillante translúcido (azul)', 'Plastic - Translucent Glossy (Blue)'),
    'Yugo_L1_110': ('Plástico - Brillante (amarillo)', 'Plastic - Glossy (Yellow)'),
    'Yugo_L2_100': ('Plástico - Brillante (amarillo)', 'Plastic - Glossy (Yellow)'),
    'Yugo_L3_60': ('Plástico - Brillante (amarillo)', 'Plastic - Glossy (Yellow)'),
    'Acople': ('Plástico - Brillante (rojo)', 'Plastic - Glossy (Red)'),
    'Garra_Base': ('Plástico - Brillante (verde)', 'Plastic - Glossy (Green)'),
    'Garra_Dedo_A_motor': ('Plástico - Brillante (blanco)', 'Plastic - Glossy (White)'),
    'Garra_Dedo_B_libre': ('Plástico - Brillante (blanco)', 'Plastic - Glossy (White)'),
    'MG90S': ('Plástico - Brillante (azul)', 'Plastic - Glossy (Blue)'),
    'Engranaje_Pot_J0': ('Plástico - Brillante (blanco)', 'Plastic - Glossy (White)'),
    'Calza_Pot_J0': ('Plástico - Brillante (blanco)', 'Plastic - Glossy (White)'),
}


def colorear(des, app):
    def buscar(nombres):
        for lib in app.materialLibraries:
            for n in nombres:
                a = lib.appearances.itemByName(n)
                if a:
                    return a
        return None
    for comp in des.allComponents:
        if comp.name in COLORES:
            a = buscar(COLORES[comp.name])
            if a is None:
                continue
            a = des.appearances.itemByName(a.name) or des.appearances.addByCopy(a, a.name)
            for b in comp.bRepBodies:
                b.appearance = a


def masas_y_pares(L, Z, Zg):
    """Masa de cada pieza (PLA con relleno efectivo, servos con masa de catalogo) y
    par estatico en J2..J4 con el brazo horizontal estirado y la carga en la punta."""
    g = 9.81
    filas = []
    for li in range(1, 5):
        for o in L[li]:
            n = o.component.name
            pp = o.physicalProperties
            vol = pp.volume                          # cm3
            if n.startswith('Servo'):
                m = P['masa_servo']
            elif n == 'MG90S':
                m = P['masa_mg90s']
            elif n.startswith('Potenciometro'):
                m = P['masa_pot']
            else:
                m = vol * P['densidad_pla'] * P['relleno_ef']
            com = pp.centerOfMass
            filas.append((li, n, round(m, 1), round(com.z * 10, 1)))
    carga_z = Zg + 65.0
    pares = {}
    for k in (2, 3, 4):
        t = sum(m / 1000 * (zc - Z[k]) / 1000 for (li, n, m, zc) in filas if li >= k)
        t += P['carga_g'] / 1000 * (carga_z - Z[k]) / 1000
        pares['J%d' % k] = round(g * t, 3)
    return dict(filas=filas, pares_Nm=pares, carga_z=carga_z)


IMPRIMIR = ('Base_Carcasa', 'Anillo_Rodamiento_Sup', 'Tornamesa','Caja_Servo_Base', 'Caja_Servo_Pot', 'Tapa_Caja_Servo', 'Acople',
            'Yugo_L1_110', 'Yugo_L2_100', 'Yugo_L3_60', 'Garra_Base',
            'Garra_Dedo_A_motor', 'Garra_Dedo_B_libre', 'Engranaje_Pot_J0', 'Calza_Pot_J0')


def exportar(des, app):
    em = des.exportManager
    out = os.path.join(AQUI, 'STL_impresion')
    os.makedirs(out, exist_ok=True)
    hechos = set()
    for comp in des.allComponents:
        n = comp.name
        if n in hechos or n not in IMPRIMIR:
            continue
        hechos.add(n)
        for b in comp.bRepBodies:
            if not b.isVisible or b.name.startswith('tmp_'):
                continue
            o = em.createSTLExportOptions(b, os.path.join(out, n + '.stl'))
            o.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementHigh
            em.execute(o)
    em.execute(em.createFusionArchiveExportOptions(os.path.join(AQUI, 'Brazo_4GDL_acople_directo.f3d'), des.rootComponent))
    em.execute(em.createSTEPExportOptions(os.path.join(AQUI, 'Brazo_4GDL_acople_directo.step'), des.rootComponent))


def probeta_rodamiento(rp=22.0, salida=True):
    """Probeta rapida del rodamiento (mismo perfil de pista, circulo de bolas mas chico) para
    probar holgura de la V y la carga de bolas antes de imprimir la base. Documento nuevo."""
    viejo = {k: P[k] for k in ('rod_rp', 'rod_torn_r', 'rod_torn_n', 'rod_oreja_r')}
    P.update(rod_rp=rp, rod_torn_r=rp + P['rod_fondo'] + P['rod_pared'] + 3.5, rod_torn_n=3, rod_oreja_r=4.0)
    try:
        app = adsk.core.Application.get()
        app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
        des = adsk.fusion.Design.cast(app.activeProduct)
        root = des.rootComponent
        piso = 2.0
        h = 9.0
        g = rod_geo(h + P['rod_dz'])
        # interior (gira): anillo con la ranura y un cuello para agarrarlo
        zi0 = h - g['dzl'] - P['falda_bajo']
        bi = D(cyl((0, 0, zi0), (0, 0, h + g['dzl'] + 8), g['r_li']), cyl((0, 0, zi0 - 1), (0, 0, h + 20), rp - P['rod_fondo'] - 2.5))
        D(bi, ranura_v(rp, h, -1))
        # exterior inferior (con piso) y superior
        be = D(cyl((0, 0, 0), (0, 0, h), g['r_ext']), cyl((0, 0, piso), (0, 0, h + 1), g['r_le']))
        U(be, orejas_rod(0, h))
        D(be, ranura_v(rp, h, +1))
        D(be, *agujeros_rod(h - 7, h + 1, 1.25))
        bs = D(cyl((0, 0, h), (0, 0, h + P['rod_sup_t']), g['r_ext']), cyl((0, 0, h - 1), (0, 0, h + 9), g['r_le']))
        U(bs, orejas_rod(h, h + P['rod_sup_t']))
        D(bs, ranura_v(rp, h, +1))
        D(bs, *agujeros_rod(h - 1, h + 9, 1.7))
        n = int(2 * math.pi * rp / P['bola_d']) - 1
        res = dict(n_bolas=n)
        cuerpos = []
        for nom, b in (('Probeta_Interior', bi), ('Probeta_Ext_Inf', be), ('Probeta_Ext_Sup', bs)):
            o = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
            o.component.name = nom
            cuerpos.append(add_body(o.component, b, nom))
        if salida:
            em = des.exportManager
            out = os.path.join(AQUI, 'STL_impresion')
            for b in cuerpos:
                o = em.createSTLExportOptions(b, os.path.join(out, b.name + '.stl'))
                o.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementHigh
                em.execute(o)
        return des, res
    finally:
        P.update(viejo)


def run(_context):
    des, js, info = build()
    print(info)
