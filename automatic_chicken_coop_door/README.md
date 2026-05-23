# Automatická dvířka kurníku

Inteligentní automatické ovládání dvířek postavené na Arduinu, které automaticky otevírá a zavírá dvířka kurníku podle úrovně okolního světla a má infračervený bezpečnostní senzor, který zabraňuje zavření dvířek, pokud je v průchodu zvíře.

---

## Přehled

Ručně otevírat a zavírat kurník každé ráno a každý večer je únavné a snadno se na to zapomene. Drůbež pak v noci zůstává jako potrava predátorům. Tento projekt řeší problém plně autonomním systémem dvířek reagujícím na světlo.

Digitální senzor osvětlení BH1750 nepřetržitě sleduje úroveň osvětlení. Když denní světlo přesáhne nastavitelný práh, krokový motor zvedne dvířka; když světlo za soumraku klesne pod práh, dvířka se zavřou. IR překážkový senzor funguje jako bezpečnostní blokování, tj. pokud zaznamená cokoli mezi panely dvířek, okamžitě zastaví pohyb motoru.

## Hlavní vlastnosti

| Vlastnost | Popis |
|---|---|
| Automatický provoz | Otevírá za svítání, zavírá za soumraku - bez nutnosti zásahu |
| Měření osvětlení | Lux senzor BH1750 s nastavitelným prahem (výchozí: 30 lux) |
| Bezpečnostní blokování | IR senzor zastaví pohyb dvířek při detekci překážky (zvířete) |
| Koncové spínače | Horní a dolní koncové spínače zabraňují přejetí mimo dráhu |
| Krokový motor | Přesný a tichý pohyb pomocí knihovny AccelStepper a driveru |
| Nízká spotřeba | Motor a driver jsou v klidovém stavu vypnuté |

## Jak to funguje

Systém běží v nekonečné smyčce a čte úroveň osvětlení ze senzoru BH1750:

1. Svítání (světlo ≥ 30 lux): motor pohybuje dvířky nahoru, dokud nesepne horní koncový spínač, poté se motor vypne.
2. Soumrak (světlo < 30 lux): motor pohybuje dvířky dolů, dokud nesepne dolní koncový spínač, poté se motor vypne.
3. Bezpečnostní podmínka: pokud IR překážkový senzor kdykoli zaznamená cokoli v průchodu dvířek, veškerý pohyb motoru se okamžitě zastaví a zůstává zastaven, dokud překážka nezmizí.

Práh osvětlení, rychlost motoru i směr lze snadno upravit v konstantách softwaru.

## Hardwarové komponenty

| Komponenta | Účel |
|---|---|
| Arduino (Nano) | Hlavní mikrokontrolér |
| BH1750 | Digitální senzor okolního osvětlení (I²C) |
| Krokový motor + driver | Pohon dvířek |
| IR překážkový senzor | Bezpečnostní blokování |
| 2× koncový spínač | Horní a dolní koncový doraz |

## Zapojení pinů

| Pin | Funkce |
|---|---|
| `D2` | Dolní koncový spínač |
| `D3` | Horní koncový spínač |
| `D4` | Pin DIR krokového motoru |
| `D5` | IR překážkový senzor |
| `D6` | Pin STEP krokového motoru |

## Struktura projektu

```
automatic_chicken_coop_door/
├── main.ino          # Firmware Arduina (kompletní logika řízení)
└── images/           # Fotografie projektu
```

## Galerie

![Pohled zepředu](images/img1.jpeg)

![Pohled zezadu](images/img2.jpeg)

## Technologický stack

- Platforma: Arduino 
- Jazyk: C++ (Arduino framework)
- Knihovny: AccelStepper, BH1750
