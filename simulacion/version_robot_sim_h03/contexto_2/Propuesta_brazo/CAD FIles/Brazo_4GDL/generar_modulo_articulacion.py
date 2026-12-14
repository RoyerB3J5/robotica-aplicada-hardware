# -*- coding: utf-8 -*-
"""
Modulo de articulacion J2..J4 SUELTO (para editar a mano sin el brazo completo).

Crea un documento NUEVO de Fusion con, cada una en su propio componente:
    Caja_Servo_Pot   (fija / grounded)
    Tapa_Caja_Servo
    Acople
    Servo_1p8Nm      (importado de Servo.f3d)
    Potenciometro    (importado de Potencimetro_1.f3d, tuerca corrida el espesor del panel)
    Yugo_ref         (opcional, oculto: solo referencia para ver el brazo del pot)

Todo en el marco S del servo (x ancho, y = eje del servo hacia el acople, z largo).
La geometria sale de las mismas funciones de generar_brazo_4gdl.py (pieza_caja, pieza_tapa,
pieza_acople, pieza_yugo) con el mismo diccionario P, asi que lo que veas aqui es lo mismo
que se imprime.

Uso:  build_modulo()                  -> ensamblado
      build_modulo(explotado=True)    -> piezas separadas a lo largo del eje y del servo
      explotar(des, d)                -> mueve las piezas d veces la separacion (0 = ensamblado)
"""
import adsk.core, adsk.fusion, os

AQUI = os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() else \
    r'C:/CEJU/UNT/CICLO X/ROBOTICA_APLICADA/UNIDAD 3/robot_movil_4gdl_Robotica/Propuesta_brazo/CAD FIles/Brazo_4GDL'
_g = {'__name__': 'brazo4gdl', '__file__': os.path.join(AQUI, 'generar_brazo_4gdl.py')}
exec(open(_g['__file__'], encoding='utf-8').read(), _g)
P = _g['P']

# separacion de cada pieza en vista explosionada (mm, a lo largo de y del servo)
EXPLOSION = {
    'Tapa_Caja_Servo': 45.0,
    'Acople': 75.0,
    'Servo_1p8Nm': 25.0,
    'Potenciometro': -45.0,
    'Yugo_ref': 0.0,
}


def build_modulo(explotado=False, con_yugo=True):
    g = _g
    app = adsk.core.Application.get()
    app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
    des = adsk.fusion.Design.cast(app.activeProduct)
    des.designType = adsk.fusion.DesignTypes.ParametricDesignType
    root = des.rootComponent
    occs = root.occurrences
    I = adsk.core.Matrix3D.create()

    def nueva(nombre, body, m=I):
        o = occs.addNewComponent(m)
        o.component.name = nombre
        g['add_body'](o.component, body, nombre)
        g['empalmes'](o.component)
        return o

    # 1) piezas impresas, cada una en su componente
    caja = nueva('Caja_Servo_Pot', g['pieza_caja'](con_pot=True))
    tapa = nueva('Tapa_Caja_Servo', g['pieza_tapa']())
    acop = nueva('Acople', g['pieza_acople']())

    # 2) comprados
    im = app.importManager
    o_servo = occs.addNewComponent(I)
    o_servo.component.name = 'Servo_1p8Nm'
    im.importToTarget2(im.createFusionArchiveImportOptions(os.path.normpath(g['SERVO_F3D'])), o_servo.component)
    g['subir_servo'](o_servo.component)

    ex, ez, yc = P['s_eje_x'], P['s_eje_z'], P['pot_cara_y']
    T_pot = g['mat_cs']((ex, yc + 2.5, ez - 8.55), (1, 0, 0), (0, 0, 1), (0, -1, 0))
    # (como en el brazo: se importa en una ocurrencia en el origen y se coloca con una copia;
    #  cambiar transform2 de la ocurrencia del import no mueve los cuerpos importados)
    o_imp = occs.addNewComponent(I)
    pot_comp = o_imp.component
    pot_comp.name = 'Potenciometro'
    im.importToTarget2(im.createFusionArchiveImportOptions(os.path.normpath(g['POT_F3D'])), pot_comp)
    for o in pot_comp.allOccurrences:
        if o.component.name.startswith('Fusion008') and o.component.bRepBodies.count:
            col = adsk.core.ObjectCollection.create()
            for b in o.component.bRepBodies:
                col.add(b)
            mv = adsk.core.Matrix3D.create()
            mv.translation = g['V3'](0, 0, P['pot_panel_t'] / 10.0)
            mi = o.component.features.moveFeatures.createInput2(col)
            mi.defineAsFreeMove(mv)
            o.component.features.moveFeatures.add(mi)
    occs.addExistingComponent(pot_comp, T_pot)
    o_imp.deleteMe()

    # 3) yugo de referencia. En el brazo: J->mundo = trans(0,-a0,Z) y S->mundo = trans(-ex,-a0,-ez+Z),
    #    entonces J->S = trans(ex, 0, ez)
    if con_yugo:
        T_y = g['mat_trans'](ex, 0, ez)
        oy = nueva('Yugo_ref', g['pieza_yugo'](P['L1']), T_y)
        oy.isLightBulbOn = False

    if des.snapshots.hasPendingSnapshot:
        des.snapshots.add()
    caja.isGrounded = True

    # colores (mismos que el brazo; servo/pot quedan con los suyos)
    g['COLORES'].setdefault('Yugo_ref', g['COLORES']['Yugo_L1_110'])
    g['colorear'](des, app)

    if explotado:
        explotar(des, 1.0)
    return des


def explotar(des, d=1.0):
    """Mueve cada pieza d * EXPLOSION[nombre] mm en y (d=0 vuelve a ensamblado)."""
    root = des.rootComponent
    ex, ez, yc = P['s_eje_x'], P['s_eje_z'], P['pot_cara_y']
    base = {
        'Potenciometro': _g['mat_cs']((ex, yc + 2.5, ez - 8.55), (1, 0, 0), (0, 0, 1), (0, -1, 0)),
        'Yugo_ref': _g['mat_trans'](ex, 0, ez),
    }
    for o in root.occurrences:
        n = o.component.name
        if n not in EXPLOSION:
            continue
        m = base.get(n, adsk.core.Matrix3D.create()).copy()
        t = adsk.core.Matrix3D.create()
        t.translation = adsk.core.Vector3D.create(0, d * EXPLOSION[n] / 10.0, 0)
        m.transformBy(t)
        o.transform2 = m
    if des.snapshots.hasPendingSnapshot:
        des.snapshots.add()


def run(_context):
    build_modulo()
