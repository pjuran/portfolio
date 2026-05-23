%% Ukol c.1
clc; clear; close all;
[u, fs] = audioread('voice_short.wav');

delay = round(1 * fs); 
g = zeros(delay + 1, 1);
g(1) = 1;   
g(end) = 0.5; 

y = conv(u, g, 'full');

y = y(1:length(u));

t = (1:length(u)) / fs;

figure;
subplot(2,1,1);
plot(t, u, 'b');
title('Original signal u(n) between 1st and 2nd second');
xlabel('Time [s]');
ylabel('Amplitude');
axis([1 2 -1 1]);
grid on;

subplot(2,1,2);
plot(t, y, 'r');
title('Modified signal y(n) with echo between 1st and 2nd second');
xlabel('Time [s]');
ylabel('Amplitude');
axis([1 2 -1 1]);
grid on;

audiowrite('modified_echo.wav', y, fs);


sound(u, fs);
pause(10); 
sound(y, fs);

%% Ukol c.2
clc; clear; close all;
I = imread('fruit_grey.jpg');

g1 = [0 -1 0; -1 4 -1; 0 -1 0];
g2 = [-1 -1 -1; -1 8 -1; -1 -1 -1];
g3 = (1/25) * ones(5,5);
g4 = (1/256) * [1  4  6  4 1;
                4 16 24 16 4;
                6 24 36 24 6;
                4 16 24 16 4;
                1  4  6  4 1];

I_edge = conv2(I, g1, 'same');
I_edge2 = conv2(I, g2, 'same');
I_blur = conv2(I, g3, 'same');
I_gauss = conv2(I, g4, 'same');

figure;
imshow(uint8(I));
title('Původní obraz');

figure;
imshow(uint8(I_edge)); 
title('Zvýrazněné hrany (Laplace)');

figure;
imshow(uint8(I_edge2));
title('Silné zvýraznění hran (Laplace)');

figure;
imshow(uint8(I_blur));
title('Rozostřený obraz (Box filtr)');

figure;
imshow(uint8(I_gauss));
title('Gaussovské rozostření');