#ifndef SETTINGS_H
#define SETTINGS_H

#include <QObject>
#include <QSettings>

/**
 * @brief Třída spravující uživatelská nastavení aplikace.
 * 
 * Využívá subsystém QSettings pro ukládání hodnot napříč spuštěními.
 * Změny parametrů jsou okamžitě zapisovány na systémový disk.
 */
class Settings : public QObject
{
    Q_OBJECT
    Q_PROPERTY(int processingMode READ processingMode WRITE setProcessingMode NOTIFY processingModeChanged)
    Q_PROPERTY(QString lastPort READ lastPort WRITE setLastPort NOTIFY lastPortChanged)
    Q_PROPERTY(QString csvExportPath READ csvExportPath WRITE setCsvExportPath NOTIFY csvExportPathChanged)

public:
    /**
     * @brief Konstruktor, načítá aktuálně uložená nastavení na disku.
     * @param parent Parent objekt.
     */
    explicit Settings(QObject *parent = nullptr);

    /**
     * @brief Získá aktuálně nastavený režim zpracování.
     * @return Režim
     */
    int processingMode() const;

    /**
     * @brief Získá název naposledy použitého COM portu.
     * @return Textový název portu.
     */
    QString lastPort() const;

    /**
     * @brief Získá cestu k exportnímu CSV souboru.
     * @return Textová cesta.
     */
    QString csvExportPath() const;

    /**
     * @brief Nastaví a ihned uloží nový režim zpracování.
     * @param mode Nový číselný kód režimu.
     */
    Q_INVOKABLE void setProcessingMode(int mode);

    /**
     * @brief Nastaví a ihned uloží paměť portu.
     * @param port Textový název portu.
     */
    Q_INVOKABLE void setLastPort(QString port);

    /**
     * @brief Nastaví a ihned uloží cestu k exportnímu CSV souboru.
     * @param path Textová cesta.
     */
    Q_INVOKABLE void setCsvExportPath(QString path);

signals:
    void processingModeChanged();
    void lastPortChanged();
    void csvExportPathChanged();

private:
    QSettings m_settings;
    int m_processingMode;
    QString m_lastPort;
    QString m_csvExportPath;
};

#endif // SETTINGS_H
