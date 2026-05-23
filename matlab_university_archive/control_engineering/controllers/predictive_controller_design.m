% *** Prediktivni rizeni soustavy 1. radu **** 

clear;clc;close all;

sys=tf(10,[2 1]);
[y,tOut]=step(sys);
y95=max(y)*0.95;

[val, ind]=min(abs(y95-y));
t95=tOut(ind);
clear y;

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

N1 = 1; % minimální horizont
N2 = 3; % maximální horizont
Nu = 2; % ridici horizont

% g=0;
P=zeros (10,1);
Q=zeros (10,1);
G=zeros (N2-N1+1,Nu);
R=zeros (10,1);
H1=zeros (10,1);

T0=t95;
[cit,jm]=c2dm ([4],[7,1],T0)

%Diskretni parametry modelu
a1=jm (2);
b1=cit (2);

%Vypocet prediktoru
% Prvky matice G
g1=b1;
g2=b1*(1-a1);
g3=b1*((1-a1)^2+a1);

% Prvky matice R
r11=1-a1;
r12=a1;
r21=(1-a1)^2+a1;
r22=(1-a1)*a1;
r31=(1-a1)^3+2*a1*(1-a1);
r32=a1*(1-a1)^2+a1^2;

% Jacobiho matice G [3x2]
G=[g1 0; g2 g1; g3 g2];

% Pomocna matice R [3x2] 
R=[r11 r12; r21 r22; r31 r32];

% Pomocna matice [2x2]
H1=inv(G'*G);

% Inverze Hessovy matice [2x2] 
P=H1*G';

p11=P(1);
p12=P(3);
p13=P(5);

Q=P*R;

q11=Q(1);
q12=Q(3);


D=zeros(10,1);

% Zjistíme délku simulace generovaného w
N_sim = length(w);

% Prodloužení vektoru w o predikční horizont
w_extended = [w, w(end)*ones(1, 3)]; 

% Inicializace vektorů pro uložení výsledků
y = zeros(1, N_sim);
u = zeros(1, N_sim);
e = zeros(1, N_sim);
krok = 1:N_sim;

for k=1:N_sim
   y(k) = -a1*D(1) + b1*D(2);

   % Vypocet akcni veliciny
   u(k) = -q11*y(k) - q12*D(1) ...
          + p11*w_extended(k+1) + p12*w_extended(k+2) + p13*w_extended(k+3) + D(2);

   % Aktualizace zpožďovacích členů pro další krok
   D(1) = y(k);
   D(2) = u(k);
   
   e(k)=w(k)-y(k);
end

% Vykreslení výsledků
figure()

graf(5)=subplot(2,1,1);
plot(krok,y,krok,w)
grid on
legend('y(t)','w(t)')
title('Regulační pochod prediktivního regulátoru')
xlabel('Krok k');
ylabel('y(t) [-], w(t) [-]');
set(graf(5),'Ylim',[-1 7])

graf(6)=subplot(2,1,2);
plot(krok,u)
grid on
legend('u(t)')
title('Akční zásah u(t)')
xlabel('Krok k');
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

