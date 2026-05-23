close all; clc; clear;

% --- NASTAVENÍ ---

k=3.6;     % zesílení
T1=0.35;   % časová konstanta 1
T2=1.5;    % časová konstanta 2
Tv=0.5;    % vzorkovací perioda

e_min=0.01;
kappa1=0.3;

% Generování vektoru žádané hodnoty w(k)
w = [];
w = [w 2*ones(1,25)]; % 2
w = [w 4]; % Skokova zmena do 4
w = [w 4*ones(1,25)]; % 4
w = [w 2]; % Skokova zmena do 2
w = [w 2*ones(1,25)]; % 2
w = [w 6]; % Skokova zmena do 6
w = [w 6*ones(1,25)]; % 6
w = [w 2]; % Skokova zmena do 2
w = [w 2*ones(1,25)]; % 2
w = [w linspace(2,4,50)]; % Rampa do 4 (50 kroku)
w = [w 4*ones(1,25)]; % 4
w = [w linspace(4,2,50)]; % Rampa do 2 (50 kroku)
w = [w 2*ones(1,25)]; % 2

%--------------------------------
L=0.07;   %L musí být v rozmezí (0.03<L<0.1)
if(L<0.03 | L>0.1)
    disp('L není ve správném intervalu')
    return
end

%------------------------------druhy rad ----------------------
Gs=tf(k,[T1*T2 T1+T2 1]);
Gz=c2d(Gs,Tv);
[num, den]=tfdata(Gz,'v');
a0=den(1);
a1=den(2);
a2=den(3);
b0=num(1);
b1=num(2);
b2=num(3);

kroku=length(w);

% Musím začít až na 5, protože rovnice potřebuje e(i-4)
zac=1; kon=5;

% Inicializace vektorů
y(zac:kon)=0;
u(zac:kon)=0;
e(zac:kon)=0;
realny_cas=(zac:kroku);

K_ref=0.7;
tau_e(zac:kon)=1;
tau_v(zac:kon)=1;
r_0(zac:kon)=0.1*k;
wl(zac:kon)=0;
de(zac:kon)=0;
d2e(zac:kon)=0;
r_1(zac:kon)=0;
r_2(zac:kon)=0;
h(zac:kon)=0;

for i= kon:kroku
    % Rovnice systému
    y(i)=-a1*y(i-1)-a2*y(i-2)+b1*u(i-1)+b2*u(i-2);
    
    % Referenční model
    wl(i)=wl(i-1)+0.5*(w(i)-wl(i-1));
    
    % Odchylky a derivace
    e(i)=wl(i)-y(i);
    de(i)=e(i)-e(i-1);
    d2e(i)=e(i)-2*e(i-1)+e(i-2);
    
    % Pomocné parametry adaptace
    tau_e(i)=L*sign(abs(e(i))-tau_e(i-1)*abs(de(i)))+tau_e(i-1);
    tau_v(i)=L*sign(abs(de(i))-tau_v(i-1)*abs(d2e(i)))+tau_v(i-1);
    
    h(i)=L*h(i-1)*sign(abs(d2e(i))-h(i-1)*abs(de(i)))+h(i-1);

    if abs(e(i))>=e_min
        % Část 1: e(k) - 2e(k-2) + e(k-4)
        term1 = e(i) - 2*e(i-2) + e(i-4);
        
        % Část 2: e(k-1) + e(k-3)
        term2 = e(i-1) + e(i-3);
        
        % Samotný výpočet r0
        % r0(k) = L*h(k)*r0(k-1) * [kappa1 + sign(term1)*sign(term2)] + r0(k-1)
        adapt_factor = kappa1 + sign(term1) * sign(term2);
        r_0(i) = L * h(i) * r_0(i-1) * adapt_factor + r_0(i-1);
        
    else
        r_0(i)=r_0(i-1);
    end
    
    r_1(i)=tau_e(i);      
    r_2(i)=tau_e(i)*tau_v(i);
    
    % Výpočet akčního zásahu
    u(i)=u(i-1)+r_0(i)*(e(i)+r_1(i)*de(i)+r_2(i)*d2e(i));
end
realny_cas=realny_cas*Tv;

% Vykreslení výsledků
figure()

graf(5)=subplot(2,1,1);
plot(realny_cas,y,realny_cas,w)
grid on
legend('y(t)','w(t)')
title('Regulační pochod PID regulátoru - Maršíkův adaptivní regulátor')
xlabel('t [s]')
ylabel('y(t) [-], w(t) [-]');
set(graf(5),'Ylim',[-1 7])

graf(6)=subplot(2,1,2);
plot(realny_cas,u)
grid on
legend('u(t)')
title('Akční zásah u(t)')
xlabel('t [s]')
ylabel('u(t) [-]');
set(graf(6),'Ylim',[-4 6])

% Kvalita regulace

% Usek 
k1 = 12.5;
k2 = 26;

% S_y
Sy = 1/(k2 - k1 + 1) * sum(e(k1:k2).^2);

du = [0, diff(u)];  
% S_u
Su = 1/(k2 - k1 + 1) * sum( du(k1:k2).^2 );

fprintf('Sy = %g \n', Sy);
fprintf('Su = %g \n', Su);



