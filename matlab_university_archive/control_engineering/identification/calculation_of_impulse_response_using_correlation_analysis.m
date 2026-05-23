% uloha 5
% vlastnosti

clc; clear; close all;
sys = tf(3,[2 9 1]);
T = 1.15; %perioda vzorkovani 
T_2 = 6; % perioda vzorkovani 2
n = 6;
N = (2^n)-1; % pocet vzorku
N_nahodnysignal = 250; % pocet vzorku

% ************************************ 1) NAHODNY SIGNAL 

strednihodnota_u_nahodnysignal = 0;
strednihodnota_y_nahodnysignal = 0;
rozptyl_u_nahodnysignal = 0;
rozptyl_y_nahodnysignal = 0;
C_u_y_nahodnysignal = 0;

% otevru simulaci a spustim 

%open('uloha5_is_simulink'); 
sim('uloha5_is_simulink');

% priprava dat z ToWorkspace

u_nahodnysignal = ans.Vstupni_velicina_u;
y_nahodnysignal = ans.Vystupni_velicina_y;
cas_u_nahodnysignal = u_nahodnysignal.Time;
data_u_nahodnysignal = u_nahodnysignal.Data;

cas_y_nahodnysignal = y_nahodnysignal.Time;
data_y_nahodnysignal = y_nahodnysignal.Data;

% vypocet stredni hodnoty a rozptylu pro u a y

for i = 1:N_nahodnysignal
    strednihodnota_u_nahodnysignal = strednihodnota_u_nahodnysignal + 1/N_nahodnysignal *(data_u_nahodnysignal(i));
    strednihodnota_y_nahodnysignal = strednihodnota_y_nahodnysignal + 1/N_nahodnysignal *(data_y_nahodnysignal(i));
    rozptyl_u_nahodnysignal = rozptyl_u_nahodnysignal + 1/N_nahodnysignal * ( (data_u_nahodnysignal(i)-strednihodnota_u_nahodnysignal)^2 );
    rozptyl_y_nahodnysignal = rozptyl_y_nahodnysignal + 1/N_nahodnysignal * ( (data_y_nahodnysignal(i)-strednihodnota_y_nahodnysignal)^2 );
    
    C_u_y_nahodnysignal = C_u_y_nahodnysignal + 1/N_nahodnysignal * ((data_u_nahodnysignal(i)-strednihodnota_u_nahodnysignal)*(data_y_nahodnysignal(i)-strednihodnota_y_nahodnysignal));
end

% vypocet smerodatne odchylky pro u a y

sm_odch_u_nahodnysignal = sqrt(rozptyl_u_nahodnysignal);
sm_odch_y_nahodnysignal = sqrt(rozptyl_y_nahodnysignal);

% vypocet koeficietu korelace r(u,y) a kovariacni matice C(x)

koef_korelace_r_nahodnysignal = C_u_y_nahodnysignal / (sm_odch_u_nahodnysignal*sm_odch_y_nahodnysignal);

kov_matice_Cx_nahodnysignal = [sm_odch_u_nahodnysignal^2, C_u_y_nahodnysignal;
                C_u_y_nahodnysignal, sm_odch_y_nahodnysignal^2]; 

% buildin funkce v matlabu "cov" pro vypocet kovariacni matice 
            
kov_matice_Cx_buildin_nahodnysignal = cov(data_u_nahodnysignal,data_y_nahodnysignal);

% vypocet autokorelacni funkce a vzajemna korelacni funkce

m_nahodnysignal = round(0.1 * N_nahodnysignal); % m <= 0.1N
t_nahodnysignal = (0:m_nahodnysignal)*T_2

Ruu_nahodnysignal = zeros(m_nahodnysignal,1);
Ryy_nahodnysignal = zeros(m_nahodnysignal,1);
Ruy_nahodnysignal = zeros(m_nahodnysignal,1);
Ryu_nahodnysignal = zeros(m_nahodnysignal,1);

