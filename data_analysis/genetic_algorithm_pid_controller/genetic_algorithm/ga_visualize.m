function ga_visualize(decodedPop, bestIndividual, paramRange, gen, bestFitnessHistory)
% ga_visualize - Vizualizuje populaci a fitness během optimalizace.
%
% Syntaxe: ga_visualize(decodedPop, bestIndividual, paramRange, gen, bestFitnessHistory)
%
% decodedPop: populace dekódovaná do reálných hodnot (nPopulation x 2)
% bestIndividual: nejlepší jedinec aktuální generace [x1, x2]
% paramRange: rozsahy parametrů pro vykreslení contour plotu
% gen: aktuální generace
% bestFitnessHistory: historie nejlepší fitness podle generací

persistent figContour figFitness X Y Z;

% Poprvé inicializujeme grafy
if gen == 1
    % Graf contour plotu
    figContour = figure('Name','Rastriginova funkce - Populace');
    x = linspace(paramRange(1,1), paramRange(1,2), 100);
    y = linspace(paramRange(2,1), paramRange(2,2), 100);
    [X,Y] = meshgrid(x,y);
    Z = 20 + (X.^2 - 10*cos(2*pi*X)) + (Y.^2 - 10*cos(2*pi*Y));
    contour(X,Y,Z,30); hold on;
    xlabel('x_1'); ylabel('x_2');
    title('Populace a nejlepší jedinec');
    grid on;
    
    % % Graf fitness
    % figFitness = figure('Name','Vývoj fitness');
    % plot(NaN,NaN); % placeholder
    % xlabel('Generace');
    % ylabel('Nejlepší fitness');
    % title('Vývoj nejlepší fitness během generací');
    % grid on;
end

% Aktualizace contour plotu
figure(figContour);
cla;
contour(X,Y,Z,30); hold on;
plot(decodedPop(:,1), decodedPop(:,2), 'bo', 'MarkerFaceColor','b'); % populace
plot(bestIndividual(1), bestIndividual(2), 'rx', 'MarkerSize',12, 'LineWidth',2); % nejlepší
legend('','Jedinci','Nejlepší jedinec');
title(sprintf('Populace v generaci %d', gen));
drawnow;

% % Aktualizace fitness grafu
% figure(figFitness);
% plot(1:gen, bestFitnessHistory(1:gen), 'r-', 'LineWidth',1.5);
% xlabel('Generace');
% ylabel('Nejlepší fitness');
% title('Vývoj nejlepší fitness během generací');
% grid on;
% drawnow;

end
