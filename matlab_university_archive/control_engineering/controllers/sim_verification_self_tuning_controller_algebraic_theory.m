close all; clear; clc;

% --- NASTAVENÍ ---

k=3.6;     % zesílení
T1=0.35;   % časová konstanta 1
T2=1.5;    % časová konstanta 2
Tv=0.5;    % vzorkovací perioda

% Parametry dle obrázku (musí platit podmínky: 0 < alpha < 1, alpha^2 + omega^2 < 1)
alpha = 1*10^-5;  
omega = 0.01;  

% Výpočet koeficientů charakteristického polynomu D(z) = z^4 + d1*z^3 + d2*z^2 + d3*z + d4
d1 = -4*alpha;
d2 = 6*alpha^2 + omega^2;
d3 = -4*alpha^3 - 2*alpha*omega^2;
d4 = alpha^4 + alpha^2*omega^2;

% ---------------------------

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

Gs=tf(k,[T1*T2 T1+T2 1]);
Gz=c2d(Gs,Tv);

[num, den]=tfdata(Gz,'v')
a1=den(2);
a2=den(3);
b1=num(2);
b2=num(3);

c=1000*eye(4,4);
d=zeros(4,1);
theta=[0.1; 0.2; 0.1; 0.2;];
D=zeros(6,1);
krok(1)=0;

kroku=length(w);
zac=1;kon=3;
y(zac:kon)=0;
u(zac:kon)=0;
e(zac:kon)=0;
realny_cas=(zac:kroku);

ny=10^-6; lambda=0.001; r0=0.99;fi=1;
for k=kon:kroku
    krok(k)=k;
    y(k)=-a1*D(1)-a2*D(2)+b1*D(3)+b2*D(4);
    a1_pred(k)=theta(1);
    a2_pred(k)=theta(2);
    b1_pred(k)=theta(3);
    b2_pred(k)=theta(4);
    
    X = [d1 + 1 - a1_pred(k); 
         d2 + a1_pred(k) - a2_pred(k); 
         d3 + a2_pred(k); 
         d4];
    
    B=[b1_pred(k) 0 0 1; b2_pred(k) b1_pred(k) 0 a1_pred(k)-1;...
        0 b2_pred(k) b1_pred(k) a2_pred(k)-a1_pred(k); 0 0 b2_pred(k) -a2_pred(k)];
    parametry=(B)^-1*X;
    q0=parametry(1); q1=parametry(2); q2=parametry(3); p1=parametry(4);
    r0=1/(b1+b2);
    
    u(k)=r0*w(k)-q0*y(k)-q1*y(k-1)-q2*y(k-2)+(1-p1)*u(k-1)+p1*u(k-2);
    D(2)=D(1);
    D(1)=y(k);
    D(4)=D(3);
    D(3)=u(k);
    
    d(4)=d(3);
    d(3)=D(4);
    ep=y(k)-theta'*d;
    ks=d'*c*d;
    pp=(c*d/(1+ks))*ep;
    theta=theta+pp;
    if ks>0
        eps=fi-(1-fi)/ks;
        c=c-c*d*d'*c/(eps^-1+ks);
    end
    lambda=fi*(lambda+ep*ep/(1+ks));
    ny=fi*(ny+1);
    te=ep*ep/lambda;
    fi=1/(1+(1+r0)*(log(1+ks-ks/(1+ks)+ks*(ny+1)*te/(1+ks+te)/(1+ks))));
    d(2)=d(1);
    d(1)=-y(k);
    
    
    e(k)=w(k)-y(k);
end
realny_cas=realny_cas*Tv;

% Vykreslení výsledků
figure()

graf(5)=subplot(3,1,1);
plot(realny_cas,y,realny_cas,w)
grid on
legend('y(t)','w(t)')
title('Regulační pochod PID regulátoru založeného na algebraické teorii řízení')
xlabel('t [s]')
ylabel('y(t) [-], w(t) [-]');
set(graf(5),'Ylim',[-1 7])

graf(6)=subplot(3,1,2);
plot(realny_cas,u)
grid on
legend('u(t)')
title('Akční zásah u(t)')
xlabel('t [s]')
ylabel('u(t) [-]');
set(graf(6),'Ylim',[-4 6])

graf(7)=subplot(3,1,3);
plot(realny_cas,a1_pred,realny_cas,a2_pred,...
    realny_cas,b1_pred,realny_cas,b2_pred)
grid on
legend('a1','a2','b1','b2')
title('Predikce parametrů systému')
xlabel('t [s]')
ylabel('[-]');
set(graf(7),'Ylim',[-1.2 1.2])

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

