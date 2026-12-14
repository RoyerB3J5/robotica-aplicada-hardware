function X = carro_odometria(x0, wL, wR, t, C)
% Integra la pose [x;y;th] a partir de las velocidades de rueda (odometria).
% Para simular un carro "real" distinto del modelo, pasar C con otro chi.
n = numel(t); X = zeros(3,n); X(:,1) = x0(:);
for k = 1:n-1
    [v, om] = carro_cin_directa(wL(k), wR(k), C);
    h = t(k+1) - t(k);
    thm = X(3,k) + 0.5*om*h;
    X(:,k+1) = X(:,k) + h*[v*cos(thm); v*sin(thm); om];
end
end
