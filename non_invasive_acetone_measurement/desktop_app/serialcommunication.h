#ifndef SERIALCOMMUNICATION_H
#define SERIALCOMMUNICATION_H

#include <QObject>
#include <QSerialPort>
#include <QSerialPortInfo>
#include <QJsonDocument>
#include <QJsonObject>
#include <QJsonParseError>
#include <QDebug>
#include <qmath.h> 

/**
 * @brief Řídí sériovou komunikaci přes USB (COM porty).
 * 
 * Zajišťuje připojení k hardwaru (Raspberry Pi Pico 2 W),
 * neustálé čtení surových datových toků a jejich parsování ze stringu 
 * JSONu v reálném čase. Převedená a zabezpečená data následně 
 * signalizuje zbytku aplikace (QML GUI) pomocí asynchronních signálů.
 */
class CSerialCommunication : public QObject
{
    Q_OBJECT
    Q_PROPERTY(QStringList availablePorts READ availablePorts NOTIFY portsChanged)

public:
    explicit CSerialCommunication(QObject* parent = nullptr);
    ~CSerialCommunication();

    /**
     * @brief Připojí aplikaci k vybranému COM portu.
     * @param portName Systémový název portu (např. COM3).
     */
    Q_INVOKABLE void connectToPort(QString portName);

    /**
     * @brief Odpojí aktuálně připojený port a uzavře spojení.
     */
    Q_INVOKABLE void disconnectFromPort();

    /**
     * @brief Oskenuje systém a aktualizuje seznam dostupných COM portů.
     */
    Q_INVOKABLE void refreshPorts();

    /**
     * @brief Poskytuje aktuální seznam nalezených sériových portů.
     * @return Seznam názvů portů (QStringList).
     */
    QStringList availablePorts() const;

    /**
     * @brief Vrací logickou hodnotu, zda je otevřeno aktivní spojení.
     * @return true pokud je spojení navázáno, jinak false.
     */
    Q_INVOKABLE bool isConnected() const;

signals:
    void portsChanged();

    // Signál: true = připojeno, false = odpojeno (s textem pro UI)
    void connectionStatusChanged(bool connected, QString message);

    // Signál pro chybové hlášky (např. "Port neexistuje")
    void errorOccurred(QString message);

    // Hlavní data pro aplikaci
    void newDataReceived(double acetone_ppm, double ethanol_ppm, double temperature, double humidity, double pressure, double flow);

    // Celý surový JSON z Embedded (pro odeslání na server)
    void rawJsonReceived(QVariantMap rawData);

private slots:
    void onReadyRead();

private:
    QSerialPort* m_serialPort;
    QStringList m_ports;

    QString m_jsonBuffer; 
    int m_braceDepth = 0;
};

#endif // SERIALCOMMUNICATION_H
