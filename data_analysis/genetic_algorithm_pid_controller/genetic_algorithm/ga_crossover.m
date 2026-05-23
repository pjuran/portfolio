function offspring = ga_crossover(matingPool, pcross)
% ga_crossover - Jednobodové křížení části populace dle zadaného procenta.
%
% Syntaxe: offspring = ga_crossover(matingPool, pcross)
%
% matingPool: populace po selekci (nPopulation x totalBits)
% pcross: procento jedinců, kteří se zúčastní křížení (0-1)

[nPopulation, totalBits] = size(matingPool);
offspring = matingPool; % defaultně přeneseme vše

nCross = floor((nPopulation/2) * pcross); % kolik dvojic bude kříženo
pairIdx = randperm(nPopulation, 2*nCross); % náhodné párování

for i = 1:2:2*nCross
    parent1 = matingPool(pairIdx(i), :);
    parent2 = matingPool(pairIdx(i+1), :);
    
    crossPoint = randi([1, totalBits-1]);
    
    offspring(pairIdx(i), :)   = [parent1(1:crossPoint), parent2(crossPoint+1:end)];
    offspring(pairIdx(i+1), :) = [parent2(1:crossPoint), parent1(crossPoint+1:end)];
end

end
