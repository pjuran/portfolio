function ga_precision(paramRange, nBitParam)
% ga_precision - Vypíše dosažitelnou přesnost parametrů GA vzhledem k počtu bitů.
%
% Syntaxe: ga_precision(paramRange, nBitParam)
%
% paramRange: matice (nParam x 2) [min, max] rozsahů parametrů
% nBitParam:  počet bitů pro kódování jednoho parametru

nParam = size(paramRange,1);
fprintf('--- Dosažitelná přesnost parametrů ---\n');
for i = 1:nParam
    rozsah = paramRange(i,2) - paramRange(i,1);
    presnost = rozsah / (2^nBitParam - 1);
    fprintf('Parametr %d: rozsah [%g, %g], dosažitelná přesnost: %g\n',...
        i, paramRange(i,1), paramRange(i,2), presnost);
end
fprintf('--------------------------------------\n\n');
end
