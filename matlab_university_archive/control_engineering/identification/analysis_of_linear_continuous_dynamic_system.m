%% 1) Odezva na dirakuv impuls
clc
clear all
clear
fig1 = figure;
t=0:0.1:60;
y = (-0.351123)*exp(-((9+sqrt(73))/4).*t)+(0.351123)*exp(-((9-sqrt(73))/4).*t);
hold on
impulse([3],[2 9 1]);
plot(t,y,'r--','LineWidth',1);legend("Control System Toolbox","Analyticky vypoèítáno");
exportgraphics(fig1,'IMPULSE.png','BackgroundColor','white','Resolution',600);

%% 2) Odezva na jednotkovy skok - AP8IS 
t=-50:0.1:60;
y = 3 + (0.080055)*exp(-((9+sqrt(73))/4).*t) + (-3.080055)*exp(-((9-sqrt(73))/4).*t);
hold on
step([3],[2 9 1]);
plot(t,y,'r--','LineWidth',2);legend("Control System Toolbox","Analyticky vypoèítáno");

%% 3) Nyquist - AP8IS

omega = 0:0.01:100;
P = ((-1.5.*omega.^2) + 0.75) ./ (((-omega.^2) + 0.5).^2 + 20.25.*omega.^2 );
Q = (-6.75.*omega) ./ (((-omega.^2) + 0.5).^2 + 20.25.*omega.^2 );
hold on;
sys= tf([3],[2 9 1]);
nyquist(sys);
plot(P,Q,'r--','LineWidth',2);
legend("Control System Toolbox","Analyticky vypoèítáno");

%% 4) Nuly poly

sys= tf([3],[2 9 1]);
zero(sys)
pole(sys)

pzmap(sys);            % Vykreslení pólù a nul
hold on;               % Umožní pøekreslit další prvky do stejného grafu

% Definice dodateèných bodù:
s1 = (-9+sqrt(73))/4;
s2 = (-9-sqrt(73))/4;

% Vykreslení bodù s1 a s2 (mají pouze reálnou složku, imaginární je 0)
plot(real(s1), imag(s1), 'ro', 'MarkerSize', 10, 'LineWidth', 1);
plot(real(s2), imag(s2), 'ro', 'MarkerSize', 10, 'LineWidth', 1);
legend("Control System Toolbox","Analyticky vypoèítáno");
grid on;  % Zapne møížku

%% 5) Amplitudovì-fázové frekvenèní charakteristiky v logaritmických souøadnicích (LAFFCH),

omega = 0:0.01:100;
sys= tf([3],[2 9 1]);
bode(sys),grid;

%% 6) pøeveïte operátorové pøenosy na modely ve stavovém prostoru,
 clc; clear; close all;
% Definice pøenosové funkce
num = 3;         % èitatel
den = [2 9 1];   % jmenovatel
sys_tf = tf(num, den);

% Pøevod na stavový prostor
[A,B,C,D] = tf2ss(num, den);

sys_ss = ss(A, B, C, D);


