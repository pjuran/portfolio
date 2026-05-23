function mutatedPop = ga_mutation(population, nMutateBits)
% ga_mutation - Náhodná bitová mutace fixního počtu bitů v populaci.
%
% Syntaxe: mutatedPop = ga_mutation(population, nMutateBits)
%
% population: populace po křížení (nPopulation x totalBits)
% nMutateBits: počet bitů, které budou změněny

[nPopulation, totalBits] = size(population);
mutatedPop = population;

for i = 1:nMutateBits
    individualIdx = randi(nPopulation);
    bitIdx = randi(totalBits);
    mutatedPop(individualIdx, bitIdx) = ~mutatedPop(individualIdx, bitIdx);
end

end
