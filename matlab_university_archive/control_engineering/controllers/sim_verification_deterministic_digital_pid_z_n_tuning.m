% uloha 1 - pokrocile metody automatickeho rizeni 

clear; close all; clc;

k = 3.6;
T1 = 0.35;
T2 = 1.5; % 0.525 s^2 + 1.85 s + 1

sys = tf([k],[0.525 1.85 1]);
pch = step(sys, 0:0.01:20);

cas_095 = 0;
i = 1;
while pch(i) < 0.95*k
    cas_095 = cas_095 + 0.01;
    i = i + 1;
end

Tv1 = cas_095/15;
Tv2 = cas_095/8;

Tv = 0.35;

eps = 0;
sys_d.a0 = 1;
sys_d.a1 = -exp(-Tv/T2)-exp(-Tv/T1);
sys_d.a2 = exp(-Tv/T1-Tv/T2);
sys_d.b0 = k+(k*T1/(T2-T1))*exp(-Tv*eps/T1)+(k*T2/(T1-T2))*exp(-Tv*eps/T2);
sys_d.b1 = k*(-exp(-Tv/T2)-exp(-Tv/T1))+(k*T1/(T2-T1))*(-exp(-Tv*eps/T1)-exp(-Tv*eps/T1-Tv/T2))+(k*T2/(T1-T2))*(-exp(-Tv*eps/T2)-exp(-Tv*eps/T2-Tv/T1));
sys_d.b2 = k*exp(-Tv/T1-Tv/T2)+(k*T1/(T2-T1))*exp(-Tv*eps/T1-Tv/T2)+(k*T2/(T1-T2))*exp(-Tv*eps/T2-Tv/T1);
Kpk = 0;
Tk = 0;
Kp1 = (1-sys_d.a2)/sys_d.b2;
b = sys_d.b1*Kp1+sys_d.a1;
d = b^2 - 4*(sys_d.b2*Kp1+sys_d.a2);
if d < 0
    Kpk = Kp1;
    Tk = 2*pi/(acos(-b/2)/Tv);
elseif d == 0
    Kpk = Kp1;
    Tk = 2*Tv;
else
    Kpk = (sys_d.a1-sys_d.a2-1)/(sys_d.b2-sys_d.b1);
    Tk = 2*Tv;
end

Kp = 0.6*Kpk;
Ti = 0.5*Tk;
Td = 0.125*Tk;

q0 = Kp * ( 1 + (Td/Tv) + (Tv/Ti) );
q1 = -Kp * ( 1 + 2*(Td/Tv) );
q2 = Kp * (Td/Tv);

open('Uloha1_PM'); sim('Uloha1_PM');


