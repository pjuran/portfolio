% uloha 6 

clc; close all; clear

% nacteni dat ze souboru
load('data5');

% vykresleni dat ze souboru data5.mat
figure;
plot(t,u,'k'); hold on;
plot(t,y,'r','LineWidth',1.5); legend('Vstupní veličina u(t)','Výstupní veličina y(t)');
xlabel('Čas [s]');
ylabel('Vstupní veličina u(t), výstupní veličina y(t)');
legend('Vstupní veličina u(t)', 'Výstupní veličina y(t)');

% Parametrizace dynamického modelu jednorázovou a rekurzivní metodou nejmenších čtverců
% ARX MODEL ------------------------------------------------------------ 1)

N = length(y);

y_new = y(3:N);
F = [-y(2:(N-1)) -y(1:(N-2)) u(2:(N-1)) u(1:(N-2))];

% vypocet parametru 
teta = inv(F'*F)*F'*y_new

% vypocet parametru dle funkce v matlabu 
ARX_model = arx([y, u], [2, 2, 1]);

% porovnání vypočtených parametrů s reálným výstupem

figure;
y_f = filter([teta(3) teta(4)], [1 teta(1) teta(2)], u);
plot(t,y,'k','LineWidth',0.8); hold on;
plot(t,y_f,'r--','LineWidth',0.8);
ylabel('Výtupní veličina y(t)');
legend('Výstupní veličina y(t)', 'Výstupní veličina y(t) - identifikované parmaetry');
% RARX MODEL ----------------------------------------------------------- 2)

% 1. rekurzivni metoda - metoda nejmensich ctvercu 

e1_rekurzivni = [zeros(2,1)];
C1_rekurzivni = eye(4)*10^3;
H1_rekurzivni = [0;0;0;0];
H1parametry_rekurzivni = [zeros(2,4)]
for k=3:N
fi1_rekurzivni = [-y(k-1);-y(k-2);u(k-1);u(k-2)];
e1_rekurzivni(k,:) = y(k) - fi1_rekurzivni'*H1_rekurzivni;
C1_rekurzivni = C1_rekurzivni - (C1_rekurzivni*fi1_rekurzivni*fi1_rekurzivni'*C1_rekurzivni)/(1+fi1_rekurzivni'*C1_rekurzivni*fi1_rekurzivni);
H1_rekurzivni = H1_rekurzivni + C1_rekurzivni*fi1_rekurzivni*e1_rekurzivni(k);
H1parametry_rekurzivni = [H1parametry_rekurzivni;H1_rekurzivni'];
end

%rarx model built-in funkce v matlabu 
[parametry,vystup] = rarx([y,u],[2 2 1],'ff',1,[0,0,0,0],eye(4)*10^3)

% parametry

%vykresleni parametru

figure;
plot(t,H1parametry_rekurzivni,'r--')
hold on
plot(parametry)
xlim([0 15])
xlabel('Čas [s]')
ylabel('Parametery [-]')

legend('a_1 - metoda RARX model','a_2 - metoda RARX model','b_1 - metoda RARX model','b_2 - metoda RARX model','a_1 - RARX','a_2 - RARX','b_1 - RARX','b_2- RARX');

% vystup

figure;
plot(t,vystup,'r--'); hold on;
plot(t,y,'k');
xlim([0,20]);
xlabel('Čas [s]');
ylabel('y [-]');
legend('Výstupní veličina y - RARX','Výstupní veličina y');

% chyba

% vykresleni chyby
figure;
plot(t,y-vystup,'r--'); hold on;
plot(t,e1_rekurzivni,'k');
xlim([0,15]);
legend('Chyba e - RARX','Chyba e - RARX metoda');
xlabel('Čas [s]');
ylabel('Chyba e [-]');
