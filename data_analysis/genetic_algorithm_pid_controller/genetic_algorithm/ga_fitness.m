function fitness = ga_fitness(decodedPop, nParam)
% ga_fitness - Výpočet fitness populace pomocí Rastriginovy funkce.
%
% Syntaxe: fitness = ga_fitness(decodedPop)
%
% decodedPop: matice (nPopulation x nParam) reálných hodnot parametrů
% fitness:    sloupcový vektor fitness hodnot (nižší fitness = lepší řešení)

A = 10; % konstanta Rastriginovy funkce

fitness = A * nParam + sum(decodedPop.^2 - A*cos(2*pi*decodedPop), 2);

end
