clear; close all; clc;

% parametry 
DC = -3;
A1 = 2;
A2 = -5;
f1 = 12;    
f2 = 120;   
fs = 1024;  
N = 256;    


n = 0:N-1;
t = n/fs;

% signal
x = DC + A1*sin(2*pi*f1*t) + A2*sin(2*pi*f2*t);

% vykresleni signalu 
figure;
plot(t, x, 'k','LineWidth', 1);
title(['Periodický harmonický signál: DC = ', num2str(DC), ...
    ', A1 = ', num2str(A1), ', f1 = ', num2str(f1), 'Hz, A2 = ', num2str(A2), ...
    ', f2 = ', num2str(f2), 'Hz, fs = ', num2str(fs), 'Hz']);
xlabel('Čas (s)');
ylabel('Amplituda');
grid on;

% vypocet FFT a oboustranneho spektra
X = fft(x);
X_shifted = fftshift(X);
f_shifted = (-N/2:N/2-1)*(fs/N);
X_mag = abs(X_shifted);
X_phase_deg = rad2deg(angle(X_shifted));

threshold = max(X_mag) * 0.01; 
X_phase_deg(X_mag < threshold) = NaN; 

figure;
subplot(2,1,1);
stem(f_shifted, X_mag, 'filled');
title('Oboustranné amplitudové spektrum');
xlabel('f (Hz)');
ylabel('|X(f)|');
xlim([-fs/2 fs/2]);
ylim([0 1.2*max(X_mag)]);
grid on;

subplot(2,1,2);
stem(f_shifted, X_phase_deg, 'filled');
title('Oboustranné fázové spektrum (°)');
xlabel('f (Hz)');
ylabel('Arg(X(f)) [°]');
xlim([-fs/2 fs/2]);
ylim([-180 180]);
grid on;


% vypocet jednostranneho spektra
X_uni = X(1:N/2+1);
f_uni = (0:N/2)*(fs/N);
X_uni_mag = abs(X_uni);
X_uni_phase_deg = rad2deg(angle(X_uni));

X_uni_mag(2:end-1) = 2 * X_uni_mag(2:end-1);

threshold = 1e-6;
X_uni_phase_deg(X_uni_mag < threshold) = 0;

% jednostranne spektrum
figure;
subplot(2,1,1);
stem(f_uni, X_uni_mag, 'filled');
title('Jednostranné amplitudové spektrum');
xlabel('f (Hz)');
ylabel('|X(f)|');
xlim([0 fs/2]);
grid on;

subplot(2,1,2);
stem(f_uni, X_uni_phase_deg, 'filled');
title('Jednostranné fázové spektrum (°)');
xlabel('f (Hz)');
ylabel('Arg(X(f)) [°]');
xlim([0 fs/2]);
grid on;
