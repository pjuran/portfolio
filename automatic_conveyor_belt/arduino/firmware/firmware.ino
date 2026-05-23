/*
 * Firmware pro Arduino DUE (SAM3X8E) – řízení serv a krokového motoru
 * dopravníkového pásu pro třídění matic M8/M10/M12.
 *
 * Serva:   standardní Servo.h (na DUE bez konfliktu s timery)
 * Stepper: TC2 Channel 0 (TC6) – hardwarový timer pro přesné pulzy
 *
 * Komunikace: USB Serial (Programming port) 115200 baud
 *
 * Příkazy:
 *   SORT M8   – aktivuje serva pro M8 (doprava), auto-reset po SORT_DURATION
 *   SORT M10  – aktivuje serva pro M10 (doleva), auto-reset po SORT_DURATION
 *   SORT M12  – M12 jde rovně (serva zůstanou v defaultu)
 *   RESET     – manuální reset serv do výchozí polohy
 *   START     – spustí krokový motor
 *   STOP      – zastaví krokový motor
 *   SPEED xxx – nastaví frekvenci kroků v Hz (výchozí 2000)
 *   STATUS    – vrátí stav systému
 *
 * Odpovědi:
 *   OK <příkaz>        – příkaz přijat
 *   DONE <typ>         – třídění dokončeno, serva resetována
 *   ERROR <zpráva>     – chyba
 *
 * Zapojení:
 *   Servo 1      → D9  (třídění M8, klapka doprava)
 *   Servo 2      → D10 (třídění M10, klapka doleva)
 *   Stepper STEP → D5
 *   Stepper DIR  → D6
 *   Stepper EN   → D7
 *
 *   POZOR: DUE je 3.3V logika! Ověřte kompatibilitu driveru a serv.
 *   Serva napájet externím 5–6V zdrojem, GND propojit s Arduino GND!
 */

#include <Servo.h>

// ──── Piny ────────────────────────────────────────────
const int SERVO1_PIN  = 9;
const int SERVO2_PIN  = 10;
const int STEP_PIN    = 5;
const int DIR_PIN     = 6;
const int ENABLE_PIN  = 7;

// ──── Úhly serv (stupně, standardní Servo.h) ────────
const int S1_CLOSED = 50;
const int S1_OPEN   = 135;
const int S2_CLOSED = 110;
const int S2_OPEN   = 30;

// ──── Časování třídění ────────────────────────────────
const unsigned long SORT_DURATION_MS = 1000;

// ──── Stepper výchozí rychlost ───────────────────────
const int DEFAULT_STEP_HZ = 1000;

// ──── Timer ──────────────────────────────────────────
// TC2 Channel 0 = TC6, clock = MCK/32 = 84MHz/32 = 2 625 000 Hz
// ISR přepíná STEP pin → step freq = TIMER_CLK / (2 * RC)
#define TIMER_CLK 2625000UL

// ──── Globální stav ──────────────────────────────────
Servo servo1;
Servo servo2;
bool servo1_ok = false;
bool servo2_ok = false;

volatile bool beltRunning = false;
volatile bool stepState   = false;
bool sorting = false;
unsigned long sortStartTime = 0;
String currentSortType = "";
volatile uint32_t stepperRC = 0;
volatile uint32_t stepCount = 0;

// ──── Setup ──────────────────────────────────────────

void setup() {
    Serial.begin(115200);
    while (!Serial) { ; }

    servo1_ok = (servo1.attach(SERVO1_PIN) != 255);
    servo2_ok = (servo2.attach(SERVO2_PIN) != 255);
    resetServos();

    Serial.print("SERVO1 D");
    Serial.print(SERVO1_PIN);
    Serial.println(servo1_ok ? " OK" : " FAIL");
    Serial.print("SERVO2 D");
    Serial.print(SERVO2_PIN);
    Serial.println(servo2_ok ? " OK" : " FAIL");

    pinMode(STEP_PIN, OUTPUT);
    pinMode(DIR_PIN, OUTPUT);
    pinMode(ENABLE_PIN, OUTPUT);

    digitalWrite(STEP_PIN, LOW);
    digitalWrite(DIR_PIN, HIGH);
    digitalWrite(ENABLE_PIN, HIGH);  // HIGH = disabled (active low)

    setupStepperTimer(DEFAULT_STEP_HZ);

    Serial.println("READY");
}

// ──── Hlavní smyčka ──────────────────────────────────

void loop() {
    if (Serial.available()) {
        String cmd = Serial.readStringUntil('\n');
        cmd.trim();
        if (cmd.length() > 0) {
            handleCommand(cmd);
        }
    }

    if (sorting && (millis() - sortStartTime >= SORT_DURATION_MS)) {
        resetServos();
        sorting = false;
        Serial.print("DONE ");
        Serial.println(currentSortType);
    }
}

// ──── Zpracování příkazů ─────────────────────────────

