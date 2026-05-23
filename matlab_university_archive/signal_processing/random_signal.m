% Parametry signalu
P = 3;
Fsig = 1; % Hz
Fs = 1000; % Hz
Amp = 1; % V
DC = 2; % V
t = 0:1/Fs:P; % Casova osa

signal = DC + Amp * sin(2 * pi * Fsig * t); % Generace sinusoveho signalu

U_RMS_signal = sqrt(DC^2 + (Amp^2)/2); % RMS hodnota signalu

% Pripad a) SNR = 10 dB
SNR_a = 10;
SNR_linear_a = 10^(SNR_a/20);
U_RMS_noise_a = U_RMS_signal / SNR_linear_a;
noise_a = U_RMS_noise_a * randn(size(signal));
noisy_signal_a = signal + noise_a;

U_RMS_noise_a_real = rms(noise_a); 
SNR_a_real = 20 * log10(U_RMS_signal / U_RMS_noise_a_real); % Vypocet realneho SNR

% Pripad b) SNR = 30 dB
SNR_b = 30;
SNR_linear_b = 10^(SNR_b/20);
U_RMS_noise_b = U_RMS_signal / SNR_linear_b;
noise_b = U_RMS_noise_b * randn(size(signal));
noisy_signal_b = signal + noise_b;

U_RMS_noise_b_real = rms(noise_b);
SNR_b_real = 20 * log10(U_RMS_signal / U_RMS_noise_b_real); % Vypocet realneho SNR

% Vykresleni grafu a)
figure;
subplot(3,1,1);
plot(t, signal, 'k', t, noise_a, 'r');
title(['Signál a šum (SNR = 10 dB, real SNR = ' num2str(SNR_a_real, '%.2f') ' dB)']);
xlabel('Time [s]'); ylabel('Voltage [V]'); legend('Signal', 'Noise');

subplot(3,1,2);
histogram(noise_a, 25);
title('Histogram šumu (SNR = 10 dB)'); xlabel('Voltage [V]'); ylabel('Frequency');

subplot(3,1,3);
plot(t, noisy_signal_a, 'b');
title(['Superponovaný signál se šumem (SNR = 10 dB, real SNR = ' num2str(SNR_a_real, '%.2f') ' dB)']);
xlabel('Time [s]'); ylabel('Voltage [V]');

% Vykresleni grafu b)
figure;
subplot(3,1,1);
plot(t, signal, 'k', t, noise_b, 'r');
title(['Signál a šum (SNR = 30 dB, real SNR = ' num2str(SNR_b_real, '%.2f') ' dB)']);
xlabel('Time [s]'); ylabel('Voltage [V]'); legend('Signal', 'Noise');

subplot(3,1,2);
histogram(noise_b, 25);
title('Histogram šumu (SNR = 30 dB)'); xlabel('Voltage [V]'); ylabel('Frequency');

subplot(3,1,3);
plot(t, noisy_signal_b, 'b');
title(['Superponovaný signál se šumem (SNR = 30 dB, real SNR = ' num2str(SNR_b_real, '%.2f') ' dB)']);
xlabel('Time [s]'); ylabel('Voltage [V]');