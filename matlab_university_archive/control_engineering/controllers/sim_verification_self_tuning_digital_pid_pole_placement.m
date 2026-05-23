close all; clear; clc;

% Parametry spojitého přenosu
k=3.6;     % zesílení
T1=0.35;   % časová konstanta 1
T2=1.5;    % časová konstanta 2
Tv=0.5;    % vzorkovací perioda

% Požadované póly uzavřené smyčky
lambda1=0.1; lambda2=0.2; lambda3=0.3; lambda4=0.4;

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

% Spojitý systém G(s)
Gs=tf(k,[T1*T2 T1+T2 1]);

% Diskretizace
Gz=c2d(Gs,Tv);

% Získání koeficientů modelu z diskrétního přenosu
[num, den]=tfdata(Gz,'v');
a1=den(2);
a2=den(3);
b1=num(2);
b2=num(3);

% Inicializace RLS identifikace
c=1000*eye(4);  % kovarianční matice (velká → malá počáteční jistota)
d=zeros(4,1);   % regresní vektor
theta=[0.1; 0.2; 0.1; 0.2]; % počáteční odhady parametrů

% Paměť systému: [y(k-1), y(k-2), u(k-1), u(k-2)]
D=zeros(6,1);
krok(1)=0;

% Inicializace signálů
pocet_kroku=length(w);
l_start=1; l_end=3;
y(l_start:l_end)=0;
u(l_start:l_end)=0;
e(l_start:l_end)=0;

% Časová osa
realny_cas=(l_start:pocet_kroku);

% Inicializace parametrů adaptivního identifikátoru
ny=10^-6; 
lambda=0.001; 
r0=0.99;
fi=1;

for k=l_end:pocet_kroku
    
    krok(k)=k;
    
    % Simulace reálného systému (ARX model)
    y(k) = -a1*D(1) - a2*D(2) + b1*D(3) + b2*D(4);
    
    % Uložení odhadovaných parametrů
    a1_pred(k)=theta(1);
    a2_pred(k)=theta(2);
    b1_pred(k)=theta(3);
    b2_pred(k)=theta(4);

    % Výpočet pomocných veličin pro umístění pólů
    x1 = -(lambda1 + lambda2 + lambda3 + lambda4) + 1 - a1;
    x2 = lambda1*lambda2 + lambda1*lambda3 + lambda1*lambda4 + lambda2*lambda3 + lambda2*lambda4 + lambda3*lambda4 + a1 - a2;
    x3 = -(lambda1*lambda2*lambda3 + lambda1*lambda2*lambda4 + lambda1*lambda3*lambda4 + lambda2*lambda3*lambda4) - a2;
    x4 = lambda1*lambda2*lambda3*lambda4;
    
    X=[x1;x2;x3;x4];

    % Matice B pro výpočet parametrů regulátoru
    B=[b1_pred(k) 0 b1_pred(k) 1; b2_pred(k)-b1_pred(k) -b1_pred(k) b2_pred(k) a1_pred(k)-1;...
        -b2_pred(k) b1_pred(k)-b2_pred(k) 0 a2_pred(k)-a1_pred(k); 0 b2_pred(k) 0 -a2_pred(k)];
    
    % Výpočty mezivýsledků r1 až r7 – vznikají při odvozování regulátoru
    r1=(b1_pred(k)+b2_pred(k))*(a1_pred(k)*b1_pred(k)*b2_pred(k)-a2_pred(k)*b1_pred(k)^2-b2_pred(k)^2);
    r2=a1_pred(k)*b2_pred(k)*(b1_pred(k)*(x2-x3+x4)-b2_pred(k)*x1);
    r3=a2_pred(k)*b1_pred(k)*(b2_pred(k)*x1-b1_pred(k)*(x2-x3+x4));
    r4=(b1_pred(k)+b2_pred(k))*(b1_pred(k)*x4+b2_pred(k)*(x3-x4));
    r5=b1_pred(k)*(b1_pred(k)^2*x4+b1_pred(k)*b2_pred(k)*x3+b2_pred(k)^2*x2)-b2_pred(k)^3*x1;
    r6=b1_pred(k)^2*(a2_pred(k)*x3+a1_pred(k)*x4+a2_pred(k)*x4);
    r7=b2_pred(k)*(b1_pred(k)*(a1_pred(k)*x4+a2_pred(k)*x2-x4)-b2_pred(k)*(a2_pred(k)*x1+x4));

    % Výpočet parametrů regulátoru
    q0=-(r2+r3+r4)/r1;
    q2=(r6+r7)/r1;
    gammaa=r5/r1;
    betaa=(x1+x2-x3+x4)/(b1_pred(k)+b2_pred(k));
    
    % Akční zásah
    u(k)=-((q0+betaa)*y(k)-(q0+q2)*y(k-1)+q2*y(k-2))-(gammaa-1)*u(k-1)+gammaa*u(k-2)+betaa*w(k);
    
    % Aktualizace pamětí systému
    D(2)=D(1);
    D(1)=y(k);
    D(4)=D(3);
    D(3)=u(k);
    
    d(4)=d(3);
    d(3)=D(4);
    ep = y(k) - theta'*d;          % identifikační chyba
    ks = d'*c*d;                   % zesílení
    pp = (c*d/(1+ks))*ep;          % korekce parametrů
    theta = theta + pp;            % aktualizace odhadu
    
    if ks>0
        eps=fi-(1-fi)/ks;
        c=c-c*d*d'*c/(eps^-1+ks); % update kovarianční matice
    end
    lambda=fi*(lambda+ep*ep/(1+ks));
    ny=fi*(ny+1);
    te=ep*ep/lambda;
    
    % Adaptace zapomínacího faktoru fi
    fi=1/(1+(1+r0)*(log(1+ks-ks/(1+ks)+ks*(ny+1)*te/(1+ks+te)/(1+ks))));
    d(2)=d(1);
    d(1)=-y(k);
    
    % Regulační chyba
    e(k)=w(k)-y(k);
end

realny_cas=realny_cas*Tv;

% Vykreslení výsledků
figure()

graf(5)=subplot(3,1,1);
plot(realny_cas,y,realny_cas,w)
grid on
legend('y(t)','w(t)')
title('Regulační pochod PID regulátoru založeného na metodě přiřazení pólů')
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
set(graf(6),'Ylim',[-1 3])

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
