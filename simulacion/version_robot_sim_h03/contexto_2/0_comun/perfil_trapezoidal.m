function [s, ds, dds, n] = perfil_trapezoidal(D, vmax, amax, dt)
% Perfil trapezoidal (o triangular) de distancia D>0 con vmax y amax.
% Devuelve muestras en t = dt, 2dt, ..., n*dt (n*dt >= duracion).
if D < 1e-9, s=[]; ds=[]; dds=[]; n=0; return; end
if D <= vmax^2/amax
    vp = sqrt(D*amax); tc = 0;            % triangular
else
    vp = vmax; tc = (D - vmax^2/amax)/vmax;
end
ta = vp/amax; T = 2*ta + tc;
n  = ceil(T/dt - 1e-9); t = (1:n)'*dt;
s = zeros(n,1); ds = s; dds = s;
i1 = t < ta;  i2 = (t >= ta) & (t < ta+tc);  i3 = (t >= ta+tc) & (t < T);  i4 = t >= T;
dds(i1) = amax;  ds(i1) = amax*t(i1);  s(i1) = 0.5*amax*t(i1).^2;
ds(i2) = vp;     s(i2)  = 0.5*amax*ta^2 + vp*(t(i2)-ta);
td = t(i3) - ta - tc;
dds(i3) = -amax; ds(i3) = vp - amax*td;
s(i3) = 0.5*amax*ta^2 + vp*tc + vp*td - 0.5*amax*td.^2;
s(i4) = D; ds(i4) = 0; dds(i4) = 0;
end
