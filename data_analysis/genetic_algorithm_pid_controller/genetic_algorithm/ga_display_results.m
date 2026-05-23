function ga_display_results(gen, bestFitness, bestIndividual, medianFitness)
% ga_display_results - Vypíše aktuální výsledky GA.
%
% Syntaxe: ga_display_results(gen, bestFitness, bestIndividual)
%
% gen: aktuální generace
% bestFitness: nejlepší fitness v generaci
% bestIndividual: vektor nejlepších parametrů

fprintf('Gen %4d: Best fitness = %10.7f | ', gen, bestFitness);
fprintf('Median = %10.7f | ', medianFitness);
fprintf('[ %9.6f ', bestIndividual);
fprintf(']\n');

end
