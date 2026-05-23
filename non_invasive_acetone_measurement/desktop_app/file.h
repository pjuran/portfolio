#ifndef FILE_H
#define FILE_H

#include <QObject>
#include <QString>
#include <QVariantMap>

/**
 * @brief Třída pro práci se souborovým systémem.
 * 
 * Zprostředkovává ukládání a načítání dat ve formátu JSON
 * do systémových cest specifických pro aplikaci (AppData).
 */
class CFile : public QObject
{
    Q_OBJECT
public:
    /**
     * @brief Konstruktor třídy.
     * @param parent Rodičovský objekt.
     */
    explicit CFile(QObject *parent = nullptr);

    /**
     * @brief Uloží data do JSON souboru.
     * @param filename Cílový název souboru.
     * @param data Mapa dat k uložení.
     * @return true při úspěchu, false při selhání.
     */
    Q_INVOKABLE bool file_save_data(const QString &filename, const QVariantMap &data);

    /**
     * @brief Načte data z JSON souboru.
     * @param filename Název souboru ke čtení.
     * @return Mapa načtených dat, případně prázdná mapa při selhání.
     */
    Q_INVOKABLE QVariantMap file_load_data(const QString &filename);

    /**
     * @brief Připojí textový řádek na konec souboru (např. CSV). Pokud soubor neexistuje, vytvoří jej.
     * @param filePath Absolutní cesta k souboru.
     * @param line Řádek textu k připojení (měl by končit na \n).
     * @param header Volitelný hlavičkový řádek, který se zapíše na úplný začátek, pokud byl soubor právě vytvořen nebo je prázdný.
     * @return true při úspěchu, false při selhání.
     */
    Q_INVOKABLE bool append_line_to_file(const QString &filePath, const QString &line, const QString &header = QString());

signals:
};

#endif // FILE_H
