function population = ga_initialize(nPopulation, nParam, nBitParam)
% ga_initialize - Vytvoří počáteční náhodnou binární populaci.
%
% Syntaxe: population = ga_initialize(nPopulation, nParam, nBitParam)
%
% population: výsledná matice populace (nPopulation x totalBits)

totalBits = nParam * nBitParam;
population = randi([0, 1], nPopulation, totalBits); % náhodná 0/1 populace
end