% pro i=0 
suma_u_nahodnysignal = 0;
suma_y_nahodnysignal = 0;
suma_uy_nahodnysignal = 0;
suma_yu_nahodnysignal = 0;
for k = 1:N_nahodnysignal
    suma_u_nahodnysignal = suma_u_nahodnysignal + data_u_nahodnysignal(k) * data_u_nahodnysignal(k);
    suma_y_nahodnysignal = suma_y_nahodnysignal + data_y_nahodnysignal(k) * data_y_nahodnysignal(k);
    suma_uy_nahodnysignal = suma_uy_nahodnysignal + data_u_nahodnysignal(k) * data_y_nahodnysignal(k);
    suma_yu_nahodnysignal = suma_yu_nahodnysignal + data_y_nahodnysignal(k) * data_u_nahodnysignal(k);
end
Ruu_nahodnysignal(1) = suma_u_nahodnysignal / N_nahodnysignal;
Ryy_nahodnysignal(1) = suma_y_nahodnysignal / N_nahodnysignal;
Ruy_nahodnysignal(1) = suma_uy_nahodnysignal / N_nahodnysignal;
Ryu_nahodnysignal(1) = suma_yu_nahodnysignal / N_nahodnysignal;

% pro i=1,2,...,m
for i = 1:m_nahodnysignal 
    suma_u_nahodnysignal = 0;
    suma_y_nahodnysignal = 0;
    suma_uy_nahodnysignal = 0;
    suma_yu_nahodnysignal = 0;
    
    for k = 1:(N_nahodnysignal - i)
         suma_u_nahodnysignal = suma_u_nahodnysignal + data_u_nahodnysignal(k) * data_u_nahodnysignal(k + i);
         suma_y_nahodnysignal = suma_y_nahodnysignal + data_y_nahodnysignal(k) * data_y_nahodnysignal(k + i);
         suma_uy_nahodnysignal = suma_uy_nahodnysignal + data_u_nahodnysignal(k) * data_y_nahodnysignal(k+i);
         suma_yu_nahodnysignal = suma_yu_nahodnysignal + data_y_nahodnysignal(k) * data_u_nahodnysignal(k+i);
    end
    Ruu_nahodnysignal(i + 1) = suma_u_nahodnysignal / (N_nahodnysignal - i);
    Ryy_nahodnysignal(i + 1) = suma_y_nahodnysignal / (N_nahodnysignal - i);
    Ruy_nahodnysignal(i + 1) = suma_uy_nahodnysignal / (N_nahodnysignal - i);
    Ryu_nahodnysignal(i + 1) = suma_yu_nahodnysignal / (N_nahodnysignal - i);
end

% sestrojeni grafu a vizualizace v subplotu 

figure;

subplot(2, 1, 1);  
plot(t_nahodnysignal, Ruu_nahodnysignal, 'k', 'LineWidth',0.5); 
title('Autokorelační funkce R_u_u - náhodný signál');
xlabel('Čas [ s ]');
ylabel('R_u_u [-]');

subplot(2, 1, 2);
plot(t_nahodnysignal, Ruy_nahodnysignal, 'b', 'LineWidth',0.5);  
title('Vzájemná korelační funkce R_u_y - náhodný signál');
xlabel('Čas [ s ]');
ylabel('R_u_y [-]');

% Diskretizace T = 6 sekund
sysd_Tstarsi = c2d(sys,T_2);
set(sysd_Tstarsi,'Variable','z^-1');
% sysd_Tstarsi
% [b,a]=tfdata(sysd_Tstarsi,'v');

% ************************************ 2) PNBS 

f = 0:0.0001:0.5;
Ss = (9/4)./((2*pi*f).^4 + 19.25*(2*pi*f).^2 +0.25);
Ss_Ssmax = Ss ./ 9;

% Parametry PNBS
a = 1;
delta_t = T;

% Spektralni hustota 
Sg_f = zeros(size(f)); % inicializace vektoru

% Vypocitam vse krome f = 0
nonzero_idx = f ~= 0;
Sg_f(nonzero_idx) = ((a^2) ./ (2 * pi^2 .* f(nonzero_idx).^2 * delta_t)) ...
    .* (1 - cos(2 * pi .* f(nonzero_idx) * delta_t));

% Limitni hodnota pro f = 0
Sg_f(f == 0) = (281474976710656*a^2*delta_t*pi^2)/2778046668940015;

Sg_fsmax = Sg_f ./ Sg_f(f == 0);

