#ifndef TCPCLIENT_H
#define TCPCLIENT_H

#include <QObject>
#include <QTcpSocket>
#include <QJsonObject>
#include <QJsonArray>
#include <QJsonDocument>
#include <QFile>
#include <QDir>
#include <QCoreApplication>
#include <QDebug>

/**
 * @brief Řídí asynchronní TCP/IP síťovou komunikaci
 * 
 * Stará se o zálohování naměřených dat do souboru, přiřazování 
 * unikátních ID a o samotný přenos na vzdálený server.
 * Obsahuje i logiku pro opětovné připojení a zpracování selhání databáze.
 */
class CTcpClient : public QObject
{
    Q_OBJECT
public:
    explicit CTcpClient(QObject *parent = nullptr);

    /**
     * @brief Zajišťuje odeslání výsledků na server
     * @param jsonData JSON s klíči naměřených dat
     */
    Q_INVOKABLE void sendData(QJsonObject jsonData);

signals:
    /**
     * @brief Zpětný signál o výsledku pokusu odeslání.
     * @param success Indikátor průchodu celé fronty bez chyby sítě.
     * @param message Textová zpráva vysvětlující výsledek pro GUI notifikace.
     */
    void uploadFinished(bool success, QString message);

private:
    QString m_configPath;       // Cesta k souboru s konfigurací
    QString m_queuePath;        // Cesta k souboru s frontou
    QJsonObject m_config;       // Konfigurace (IP/ID)

    /**
     * @brief Načte konfiguraci TCP klienta z lokálního disku (IP/ID).
     */
    void loadConfig();

    /**
     * @brief Uloží modifikovanou konfiguraci paměti do souboru.
     */
    void saveConfig();

    /**
     * @brief Načte frontu neodeslaných dat.
     */
    QJsonArray loadQueue();
	
	    /**
     * @brief Uloží neodeslaná data do fronty.
     */
    void saveQueue(const QJsonArray &queue);
};

#endif // TCPCLIENT_H
