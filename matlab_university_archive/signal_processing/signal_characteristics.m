%% Úloha è.2 AP8ZS

% Vytvoøte signál y(k)=5cos(2?f1kTs)?2sin(2?f2kTs),k=0,1,2,…,N?1
% pøièemž fs=200Hz,N=100,f1=2Hz,f2=8Hz
% U vytvoøeného signálu následnì vypoèítejte:
% a) støední hodnotu (mean)
% b) efektivní hodnotu (rms)
% c) rozptyl (var)
% d) smìrodatnou odchylku (std)
% e) medián (median)
% f) okamžitý výkon
% g) støední výkon
% g) støední výkon
% K jejich výpoètu naprogramujte vlastní algoritmus dle definice a ovìøte s vestavìnými pøíkazy MATLAB (viz závorka). Výsledné hodnoty zobrazte v pøehledné tabulce.

clc; clear; close all;

fs = 200;  % Vzorkovaci frekvence 
N = 100;   % Pocet vzorku 
f1 = 2;    % Frekvence prvni slozky
f2 = 8;    % Frekvence druhe slozky
Ts = 1/fs; % Vzorkovaci perioda 

k = 0:N-1;   % Vektor prvku 
t = k * Ts;  % Casova osa signalu

y = 5 * cos(2 * pi * f1 * t) - 2 * sin(2 * pi * f2 * t); % Definice zadaneho signalu

% Vykresleni signalu
figure;
plot(t, y, 'b-o', 'MarkerSize', 4, 'MarkerFaceColor', 'w'); hold on;
plot(t, y, 'k'); 
xlabel('t [s]');
ylabel('y [V]');
legend('sampled signal', 'analog signal');
grid on;

% Rucni vypocty 
Strednihodnota_y = sum(y) / N;
Efektivnihodnota_y = sqrt(sum(y.^2) / N);
Rozptyl_y = sum((y - Strednihodnota_y).^2) / N;
Smerodatnaodchylka_y = sqrt(Rozptyl_y);
Median_y = median(y);
Okamzityvykon_y = y.^2;
Strednivykon_y = sum(Okamzityvykon_y) / N;
Energie_y = sum(Okamzityvykon_y);

% Vypocty dle MATLAB funkci 
Strednihodnota_Matlab = mean(y);
Efektivnihodnota_Matlab = rms(y);
Rozptyl_Matlab = var(y, 1);
Smerodatnaodchylka_Matlab = std(y, 1);
Median_Matlab = median(y);
Strednivykon_Matlab = mean(Okamzityvykon_y);
Energie_Matlab = sum(Okamzityvykon_y);

% Data do tabulky
data = {  'Mean value', Strednihodnota_y, Strednihodnota_Matlab, 'V';
          'RMS value', Efektivnihodnota_y, Efektivnihodnota_Matlab, 'V';
          'Variance', Rozptyl_y, Rozptyl_Matlab, 'V^2';
          'Standard deviation', Smerodatnaodchylka_y, Smerodatnaodchylka_Matlab, 'V';
          'Median', Median_y, Median_Matlab, 'V';
          'Mean power', Strednivykon_y, Strednivykon_Matlab, 'V^2';
          'Energy', Energie_y, Energie_Matlab, 'J' };

% Vytvoreni dialogoveho okna s tabulkou
f = figure('Name', 'Výsledky výpoètù', 'Position', [100 100 500 250]);
uitable(f, 'Data', data, 'ColumnName', {'Parameter', 'Own Algorithm', 'MATLAB Command', 'Unit'}, ...
            'ColumnWidth', {120, 120, 120, 50}, 'Position', [20 20 460 200]);

% Vykresleni okamziteho vykonu 
figure;
plot(t, Okamzityvykon_y, 'ro-', 'MarkerSize', 4, 'MarkerFaceColor', 'w');
xlabel('t [s]');
ylabel('Instant power [V^2]');
title('Instant power');
grid on;