% ga_main.m
clear; clc; close all;

%% Nastavení parametrů GA
nBitParam = 9;           % Počet bitů pro jeden parametr (volitelně změnit)
nParam = 3;               % Počet optimalizovaných parametrů (pevně 2)
nPopulation = 10;         % Velikost populace
stopGenMax = 10;         % Maximální počet generací
nElite = 1;               % Počet elitních jedinců (0 = bez elitismu)
useGray = true;           % Použít Grayův kód (true) nebo binární (false)
sizeTournament = 4;       % Velikost turnaje v selekci
pcross = 0.8;             % procento jedinců pro křížení (80 %)
nMutateBits = 50;         % Fixní počet mutovaných bitů v populaci každou generaci
genDisp = 1;

% rozsah parametru: [Kp, Ki, Kd]
paramRange = [0, 10;  % Kp
              0, 10;  % Ki  
              0, 10]; % Kd

%% Výpočet a výpis dosažitelné přesnosti parametrů
ga_precision(paramRange, nBitParam);

%% Inicializace populace
population = ga_initialize(nPopulation, nParam, nBitParam);

%% Hlavní smyčka GA
bestFitnessHistory = zeros(stopGenMax,1); % historie nejlepší fitness

for gen = 1:stopGenMax
    % Dekódování jedinců do reálných hodnot parametrů
    decodedPop = ga_decode(population, paramRange, nBitParam, useGray);
    
    % Výpočet fitness populace
    fitness = ga_fitness(decodedPop, nParam);

    % Uložení nejlepšího fitness aktuální generace
    [bestFitness, bestIdx] = min(fitness);
    bestFitnessHistory(gen) = bestFitness;
    bestIndividual = decodedPop(bestIdx,:);
    medianFitness = median(fitness);
    
    % Vizualizace aktuálního stavu populace a fitness
    if mod(gen,genDisp) == 0 || gen == 1 || gen == stopGenMax
       fprintf('%3d : ITAE (best) = %.4f <-- Kp=%.6f Ki=%.6f Kd=%.6f \n',...
           gen, bestFitnessHistory(gen), bestIndividual(1),...
           bestIndividual(2), bestIndividual(3));
    end
        
    % Výběr elitních jedinců
    eliteIndividuals = ga_elite(population, fitness, nElite);

    % Výběr nové populace pomocí tournament selekce
    matingPool = ga_selection_tournament(population, fitness, sizeTournament);
    
    % Jednobodové křížení populace
    offspring = ga_crossover(matingPool, pcross);
    
    % Bitová mutace (fixní počet bitů)
    offspringMutated = ga_mutation(offspring, nMutateBits);
    
    % Nová generace
    if nElite > 0 % vložení elitních jedinců
        offspringMutated(1:nElite, :) = eliteIndividuals;
    end
    population = offspringMutated;
end

% Výsledky optimalizace
%% vysledek optimalizace
fprintf('Optimalizace ukoncena! \n');
fprintf('Optimalni nalezene parametry PID: \n');
fprintf('Kp = %.6f \n', bestIndividual(1));
fprintf('Ki = %.6f \n', bestIndividual(2));
fprintf('Kd = %.6f \n', bestIndividual(3));
fprintf('ITAE = %.6f \n', bestFitness);
