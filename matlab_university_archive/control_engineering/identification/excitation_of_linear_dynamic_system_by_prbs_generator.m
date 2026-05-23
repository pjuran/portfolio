
%% Perioda 6 sekund
clc; clear; close all;
T = 6; %perioda vzorkovani (cas ustaleni/10 vzorku prechodove charakteristiky)
n = 6;
N = (2^n)-1; % pocet vzorku
sys = tf(3,[2 9 1]);

f = 0:0.0001:0.5;
% f = 0.5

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

% limitni hodnota pro f = 0 jen pro T = 6 s
Sg_f(f == 0) = 6 

Sg_fsmax = Sg_f ./ 6;

%plot(f,Ss_Ssmax);
%hold on;
%plot(f, Sg_fsmax);

% Diskretizace systemu 
sysd = c2d(sys,T);
set(sysd,'Variable','z^-1');
sysd
[b,a]=tfdata(sysd,'v');

% PNBS
d = zeros(4,1); k_bit = 1; Bity = [];
for p= 1:n
Bity = [Bity,round(rand())];
end


for k = 1:((2^n)-1)*5
    t(k) =k;
    u(k) = Bity(end);     
    if k==1
        d(1)= 0; d(3) = 0; d(2) = 0; d(4) = 0;
    elseif k==2
        d(2) = 0; d(4) = 0; d(1)= y(k-1); d(3) = u(k-1); 
    else
        d(1)= y(k-1); d(3) = u(k-1); d(2) = y(k-2); d(4) = u(k-2);
    end
    % Diferencni rovnice
    y(k) = -a(2)*d(1)-a(3)*d(2)+b(2)*d(3)+b(3)*d(4);
    
    Bity=[xor(Bity(k_bit),Bity(end)),Bity(1:length(Bity)-1)]; 
end


% Vykresleni prubehu PNBS
plot(t,y,'k')
xlim([0 315])
xlabel('Time [s]')
ylabel('u(k) | y(k)')
hold on 
stairs(t,u)

op = 0:(2^n)-1:((2^n)-1)*5;
opy = 2*ones(1,length(op));
stem(op,opy,'r','LineWidth',1)

T_max= max(3./(roots([2 9 1])*-1));

Podminka1 = sprintf('[ Δt ] | %.2f < %.2f | [ 0.314 * T_max ]', delta_t, 0.314*T_max);
Podminka2 = sprintf('[ N*Δt ] | %.2f > %.2f | [ 12.56 * T_max ]', N*delta_t, 12.56*T_max);

disp(Podminka1); disp(Podminka2);

%% Upravena perioda 

clc; clear; close all;
T = 1.15; %perioda vzorkovani 
n = 6;
N = (2^n)-1; % pocet vzorku

f = 0:0.0001:0.5;
%f = 0.5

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
    .* (1 - cos(2 * pi .* f(nonzero_idx) * delta_t))

% Limitni hodnota pro f = 0
Sg_f(f == 0) = (281474976710656*a^2*delta_t*pi^2)/2778046668940015 %1.8840;

Sg_fsmax = Sg_f ./ Sg_f(f == 0)

plot(f,Ss_Ssmax);
hold on;
plot(f, Sg_fsmax);

sys = tf(3,[2 9 1]);

% Diskretizace
sysd = c2d(sys,T);
set(sysd,'Variable','z^-1');
sysd
[b,a]=tfdata(sysd,'v');

% PNBS
d = zeros(4,1);
k_bit = 1; 
Bity = [];
for p= 1:n
Bity = [Bity,round(rand())];
end

for k = 1:((2^n)-1)*5
    t(k) =k;
    u(k) = Bity(end);     
    if k==1
        d(1)= 0; d(3) = 0; d(2) = 0; d(4) = 0;
    elseif k  ==2
        d(2) = 0; d(4) = 0; d(1)= y(k-1); d(3) = u(k-1); 
    else
        d(1)= y(k-1); d(3) = u(k-1); d(2) = y(k-2); d(4) = u(k-2);
    end
    % Diferencni rovnice
    y(k) = -a(2)*d(1)-a(3)*d(2)+b(2)*d(3)+b(3)*d(4);
    
    Bity=[xor(Bity(k_bit),Bity(end)),Bity(1:length(Bity)-1)]; 
end

% Vykresleni prubehu PNBS
plot(t,y,'k')
xlim([0 315])
xlabel('Time [s]')
ylabel('u(k),y(k)')
hold on 
stairs(t,u)

op = 0:(2^n)-1:((2^n)-1)*5;
opy = 2*ones(1,length(op));
stem(op,opy,'r','LineWidth',1)

T_max= max(3./(roots([2 9 1])*-1));

Podminka1 = sprintf('[ Δt ] | %.2f < %.2f | [ 0.314 * T_max ]', delta_t, 0.314*T_max);
Podminka2 = sprintf('[ N*Δt ] | %.2f > %.2f | [ 12.56 * T_max ]', N*delta_t, 12.56*T_max);

disp(Podminka1); disp(Podminka2);
