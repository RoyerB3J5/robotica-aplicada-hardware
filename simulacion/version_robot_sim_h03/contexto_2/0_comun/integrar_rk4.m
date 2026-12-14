function X = integrar_rk4(f, x0, t)
% Integrador Runge-Kutta 4 de paso fijo.  f(t,x) -> dx/dt ; t uniforme.
n = numel(t); X = zeros(numel(x0), n); X(:,1) = x0(:);
for k = 1:n-1
    h = t(k+1) - t(k); tk = t(k); x = X(:,k);
    k1 = f(tk,       x);
    k2 = f(tk + h/2, x + h/2*k1);
    k3 = f(tk + h/2, x + h/2*k2);
    k4 = f(tk + h,   x + h*k3);
    X(:,k+1) = x + h/6*(k1 + 2*k2 + 2*k3 + k4);
end
end
