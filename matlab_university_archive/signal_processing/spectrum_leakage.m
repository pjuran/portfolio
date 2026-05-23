clc;
clear;
close all;

% Vytvoření GUI okna
fig = figure('Name','Spectrum leakage','NumberTitle','off','Position',[100 100 1300 800]);

% Levý panel (nastavení)
panel = uipanel('Title','Nastavení','FontSize',12,'Position',[0.01 0.05 0.22 0.9]);

% Výběr typu spektra
bg_spectrum = uibuttongroup('Parent',panel,'Title','Spectrum','Position',[0.05 0.85 0.9 0.12]);
rb_one = uicontrol(bg_spectrum,'Style','radiobutton','String','One-sided','Position',[10 30 100 20],'HandleVisibility','off');
rb_two = uicontrol(bg_spectrum,'Style','radiobutton','String','Double-sided','Position',[10 5 100 20],'HandleVisibility','off');
bg_spectrum.SelectedObject = rb_two; % defaultně double-sided

% Výběr typu okna
uicontrol('Parent',panel,'Style','text','Position',[10 440 150 20],'String','Window:','HorizontalAlignment','left');
popup_window = uicontrol('Parent',panel,'Style','popupmenu','Position',[10 415 150 25],'String', {'None','Rect','Hamming','Hann','Blackman'});

% Výběr funkce
uicontrol('Parent',panel,'Style','text','Position',[10 385 180 20],'String','Function:','HorizontalAlignment','left');
popup_function = uicontrol('Parent',panel,'Style','popupmenu','Position',[10 360 180 25],'String', {'DC + A * cos(2*pi*Freq*k*Ts + Phi)','DC + A * sin(2*pi*Freq*k*Ts + Phi)'});

% Vstupní parametry
uicontrol('Parent',panel,'Style','text','Position',[10 330 120 20],'String','Počet period [-]:','HorizontalAlignment','left');
edit_P = uicontrol('Parent',panel,'Style','edit','Position',[10 310 120 20],'String','3');

uicontrol('Parent',panel,'Style','text','Position',[10 280 120 20],'String','Amplituda [V]:','HorizontalAlignment','left');
edit_A = uicontrol('Parent',panel,'Style','edit','Position',[10 260 120 20],'String','2');

uicontrol('Parent',panel,'Style','text','Position',[10 230 120 20],'String','Frekvence [Hz]:','HorizontalAlignment','left');
edit_Freq = uicontrol('Parent',panel,'Style','edit','Position',[10 210 120 20],'String','16');

uicontrol('Parent',panel,'Style','text','Position',[10 180 120 20],'String','Fáze [deg]:','HorizontalAlignment','left');
edit_Phi = uicontrol('Parent',panel,'Style','edit','Position',[10 160 120 20],'String','0');

uicontrol('Parent',panel,'Style','text','Position',[10 130 120 20],'String','DC složka [V]:','HorizontalAlignment','left');
edit_DC = uicontrol('Parent',panel,'Style','edit','Position',[10 110 120 20],'String','0');

uicontrol('Parent',panel,'Style','text','Position',[10 80 120 20],'String','Počet vzorků N [-]:','HorizontalAlignment','left');
edit_N = uicontrol('Parent',panel,'Style','edit','Position',[10 60 120 20],'String','64');

% Osy pro grafy
ax1 = subplot('Position',[0.30 0.68 0.30 0.25]); % Original signal
ax2 = subplot('Position',[0.68 0.68 0.30 0.25]); % Windowed signal
ax3 = subplot('Position',[0.30 0.40 0.68 0.20]); % Zoomed spojení
ax4 = subplot('Position',[0.30 0.10 0.30 0.25]); % Amplitude spectrum
ax5 = subplot('Position',[0.68 0.10 0.30 0.25]); % Phase spectrum

% Tlačítko
button = uicontrol('Parent',panel,'Style','pushbutton','String','Aktualizovat','Position',[10 20 120 30],...
    'Callback',@(src,event) plot_callback(src, event, bg_spectrum, popup_window, popup_function, edit_P, edit_A, edit_Freq, edit_Phi, edit_DC, edit_N, ax1, ax2, ax3, ax4, ax5));

