clc;
clear;
close all;

% parametry
T = 2*pi;                 
omega = 2*pi/T;       
t = linspace(-pi, 5*pi, 1000)

% periodicky signál y(t) = t na intervalu (-pi, pi)
f = @(t) mod(t + pi, 2*pi) - pi;

% vypocet fourierovych koeficientu
N = 10;
a0 = (1/T) * integral(@(t) f(t), -pi, pi);

an = zeros(1,N);
bn = zeros(1,N);
for n = 1:N
    an(n) = (1/pi) * integral(@(t) f(t).*cos(n*omega*t), -pi, pi);
    bn(n) = (1/pi) * integral(@(t) f(t).*sin(n*omega*t), -pi, pi);
end

% aproximace signalu pomoci fourierovy rady pro ruzne N 
Ns = [1, 3, 10];
figure;
for idx = 1:length(Ns)
    N_current = Ns(idx);
    y_approx = a0/2 * ones(size(t));
    for n = 1:N_current
        y_approx = y_approx + an(n)*cos(n*omega*t) + bn(n)*sin(n*omega*t);
    end

    subplot(length(Ns), 1, idx);
    plot(t, f(t), 'r', 'LineWidth', 1); hold on;
    plot(t, y_approx, 'k', 'LineWidth', 1);
    grid on;
    title(['Approximation: N = ', num2str(N_current)]);
    xlabel('t [s]');
    ylabel('y(t)');
    xlim([min(t), max(t)]);
end

% vypocet komplexnich koef c_n
cn = zeros(1, 2*N+1);
n_vals = -N:N;
for k = 1:length(n_vals)
    n = n_vals(k);
    if n == 0
        cn(k) = a0 / 2;
    elseif n > 0
        cn(k) = 0.5 * (an(n) - 1i * bn(n));
    else
        cn(k) = 0.5 * (an(-n) + 1i * bn(-n));
    end
end

% vypis koeficientu
disp('n     An        Bn');
for n = 1:N
    fprintf('%2d   %+8.4f   %+8.4f\n', n, an(n), bn(n));
end

disp('n     Re(Cn)     Im(Cn)     |Cn|      Phase');
for k = 1:length(n_vals)
    fprintf('%3d   %+8.4f   %+8.4f   %+8.4f   %+8.4f\n', ...
        n_vals(k), real(cn(k)), imag(cn(k)), abs(cn(k)), angle(cn(k)));
end

% vykresleni grafu - koeficienty
figure;
subplot(2,1,1);
stem(1:N, an, 'b', 'filled'); grid on;
title('Koeficienty kosinové složky a_n');
xlabel('n'); ylabel('a_n');

subplot(2,1,2);
stem(1:N, bn, 'r', 'filled'); grid on;
title('Koeficienty sinusové složky b_n');
xlabel('n'); ylabel('b_n');

figure;
subplot(2,1,1);
stem(n_vals, abs(cn), 'b', 'filled'); grid on;
title('Amplituda komplexních Fourierových koeficientů |c_n|');
xlabel('n'); ylabel('|c_n|');

subplot(2,1,2);
stem(n_vals, rad2deg(angle(cn)), 'r', 'filled'); grid on;
title('Fáze komplexních Fourierových koeficientů \angle c_n (deg)');
xlabel('n'); ylabel('\angle c_n (deg)');