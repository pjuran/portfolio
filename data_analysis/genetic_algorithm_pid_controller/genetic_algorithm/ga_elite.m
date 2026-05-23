function eliteIndividuals = ga_elite(population, fitness, nElite)
% ga_elite - Vybere elitní jedince z populace.
%
% Syntaxe: eliteIndividuals = ga_elite(population, fitness, nElite)
%
% population: matice populace (nPopulation x totalBits)
% fitness:    fitness hodnoty jedinců
% nElite:     počet elitních jedinců k výběru

if nElite > 0
    [~, sortedIdx] = sort(fitness);
    eliteIndividuals = population(sortedIdx(1:nElite), :);
else
    eliteIndividuals = [];
end

end
