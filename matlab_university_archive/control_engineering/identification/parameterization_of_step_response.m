%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
%                           STREJCOVA METODA
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%

close all; clear; clc;
load('prech_5')
t = [0:1:80];
y_prumer = (y1+y2+y3)./(0.5+0.75+1);
y_prumer_normovane = y_prumer./y_prumer(end);

% Hodnoty ze strejcovy metody
T1_Strejcova_metoda = 11.1263879;
T2_Strejcova_metoda = 5.98599669;

% Vykresleni 
plot(t,y_prumer_normovane,'k');
hold on;
sys_strej = tf([1],[conv([T1_Strejcova_metoda 1],[T2_Strejcova_metoda 1])]);
step(sys_strej,'r--');

legend('Normovana data', 'Strejcova metoda')

%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
%                           NUMERICKE METODY
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
%                           NEWTONOVA METODA
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%

yin = 0.264645535;   
tin = 8;      
eps = 1e-4;      
tk_newton = 0.22;     
i_n = 0;         
chyba = eps;      
history = tk_newton;     

f = @(t) 1 - 0.236806178 - (1 + t) .* t.^(t./(1 - t));
fder = @(t) -t.^(t./(1 - t)) .* ((2 .* (1 - t) + (1 + t) .* log(t)) ./ (1 - t).^2);

while (chyba >= eps)
    tk1 = tk_newton - f(tk_newton) / fder(tk_newton);
    i_n = i_n + 1;               
    chyba = abs(tk1 - tk_newton);      
    tk_newton = tk1;                    
    history(end + 1) = tk_newton;        

    if tk_newton <= 0 || tk_newton >= 1
        error('Hodnota tau se dostala mimo povolený rozsah');
    end
end

T1_newton = (tin * (1 - 1 / tk_newton)) / log(tk_newton);
T2_newton = (tin * (tk_newton - 1)) / log(tk_newton);

sys_newton = tf([1], conv([T1_newton 1], [T2_newton 1]));
hold on;
step(sys_newton);

%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
%                           GRADIENTNI METODA
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%

T1_GRAD = 11.1263879;  
T2_GRAD = 5.98599669; 
lambda = 0.5;     
epsilon = 0.0001; 

iteration = 1;
max_iterations = 1000;
converged = false;

T1_history = zeros(max_iterations, 1);
T2_history = zeros(max_iterations, 1);
f_history = zeros(max_iterations, 1);

while ~converged && iteration <= max_iterations
    T1_history(iteration) = T1_GRAD;
    T2_history(iteration) = T2_GRAD;
    
    f = 0;
    for j = 1:length(t)
        f = f + (1 - (T1_GRAD/(T1_GRAD-T2_GRAD))*exp(-t(j)/T1_GRAD) + (T2_GRAD/(T1_GRAD-T2_GRAD))*exp(-t(j)/T2_GRAD) - y_prumer_normovane(j)/max(y_prumer_normovane))^2;
    end
    f_history(iteration) = f;
    
    df_dT1 = 0;
    df_dT2 = 0;
    
    for j = 1:length(t)
        h = 1 - (T1_GRAD/(T1_GRAD-T2_GRAD))*exp(-t(j)/T1_GRAD) + (T2_GRAD/(T1_GRAD-T2_GRAD))*exp(-t(j)/T2_GRAD) - y_prumer_normovane(j)/max(y_prumer_normovane);
        
        term1_T1 = (T2_GRAD/((T1_GRAD-T2_GRAD)^2)) * (exp(-t(j)/T2_GRAD) - exp(-t(j)/T1_GRAD));
        term2_T1 = (t(j)/(T1_GRAD*(T1_GRAD-T2_GRAD))) * exp(-t(j)/T1_GRAD);
        df_dT1 = df_dT1 + 2*h * (term1_T1 - term2_T1);
        
        term1_T2 = (T1_GRAD/((T1_GRAD-T2_GRAD)^2)) * (exp(-t(j)/T1_GRAD) - exp(-t(j)/T2_GRAD));
        term2_T2 = (t(j)/(T2_GRAD*(T1_GRAD-T2_GRAD))) * exp(-t(j)/T2_GRAD);
        df_dT2 = df_dT2 + 2*h * (term1_T2 - term2_T2);
    end
    
    T1_new = T1_GRAD - lambda * df_dT1;
    T2_new = T2_GRAD - lambda * df_dT2;
    
    f_new = 0;
    for j = 1:length(t)
        f_new = f_new + (1 - (T1_new/(T1_new-T2_new))*exp(-t(j)/T1_new) + (T2_new/(T1_new-T2_new))*exp(-t(j)/T2_new) - y_prumer_normovane(j)/max(y_prumer_normovane))^2;
    end
    
    if f_new < f
        T1_GRAD = T1_new;
        T2_GRAD = T2_new;
    else
        lambda = lambda / 10;
    end
    
    if abs(f_new - f) < epsilon
        converged = true;
    end
    
    iteration = iteration + 1;