void handleCommand(String cmd) {
    if (cmd == "SORT M8") {
        servo1.write(S1_CLOSED);
        servo2.write(S2_OPEN);
        sorting = true;
        sortStartTime = millis();
        currentSortType = "M8";
        Serial.println("OK SORT M8");
    }
    else if (cmd == "SORT M10") {
        servo1.write(S1_OPEN);
        servo2.write(S2_CLOSED);
        sorting = true;
        sortStartTime = millis();
        currentSortType = "M10";
        Serial.println("OK SORT M10");
    }
    else if (cmd == "SORT M12") {
        resetServos();
        sorting = true;
        sortStartTime = millis();
        currentSortType = "M12";
        Serial.println("OK SORT M12");
    }
    else if (cmd == "RESET") {
        resetServos();
        sorting = false;
        Serial.println("OK RESET");
    }
    else if (cmd == "START") {
        startBelt();
        Serial.println("OK START");
    }
    else if (cmd == "STOP") {
        stopBelt();
        Serial.println("OK STOP");
    }
    else if (cmd.startsWith("SPEED ")) {
        int hz = cmd.substring(6).toInt();
        if (hz > 0 && hz <= 20000) {
            setStepperSpeed(hz);
            Serial.print("OK SPEED ");
            Serial.println(hz);
        } else {
            Serial.println("ERROR invalid speed");
        }
    }
    else if (cmd == "TEST S1") {
        Serial.println("OK TEST S1");
        servo1.write(S1_CLOSED);
        delay(600);
        servo1.write(S1_OPEN);
        delay(600);
        servo1.write(S1_CLOSED);
        delay(600);
        servo1.write(S1_OPEN);
        Serial.println("DONE TEST S1");
    }
    else if (cmd == "TEST S2") {
        Serial.println("OK TEST S2");
        servo2.write(S2_CLOSED);
        delay(600);
        servo2.write(S2_OPEN);
        delay(600);
        servo2.write(S2_CLOSED);
        delay(600);
        servo2.write(S2_OPEN);
        Serial.println("DONE TEST S2");
    }
    else if (cmd == "TEST MOTOR") {
        Serial.println("OK TEST MOTOR");
        digitalWrite(ENABLE_PIN, LOW);
        delay(10);
        for (int i = 0; i < 400; i++) {
            digitalWrite(STEP_PIN, HIGH);
            delayMicroseconds(500);
            digitalWrite(STEP_PIN, LOW);
            delayMicroseconds(500);
        }
        digitalWrite(ENABLE_PIN, HIGH);
        Serial.println("DONE TEST MOTOR");
    }
    else if (cmd == "STATUS") {
        Serial.print("STATUS belt=");
        Serial.print(beltRunning ? "running" : "stopped");
        Serial.print(" sort=");
        Serial.print(sorting ? currentSortType : "idle");
        Serial.print(" s1=");
        Serial.print(servo1_ok ? "ok" : "FAIL");
        Serial.print(" s2=");
        Serial.print(servo2_ok ? "ok" : "FAIL");
        Serial.print(" rc=");
        Serial.print(stepperRC);
        Serial.print(" steps=");
        Serial.println(stepCount);
    }
    else {
        Serial.print("ERROR unknown: ");
        Serial.println(cmd);
    }
}

// ──── Serva ──────────────────────────────────────────

void resetServos() {
    servo1.write(S1_OPEN);
    servo2.write(S2_OPEN);
}

// ──── Krokový motor (TC2 Channel 0 = TC6) ───────────
//
// SAM3X8E Timer Counter:
//   TC2 Ch0 = TC6, IRQ = TC6_IRQn, handler = TC6_Handler
//   Clock TIMER_CLOCK3 = MCK/32 = 2 625 000 Hz
//   RC = TIMER_CLK / (2 * stepFreq)

void setupStepperTimer(int hz) {
    pmc_set_writeprotect(false);
    pmc_enable_periph_clk(ID_TC6);

    TC_Configure(TC2, 0,
        TC_CMR_WAVE |
        TC_CMR_WAVSEL_UP_RC |
        TC_CMR_TCCLKS_TIMER_CLOCK3
    );

    stepperRC = hzToRC(hz);
    TC_SetRC(TC2, 0, stepperRC);
}

uint32_t hzToRC(int hz) {
    if (hz <= 0) return TIMER_CLK / 2000;
    uint32_t rc = TIMER_CLK / (2UL * (uint32_t)hz);
    if (rc < 1) rc = 1;
    return rc;
}

void setStepperSpeed(int hz) {
    stepperRC = hzToRC(hz);
    TC_SetRC(TC2, 0, stepperRC);
}

void startBelt() {
    if (!beltRunning) {
        beltRunning = true;
        stepState = false;
        stepCount = 0;
        digitalWrite(ENABLE_PIN, LOW);

        TC_GetStatus(TC2, 0);
        TC2->TC_CHANNEL[0].TC_IER = TC_IER_CPCS;
        TC2->TC_CHANNEL[0].TC_IDR = ~TC_IER_CPCS;
        NVIC_ClearPendingIRQ(TC6_IRQn);
        NVIC_EnableIRQ(TC6_IRQn);
        TC_Start(TC2, 0);
    }
}

void stopBelt() {
    if (beltRunning) {
        NVIC_DisableIRQ(TC6_IRQn);
        TC_Stop(TC2, 0);
        digitalWrite(STEP_PIN, LOW);
        digitalWrite(ENABLE_PIN, HIGH);
        beltRunning = false;
    }
}

// TC6 ISR – přepíná STEP pin (TC2 Channel 0 = TC6)
void TC6_Handler() {
    TC_GetStatus(TC2, 0);
    stepState = !stepState;
    digitalWrite(STEP_PIN, stepState ? HIGH : LOW);
    stepCount++;
}
