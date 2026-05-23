function matingPool = ga_selection_tournament(population, fitness, sizeTournament)
% ga_selection_tournament - Tournament selekce populace.
%
% Syntaxe: matingPool = ga_selection_tournament(population, fitness, sizeTournament)
%
% population: matice populace (nPopulation x totalBits)
% fitness: fitness hodnoty populace
% sizeTournament: velikost turnaje

[nPopulation, totalBits] = size(population);
matingPool = zeros(size(population));

for i = 1:nPopulation
    competitors = randi(nPopulation, [sizeTournament, 1]);
    [~, bestIdxLocal] = min(fitness(competitors));
    winnerIdx = competitors(bestIdxLocal);
    
    matingPool(i, :) = population(winnerIdx, :);
end

end
