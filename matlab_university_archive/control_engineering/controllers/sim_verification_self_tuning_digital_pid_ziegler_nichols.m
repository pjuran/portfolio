% Uloha 3 - Simulační ověřování algoritmů samočinně se nastavujících číslicových PID regulátoru založených na Ziegler-Nicholsově metodě seřízení

%% 2

clc; close all; clear;

% Nastaveni parametrů soustavy
k = 3.6;
T1 = 0.35; 
T2 = 1.5;
Tv = 0.8; % vzorkovací perioda

% Nastavení časových parametrů a rozsahu simulace
usek = 25; % počet kroků na úsek
count = 80 / Tv; % celkový počet kroků

% Žádaná hodnota
w = ones(1, count + 1);
w(1:30) = w(1:30) * 0;
w(31:60) = w(31:60) * 10; 

% Odhad počátečních parametrů
a0=1; 
a1=0.3; 
a2=0.5;

b0=0; 
b1=0.5; 
b2=0.6;

% Spojitá přenosová funkce
Gs = tf(k,[T1*T2 T1+T2 1]);

% Diskretizace
Gz = c2d(Gs,Tv);

[num, den] = tfdata(Gz,'v');
b0_s = num(1); b1_s = num(2); b2_s = num(3); 
a0_s = den(1); a1_s = den(2); a2_s = den(3); 

% Inicializace proměnných
N = length(w);
u = zeros(1, N);
y = zeros(1, N);
e = zeros(1, N);

% Inicializace parametrů rekurzivní metody nejmenších čtverců
C = eye(4)*1000;
theta_old = [a1; a2; b1; b2];
e_pred = zeros(1, N);
a1_pred = zeros(1, N);
a2_pred = zeros(1, N);
b1_pred = zeros(1, N);
b2_pred = zeros(1, N);

D = zeros(6,1);

% Hlavní smyčka simulace s identifikací a řízením
for k_idx = 3:N
    % Výpočet výstupu y podle modelu s aktuálními vzorky a řízením
    y(k_idx) = -a1_s * y(k_idx-1) - a2_s * y(k_idx-2) + b0_s * u(k_idx) + b1_s * u(k_idx-1) + b2_s * u(k_idx-2);

    % Regresní vektor
    phi = [-y(k_idx-1); -y(k_idx-2); u(k_idx-1); u(k_idx-2)];

    % Chyba predikce
    e_pred(k_idx) = y(k_idx) - phi' * theta_old;

    % Aktualizace matice kovariance
    xi = phi' * C * phi;
    C = C - (C * (phi * phi') * C) / (1 + xi);

    % Aktualizace odhadu parametrů
    theta = theta_old + (C * phi) / (1 + xi) * e_pred(k_idx);
    theta_old = theta;

    % Výstup parametrů
    a1_pred(k_idx) = theta(1);
    a2_pred(k_idx) = theta(2);
    b1_pred(k_idx) = theta(3);
    b2_pred(k_idx) = theta(4);

    % Ochrana parametrů b2 a b1
    if (b2_pred(k_idx) < 0) || (b1_pred(k_idx) == b2_pred(k_idx))
        b2_pred(k_idx) = b2_pred(k_idx - 1);
    end

    % Výpočet PID parametrů podle Ziegler-Nichols
    Kp1 = (1 - a2_pred(k_idx)) / b2_pred(k_idx);
    Kp2 = (a1_pred(k_idx) - a2_pred(k_idx) - 1) / (b2_pred(k_idx) - b1_pred(k_idx));
    b_temp = b1_pred(k_idx) * Kp1 + a1_pred(k_idx);
    c_temp = b2_pred(k_idx) * Kp1 + a2_pred(k_idx);
    d = b_temp^2 - 4 * c_temp;
    alfa = -b_temp / 2;
    omega = 1 / Tv * acos(alfa);
    Tk = (2 * pi) / omega;

    if d < 0
        Kpk = Kp1;
    elseif d == 0
        Kpk = Kp1;
        Tk = 2 * Tv;
    else
        Kpk = Kp2;
        Tk = 2 * Tv;
    end

    Kp = 0.6 * Kpk;
    TI = 0.5 * Tk;
    TD = 0.125 * Tk;

    q0 = Kp * (1 + (TD/Tv) + (Tv/TI));
    q1 = -Kp * (1+ 2*TD/Tv);
    q2 = Kp * (TD / Tv);

    % Výpočet chyby
    e(k_idx) = w(k_idx) - y(k_idx);

    % Výpočet výstupu regulátoru
    u(k_idx) = q0 * e(k_idx) + q1 * e(k_idx - 1) + q2 * e(k_idx - 2) + u(k_idx - 1);

    D(2) = D(1);
    D(1) = y(k_idx);
    D(4) = D(3);
    D(3) = u(k_idx);
end

poc = 1:N;

% Grafické zobrazení

figure();

subplot(3,1,1);
title('Odezva systému a řízení')
grid on
hold on
ylabel('w(t), y(t)');
plot(poc, y, 'b')
plot(poc, w, 'k')

subplot(3,1,2); 
grid on
hold on
ylabel('u(t)');
plot(poc, u, 'r')

subplot(3,1,3); 
grid on
hold on
ylabel('e(t)');
plot(poc, e, 'g')



figure()
grid on
hold on
plot(poc, a1_pred, 'b')
plot(poc, a2_pred, 'r')
plot(poc, b1_pred, 'g')
plot(poc, b2_pred, 'k')
legend('a1 - predikované', 'a2 - predikované', 'b1 - predikované', 'b2 - predikované')
title('Predikce parametrů')

% Kvalita regulace

% Usek 
k1 = 31;
k2 = 60;

% S_y
Sy = 1/(k2 - k1 + 1) * sum(e(k1:k2).^2);

du = [0, diff(u)];  
% S_u
Su = 1/(k2 - k1 + 1) * sum( du(k1:k2).^2 );

fprintf('Sy = %g \n', Sy);
fprintf('Su = %g \n', Su);
