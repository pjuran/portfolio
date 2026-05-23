function decodedPop = ga_decode(population, paramRange, nBitParam, useGray)
% ga_decode - Dekóduje binární populaci na reálné hodnoty parametrů.
%
% Syntaxe: decodedPop = ga_decode(population, paramRange, nBitParam, useGray)
%
% decodedPop: matice (nPopulation x nParam) s reálnými hodnotami parametrů

[nPopulation, totalBits] = size(population);
nParam = size(paramRange,1);
decodedPop = zeros(nPopulation, nParam);

for iParam = 1:nParam
    idx_start = (iParam-1)*nBitParam + 1;
    idx_end = iParam*nBitParam;
    
    binParam = population(:, idx_start:idx_end);
    
    if useGray
        % převod z Grayova kódu na binární
        binParam = gray2bin(binParam);
    end
    
    % binární vektor na číslo
    powersOfTwo = 2.^(nBitParam-1:-1:0)';
    intValues = binParam * powersOfTwo;
    
    % škálování na rozsah parametru
    minVal = paramRange(iParam,1);
    maxVal = paramRange(iParam,2);
    decodedPop(:, iParam) = minVal + intValues*(maxVal - minVal)/(2^nBitParam - 1);
end

end

% Pomocná funkce: převod Gray->binární
function binary = gray2bin(gray)
binary = zeros(size(gray));
binary(:,1) = gray(:,1);
for k = 2:size(gray,2)
    binary(:,k) = xor(binary(:,k-1), gray(:,k));
end
end
