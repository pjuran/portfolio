close all; clc; clear;

Amp = 2;         % Amplituda signalu
DC = 1;          % Stejnosmerna slozka
f_sig = 0.2;     % Frekvence signalu
phi = 0;         % Pocatecni faze
Fs = 5;          % Vzorkovaci frekvence
T = 10;          % Delka signalu

% Casova osa
t = 0:1/Fs:T;  

% Jednotlive signaly
Sinusovy_Signal_Vzorkovany = DC + Amp * sin(2 * pi * f_sig * t + phi);
Obdelnikovy_Signal_Vzorkovany = DC + Amp * square(2 * pi * f_sig * t + phi);
Pilovy_Signal_Vzorkovany = DC + Amp * sawtooth(2 * pi * f_sig * t + phi);

figure;
% Vykresleni sinusoveho signalu
subplot(3,1,1);
stem(t, Sinusovy_Signal_Vzorkovany, 'ro');
ylim([-2,4]); yticks([-2 -1 0 1 2 3 4]);
xlabel('Time [s]'); ylabel('Voltage [V]');
title({
    ['Sinusoidal sampled signal' ] 
    ['Amp = ' num2str(Amp) ' V, DC = ' num2str(DC) ' V, fi0 = ' num2str(phi) ' rad, F_s_i_g = ' num2str(f_sig) ' Hz, Fs = ' num2str(Fs) ' Hz']
    });
grid on;

% Vykresleni obdelnikoveho signalu
subplot(3,1,2);
stem(t, Obdelnikovy_Signal_Vzorkovany, 'bo');
ylim([-2 4]); yticks([-2 -1 0 1 2 3 4]);
xlabel('Time [s]'); ylabel('Voltage [V]');
title({
    ['Squared sampled signal' ] 
    ['Amp = ' num2str(Amp) ' V, DC = ' num2str(DC) ' V, fi0 = ' num2str(phi) ' rad, F_s_i_g = ' num2str(f_sig) ' Hz, Fs = ' num2str(Fs) ' Hz']
    });
grid on;

% Vykresleni piloveho signalu
subplot(3,1,3);
stem(t, Pilovy_Signal_Vzorkovany, 'ko');
ylim([-2 4]); yticks([-2 -1 0 1 2 3 4]);
xlabel('Time [s]'); ylabel('Voltage [V]');
title({
    ['Saw-toothed sampled signal' ] 
    ['Amp = ' num2str(Amp) ' V, DC = ' num2str(DC) ' V, fi0 = ' num2str(phi) ' rad, F_s_i_g = ' num2str(f_sig) ' Hz, Fs = ' num2str(Fs) ' Hz']
    });
grid on;

