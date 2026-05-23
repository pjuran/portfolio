clear all ; clc; close all;

u = [2 3 3 2 1] % vstup 
g = [1 1 2] % impulsni odezva

length_u = length(u)
length_g = length(g)
y = [zeros(1,15)] % vystup
length(u)-length(g)
u1 = [u,zeros(1,15-length(u))]
g1 = [g,zeros(1,length(u1)-length(g))]

for n=1:(length_u+length_g-1)
    for k=1:n
        y(n) = y(n)+ u1(k)*g1(n-k+1);
    end
end

conv_matlab=conv(u,g)
conv_matlab_zero = [conv_matlab,zeros(1,15-length(conv_matlab))]

subplot(4,1,1)
stem(g1,'filled','red')
grid on
title(['Impulsni odezva g(n)= [', num2str(g1, '%d '),']']);
xlabel('n(-)');ylabel('h(n)');

subplot(4,1,2)
stem(u1,'filled','blue')
grid on
title(['Vstupni signal u(n)= [', num2str(u1, '%d '),']']);
xlabel('n(-)');ylabel('u(n)');

subplot(4,1,3)
stem(conv_matlab_zero,'filled','green')
grid on
title(['Funkce CONV: Vystupni signal y(n)= [', num2str(conv_matlab_zero, '%d '),']']);
xlabel('n(-)');ylabel('y(n)');
yticks(0:2:max(conv_matlab_zero));

subplot(4,1,4)
stem(y,'filled','black')
grid on
title(['Algoritmus vypoctu vystupniho signalu y(n)= [', num2str(y, '%d '),']']);
xlabel('n(-)');ylabel('y(n)');
yticks(0:2:max(y));
