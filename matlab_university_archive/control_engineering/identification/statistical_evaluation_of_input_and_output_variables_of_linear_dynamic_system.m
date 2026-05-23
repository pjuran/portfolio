% uloha 3

clc; clear; close all;

% definovani zakladnich promennych a parametru

T = 6; %perioda vzorkovani (cas ustaleni/10 vzorku prechodove charakteristiky)
N = 250; % pocet vzorku

strednihodnota_u = 0;
strednihodnota_y = 0;
rozptyl_u = 0;
rozptyl_y = 0;
C_u_y = 0;

% otevru simulaci a spustim 

open('uloha3_is_simulink'); sim('uloha3_is_simulink');

% priprava dat z ToWorkspace

u = ans.Vstupni_velicina_u;
y = ans.Vystupni_velicina_y;
cas_u = u.Time;
data_u = u.Data;

cas_y = y.Time;
data_y = y.Data;

% vypocet stredni hodnoty a rozptylu pro u a y

for i = 1:N
    strednihodnota_u = strednihodnota_u + 1/N *(data_u(i));
    strednihodnota_y = strednihodnota_y + 1/N *(data_y(i));
    rozptyl_u = rozptyl_u + 1/N * ( (data_u(i)-strednihodnota_u)^2 );
    rozptyl_y = rozptyl_y + 1/N * ( (data_y(i)-strednihodnota_y)^2 );
    
    C_u_y = C_u_y + 1/N * ((data_u(i)-strednihodnota_u)*(data_y(i)-strednihodnota_y));
end

% vypocet smerodatne odchylky pro u a y

sm_odch_u = sqrt(rozptyl_u);
sm_odch_y = sqrt(rozptyl_y);

% vypocet koeficietu korelace r(u,y) a kovariacni matice C(x)

koef_korelace_r = C_u_y / (sm_odch_u*sm_odch_y);

kov_matice_Cx = [sm_odch_u^2, C_u_y;
                C_u_y, sm_odch_y^2]; 

% buildin funkce v matlabu "cov" pro vypocet kovariacni matice 
            
kov_matice_Cx_buildin = cov(data_u,data_y);

% vypocet autokorelacni funkce a vzajemna korelacni funkce

m = round(0.1 * N); % m <= 0.1N
t = (0:m)*T

Ruu = zeros(m,1);
Ryy = zeros(m,1);
Ruy = zeros(m,1);
Ryu = zeros(m,1);

% pro i=0 
suma_u = 0;
suma_y = 0;
suma_uy = 0;
suma_yu = 0;
for k = 1:N
    suma_u = suma_u + data_u(k) * data_u(k);
    suma_y = suma_y + data_y(k) * data_y(k);
    suma_uy = suma_uy + data_u(k) * data_y(k);
    suma_yu = suma_yu + data_y(k) * data_u(k);
end
Ruu(1) = suma_u / N;
Ryy(1) = suma_y / N;
Ruy(1) = suma_uy / N;
Ryu(1) = suma_yu / N;

% pro i=1,2,...,m
for i = 1:m 
    suma_u = 0;
    suma_y = 0;
    suma_uy = 0;
    suma_yu = 0;
    
    for k = 1:(N - i)
         suma_u = suma_u + data_u(k) * data_u(k + i);
         suma_y = suma_y + data_y(k) * data_y(k + i);
         suma_uy = suma_uy + data_u(k) * data_y(k+i);
         suma_yu = suma_yu + data_y(k) * data_u(k+i);
    end
    Ruu(i + 1) = suma_u / (N - i);
    Ryy(i + 1) = suma_y / (N - i);
    Ruy(i + 1) = suma_uy / (N - i);
    Ryu(i + 1) = suma_yu / (N - i);
end

% sestrojeni grafu a vizualizace v subplotu 

figure;

subplot(2, 2, 1);  
plot(t, Ruu, 'k', 'LineWidth',0.5); 
title('Autokorelační funkce R_u_u');
xlabel('Čas [ s ]');
ylabel('R_u_u');

subplot(2, 2, 2);
plot(t, Ryy, 'g', 'LineWidth',0.5);  
title('Autokorelační funkce R_y_y');
xlabel('Čas [ s ]');
ylabel('R_y_y');

subplot(2, 2, 3);
plot(t, Ruy, 'b', 'LineWidth',0.5);  
title('Vzájemná korelační funkce R_u_y');
xlabel('Čas [ s ]');
ylabel('R_u_y');

subplot(2, 2, 4);
plot(t, Ryu, 'r', 'LineWidth',0.5); 
title('Vzájemná korelační funkce R_y_u');
xlabel('Čas [ s ]');
ylabel('R_y_u');