% plot(f,Ss_Ssmax);
% hold on;
% plot(f, Sg_fsmax);

% Diskretizace T = 1.25 sekundy
sysd_Tnew = c2d(sys,T);
set(sysd_Tnew,'Variable','z^-1');
%sysd_Tnew
[b,a]=tfdata(sysd_Tnew,'v');

% PNBS
d = zeros(4,1);
k_bit = 1; 
Bity = [];
for p = 1:n
    Bity = [Bity, round(rand())];
end

for k = 1:(N*5)
    t(k) = k;
    % změna: u(k) bude -1 nebo +1 místo 0 nebo 1
    u(k) = Bity(end);    
    %u(k) = 2 * Bity(end) - 1;

    if k == 1
        d(1:4) = 0;
    elseif k == 2
        d(1) = y(k-1); d(2) = 0; d(3) = u(k-1); d(4) = 0;
    else
        d(1) = y(k-1); d(2) = y(k-2); d(3) = u(k-1); d(4) = u(k-2);
    end
    
    % Diferencni rovnice
    y(k) = -a(2)*d(1) - a(3)*d(2) + b(2)*d(3) + b(3)*d(4);

    % posun registru
    Bity = [xor(Bity(k_bit), Bity(end)), Bity(1:end-1)];
end

% Vykresleni prubehu PNBS
figure;
plot(t, y, 'k');
xlim([0 315]);
xlabel('Time [s]');
ylabel('u(k), y(k)');
hold on;
stairs(t, u);

op = 0:(2^n)-1:(N*5);
opy = 2*ones(1, length(op));
stem(op, opy, 'r', 'LineWidth', 1);
legend('Výstupní veličina y','Vstupní veličina u','Perioda signálu');

% vypocet autokorelacni funkce a vzajemna korelacni funkce -- PRO T = 1,25
N_korelace = length(u); % pouzijeme plnou délku signálu
m_PNBS = round(0.1 * N_korelace); 
t_korelace = (0:m_PNBS)*T;

Ruu_PNBS = zeros(m_PNBS+1,1);
Ruy_PNBS = zeros(m_PNBS+1,1);

% pro i=0 
suma_u_PNBS = 0;
suma_uy_PNBS = 0;
for k = 1:N_korelace
    suma_u_PNBS = suma_u_PNBS + u(k) * u(k);
    suma_uy_PNBS = suma_uy_PNBS + u(k) * y(k);
end
Ruu_PNBS(1) = suma_u_PNBS / N_korelace;
Ruy_PNBS(1) = suma_uy_PNBS / N_korelace;

% pro i=1,2,...,m
for i = 1:m_PNBS 
    suma_u_PNBS = 0;
    suma_uy_PNBS = 0; 
    for k = 1:(N_korelace - i)
         suma_u_PNBS = suma_u_PNBS + u(k) * u(k + i);
         suma_uy_PNBS = suma_uy_PNBS + u(k) * y(k + i);
    end
    Ruu_PNBS(i + 1) = suma_u_PNBS / (N_korelace - i);
    Ruy_PNBS(i + 1) = suma_uy_PNBS / (N_korelace - i);
end

% ****************************** 3) Vykresleni korelacnich a
% autokorelacnich funkci 

figure;

subplot(2, 1, 1);  
plot(t_korelace, Ruu_PNBS, 'k', 'LineWidth', 0.5); 
title('Autokorelační funkce R_u_u - PNBS');
xlabel('Čas [s]');
ylabel('R_u_u [-]');

subplot(2, 1, 2);
plot(t_korelace, Ruy_PNBS, 'b', 'LineWidth', 0.5);  
title('Vzájemná korelační funkce R_u_y - PNBS');
xlabel('Čas [s]');
ylabel('R_u_y [-]');



% ****************************** 4) výpočet impulsní odezvy

% Toeplitzova matice - skripta strana 92

N_TM_PNBS = length(Ruu_PNBS);
U_PNBS = zeros(N_TM_PNBS, N_TM_PNBS);

for i = 1:N_TM_PNBS
    for j = 1:N_TM_PNBS
        lag_PNBS = abs(i - j);   
        U_PNBS(i, j) = Ruu_PNBS(lag_PNBS + 1); 
    end