end

T1_history = T1_history(1:iteration-1);
T2_history = T2_history(1:iteration-1);
f_history = f_history(1:iteration-1);

sys_grad = tf([1], conv([T1_GRAD 1], [T2_GRAD 1]));
hold on;
step(sys_grad);

%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
%                           GAUSSOVA-NEWTONOVA METODA
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%

T1_Gaussnewton = 11.1263879;  
T2_Gaussnewton = 5.98599669; 
P = [T1_Gaussnewton; T2_Gaussnewton];    

lambda = 0.5;      
epsilon = 1e-4;   
max_iterations = 100;

P_history = zeros(2, max_iterations);
S_history = zeros(max_iterations, 1);

iteration = 1;
converged = false;

while ~converged && iteration <= max_iterations
    P_history(:, iteration) = P;
    T1_Gaussnewton = P(1);
    T2_Gaussnewton = P(2);
    
    q = zeros(length(t), 1);
    for i = 1:length(t)
        model_value = 1 - (T1_Gaussnewton/(T1_Gaussnewton-T2_Gaussnewton))*exp(-t(i)/T1_Gaussnewton) + (T2_Gaussnewton/(T1_Gaussnewton-T2_Gaussnewton))*exp(-t(i)/T2_Gaussnewton);
        q(i) = model_value - y_prumer_normovane(i);
    end
    
    S = sum(q.^2);
    S_history(iteration) = S;
    
    J = zeros(length(t), 2);
    for i = 1:length(t)
        term1_T1 = (T2_Gaussnewton/((T1_Gaussnewton-T2_Gaussnewton)^2)) * (exp(-t(i)/T2_Gaussnewton) - exp(-t(i)/T1_Gaussnewton));
        term2_T1 = (t(i)/(T1_Gaussnewton*(T1_Gaussnewton-T2_Gaussnewton))) * exp(-t(i)/T1_Gaussnewton);
        J(i, 1) = term1_T1 - term2_T1;
        
        term1_T2 = (T1_Gaussnewton/((T1_Gaussnewton-T2_Gaussnewton)^2)) * (exp(-t(i)/T1_Gaussnewton) - exp(-t(i)/T2_Gaussnewton));
        term2_T2 = (t(i)/(T2_Gaussnewton*(T1_Gaussnewton-T2_Gaussnewton))) * exp(-t(i)/T2_Gaussnewton);
        J(i, 2) = term1_T2 - term2_T2;
    end
    
    JTJ = J' * J;
    JTq = J' * q;
    dP = inv(JTJ) * JTq;
    
    P_new = P - lambda * dP;
    
    T1_new = P_new(1);
    T2_new = P_new(2);
    q_new = zeros(length(t), 1);
    
    for i = 1:length(t)
        model_value = 1 - (T1_new/(T1_new-T2_new))*exp(-t(i)/T1_new) + (T2_new/(T1_new-T2_new))*exp(-t(i)/T2_new);
        q_new(i) = model_value - y_prumer_normovane(i);
    end
    
    S_new = sum(q_new.^2);
    
    if S_new < S
        P = P_new;
        lambda = min(1, lambda * 2);
    else
        lambda = lambda / 2;
        
        if lambda < 1e-6
            converged = true;
        end
        
        iteration = iteration - 1;
    end
   
    if iteration > 1 && abs(S_history(iteration) - S_history(max(1, iteration-1))) < epsilon
        converged = true;
    end
    
    iteration = iteration + 1;
end

P_history = P_history(:, 1:iteration-1);
S_history = S_history(1:iteration-1);

T1_final_Gaussnewton = P(1);
T2_final_Gaussnewton = P(2);
sys_final = tf([1], conv([T1_final_Gaussnewton 1], [T2_final_Gaussnewton 1]));
hold on;
step(sys_final, 'g-.'); 



