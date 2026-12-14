function [q, ok, info] = brazo_cin_inversa(p, phi, A, codo)
% CINEMATICA INVERSA (forma cerrada) del brazo 4 GDL.
%   Entradas: p (3x1) posicion deseada de la punta, phi = cabeceo deseado de la
%             pinza (q2+q3+q4), codo = +1 (codo arriba) o -1 (codo abajo).
%   Salidas : q (4x1), ok = true si hay solucion DENTRO de los limites articulares,
%             info.alcanzable = true si existe solucion geometrica.
%   Metodo: q1 por geometria plana; se retrocede de la punta a la muneca
%   (rw, zw) y se resuelve el brazo plano de 2 eslabones (ley de cosenos).
%   Se prueban 2 soluciones de cintura: q1 y q1+pi (brazo "por detras").
if nargin < 4, codo = +1; end
x = p(1); y = p(2); z = p(3);
r0 = hypot(x, y);
if r0 < 1e-9, q1a = 0; else, q1a = atan2(y, x); end
cands = [q1a,           r0;
         ang_wrap(q1a+pi), -r0];
q = nan(4,1); ok = false; info.alcanzable = false;
for c = 1:2
    q1 = cands(c,1); r = cands(c,2);
    rw = r - A.L4*cos(phi);
    zw = z - A.d1 - A.L4*sin(phi);
    D  = (rw^2 + zw^2 - A.L2^2 - A.L3^2)/(2*A.L2*A.L3);
    if abs(D) > 1 + 1e-9, continue; end
    D  = max(-1, min(1, D));
    info.alcanzable = true;
    q3 = -codo*atan2(sqrt(1 - D^2), D);
    q2 = atan2(zw, rw) - atan2(A.L3*sin(q3), A.L2 + A.L3*cos(q3));
    q4 = phi - q2 - q3;
    qc = ang_wrap([q1; q2; q3; q4]);
    if all(qc >= A.qmin - 1e-9) && all(qc <= A.qmax + 1e-9)
        q = qc; ok = true; info.solucion = c; return;
    elseif ~ok && c == 1
        q = qc;       % guarda la geometrica aunque viole limites
    end
end
end