end

N_TM_Nahodnysignal = length(Ruu_nahodnysignal); 
U_Nahodnysignal = zeros(N_TM_Nahodnysignal, N_TM_Nahodnysignal);

for i = 1:N_TM_Nahodnysignal
    for j = 1:N_TM_Nahodnysignal
        lag_Nahodnysignal = abs(i - j);      % zpoždění
        U_Nahodnysignal(i, j) = Ruu_nahodnysignal(lag_Nahodnysignal + 1); 
    end
end

N_impulse_PNBS = length(Ruy_PNBS);  % délka impulsní odezvy
R_PNBS = toeplitz(Ruu_PNBS(1:N_impulse_PNBS));  % Toeplitzova matice z autokorelace
g_PNBS = R_PNBS \ Ruy_PNBS(1:N_impulse_PNBS);        % řešení rovnice R * g = Ryu

N_impulse_nahodnysignal = length(Ruy_nahodnysignal);  % délka impulsní odezvy
R_nahodnysignal = toeplitz(Ruu_nahodnysignal(1:N_impulse_nahodnysignal));  % Toeplitzova matice z autokorelace
g_nahodnysignal = R_nahodnysignal \ Ruy_nahodnysignal(1:N_impulse_nahodnysignal);        % řešení rovnice R * g = Ryu

% ****************************** 5) impulsní odezva - sestrojení 
figure;
plot(t_korelace,g_PNBS); hold on;
impulse(sys); hold on; 
impulse(sysd_Tnew); hold on;
impulse(sysd_Tstarsi); hold on;
% Vykreslení impulsní odezvy z náhodného signálu
t_nahodnysignal = 0:T_2:(length(g_nahodnysignal)-1)*T_2;
plot(t_nahodnysignal, g_nahodnysignal, 'g', 'LineWidth', 1.5);
ylim([-0.05 1.5]);

legend('Spojitá impulsní odezva na PNBS T = 1.25 sekund','Spojitá impulsní odezva systému','Diskrétní impulsní odezva na PNBS T = 1.25 s','Diskrétní impulsní odezva na PNBS T = 6 s','Spojitá impulsní odezva na bílý šum T = 6 s');
% xlim([0 300]);

% Prechodove funkce 

figure;

step(sys); hold on;
plot(t_korelace, cumsum(g_PNBS), 'r', 'LineWidth', 1.5); hold on;
plot(t_nahodnysignal, cumsum(g_nahodnysignal), 'g', 'LineWidth', 1.5); 
legend('Spojitá přechodová funkce systému','Spojitá přechodová funkce - PNBS','Spojitá přechodová funkce - bílý šum');
% xlim([0 300]);

% CRA

y_PNBS = y(:);
u_PNBS = u(:);

% Vytvoření iddata objektu s vzorkovací periodou T = 1s
data_PNBS = iddata(y_PNBS, u_PNBS, T);

% Vykreslení pouze CRA analýzy
figure;
cra(data_PNBS,50); hold on; 
impulse(sys); hold on; 
plot(t_korelace,g_PNBS, 'k'); hold on; 
impulse(sysd_Tnew);
title('Korelační analýza (CRA) pro PNBS signál');
xlim([0 50]);
legend('CRA','Spojitá impulsní odezva systému','Spojitá impulsní odezva na PNBS T = 1.25 s', 'Diskrétní impulsní odezva na PNBS T = 1.25 s');

y_nahodnysignal = data_y_nahodnysignal(:);
u_nahodnysignal = data_u_nahodnysignal(:);

data_nahodnysignal = iddata(y_nahodnysignal, u_nahodnysignal, T_2);

% Vykreslení pouze CRA analýzy
figure;
cra(data_nahodnysignal,50); hold on; 
impulse(sys); hold on; 
plot(t_nahodnysignal,g_nahodnysignal, 'k'); hold on; 
impulse(sysd_Tstarsi);
title('Korelační analýza (CRA) pro bílý šum');
xlim([0 50]);
legend('CRA','Spojitá impulsní odezva systému','Spojitá impulsní odezva na bílý šum T = 6 s', 'Diskrétní impulsní odezva na bílý šum T = 6 s');