% Inicializační vykreslení
plot_callback([], [], bg_spectrum, popup_window, popup_function, edit_P, edit_A, edit_Freq, edit_Phi, edit_DC, edit_N, ax1, ax2, ax3, ax4, ax5);

% ===================================================================
% FUNKCE CALLBACK
% ===================================================================
function plot_callback(~, ~, bg_spectrum, popup_window, popup_function, edit_P, edit_A, edit_Freq, edit_Phi, edit_DC, edit_N, ax1, ax2, ax3, ax4, ax5)

    % Načtení hodnot
    if isempty(bg_spectrum.SelectedObject)
        spectrum_choice = 'Double-sided';
    else
        spectrum_choice = bg_spectrum.SelectedObject.String;
    end

    window_type = popup_window.Value;
    func_type = popup_function.Value;

    P = str2double(edit_P.String);
    A = str2double(edit_A.String);
    Freq = str2double(edit_Freq.String);
    Phi = str2double(edit_Phi.String);
    DC = str2double(edit_DC.String);
    N = str2double(edit_N.String);

    % Vzorkování
    Fs = Freq * N / P;
    Ts = 1/Fs;
    t = (0:N-1) * Ts;

    % Generování signálu
    switch func_type
        case 1
            y = DC + A*cos(2*pi*Freq*t + deg2rad(Phi));
        case 2
            y = DC + A*sin(2*pi*Freq*t + deg2rad(Phi));
    end

    % Aplikace okna
    switch window_type
        case 1 % None
            w = ones(1, N);
        case 2
            w = rectwin(N)';
        case 3
            w = hamming(N)';
        case 4
            w = hann(N)';
        case 5
            w = blackman(N)';
    end
    y_win = y .* w;

    % Originální signál
    axes(ax1);
    cla(ax1);
    plot(t, y, 'k.-');
    grid on;
    xlabel('Time [s]');
    ylabel('Amplitude [V]');
    title('Original signal');

    % Windowed signál
    axes(ax2);
    cla(ax2);
    plot(t, y_win, 'r.-');
    grid on;
    xlabel('Time [s]');
    ylabel('Amplitude [V]');
    title('Windowed signal');

    % =============================================================
    % >>> SPOJENÍ Original + Windowed
    % =============================================================
    t_total = [t, t + t(end) + Ts];
    y_total = [y, y_win];

    axes(ax3);
    cla(ax3);
    plot(t_total, y_total, 'b.-');
    hold on;
    xline(t(end), '--k', 'End of Original', 'LabelVerticalAlignment', 'bottom', 'LabelHorizontalAlignment', 'left');
    hold off;
    grid on;
    xlabel('Time [s]');
    ylabel('Amplitude [V]');
    title('Original + Windowed signal');

% FFT
Y = fft(y_win);

if strcmp(spectrum_choice,'One-sided')
    f_indices = 1:floor(N/2)+1;
    Y = Y(f_indices);
    f = Fs * (f_indices-1) / N;
else
    Y = fftshift(Y);
    if mod(N,2)==0
        f = Fs * (-N/2:N/2-1) / N;
    else
        f = Fs * (-(N-1)/2:(N-1)/2) / N;
    end
end

% Výpočet spekter
mag = abs(Y) / N;
if strcmp(spectrum_choice,'One-sided')
    mag(2:end-1) = 2*mag(2:end-1);
end
phase = angle(Y); % správně bez unwrap!
phase_deg = rad2deg(phase); % fáze ve stupních

% Nastavení tolerance
tolerance = max(mag) * 1e-3;
valid_indices = mag > tolerance;

% Amplitudové spektrum
axes(ax4);
cla(ax4);
stem(f, mag, 'b-o');
grid on;
xlabel('Frequency [Hz]');
ylabel('Amplitude [V]');
title('Amplitude Spectrum');

% Fázové spektrum
axes(ax5);
cla(ax5);
stem(f(valid_indices), phase_deg(valid_indices), 'b-o');
grid on;
xlabel('Frequency [Hz]');
ylabel('Phase [deg]');
title('Phase Spectrum');

end