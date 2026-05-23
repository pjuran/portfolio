%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
% Vypocet parametru PID regulatoru metodou pozadovaneho modelu
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%

% Koreny
r = roots([1 2 1])

%Volba periody T
T=1.2;

%Regulovana soustava parametry
k=2; T1=1; T2=1;
T2c=T2+T/2;

%Urceni parametru spojiteho regulatoru (PID)
Tw=T1+T2c;
Ti=T1+T2c
Td=(T1*T2c)/(T1+T2c)
kp=Ti/(k*Tw)

%Diskretizace regulatoru (ZOBD metoda)
q0=kp+kp*T/Ti+kp*Td/T;
q1=-kp-2*kp*Td/T;
q2=kp*Td/T;