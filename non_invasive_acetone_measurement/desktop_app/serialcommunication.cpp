#include "serialcommunication.h"

CSerialCommunication::CSerialCommunication(QObject* parent) : QObject(parent)
    , m_serialPort(new QSerialPort(this))
{
    connect(m_serialPort, &QSerialPort::readyRead, this, &CSerialCommunication::onReadyRead);
    refreshPorts(); // Načíst porty při startu
}

CSerialCommunication::~CSerialCommunication()
{
    if (m_serialPort->isOpen()) {
        m_serialPort->close();
    }
}

void CSerialCommunication::refreshPorts()
{
    m_ports.clear();
    const auto infos = QSerialPortInfo::availablePorts();
    for (const QSerialPortInfo &info : infos) {
        m_ports.append(info.portName());
    }
    emit portsChanged();
}

QStringList CSerialCommunication::availablePorts() const
{
    return m_ports;
}

bool CSerialCommunication::isConnected() const
{
    return m_serialPort->isOpen();
}

void CSerialCommunication::connectToPort(QString portName)
{
    // Pokud jsem už připojen, tak se nejdřív odpojím
    if (m_serialPort->isOpen()) {
        m_serialPort->close();
    }

    m_serialPort->setPortName(portName);
    m_serialPort->setBaudRate(QSerialPort::Baud115200);
    m_serialPort->setDataBits(QSerialPort::Data8);
    m_serialPort->setParity(QSerialPort::NoParity);
    m_serialPort->setStopBits(QSerialPort::OneStop);
    m_serialPort->setFlowControl(QSerialPort::NoFlowControl);

    if (m_serialPort->open(QIODevice::ReadWrite)) {
        m_serialPort->setDataTerminalReady(true);
        m_serialPort->setRequestToSend(true);

        emit connectionStatusChanged(true, portName);
        qDebug() << "Serial: Pripojeno k" << portName;
    } else {
        emit connectionStatusChanged(false, "Chyba pripojeni");
        emit errorOccurred(m_serialPort->errorString());
        qDebug() << "Serial Error:" << m_serialPort->errorString();
    }
}

void CSerialCommunication::disconnectFromPort()
{
    if (m_serialPort->isOpen()) {
        m_serialPort->close();
    }
    emit connectionStatusChanged(false, "Odpojeno uživatelem");
    qDebug() << "Serial: Odpojeno.";
}

void CSerialCommunication::onReadyRead()
{
    // Čtu po řádcích a akumuluju do bufferu
    // Embedded posílá JSON jako pretty-print (každý řádek zvlášť přes Serial.println)
    while (m_serialPort->canReadLine()) {
        QString line = QString::fromUtf8(m_serialPort->readLine()).trimmed();

        if (line.isEmpty()) continue;

        // Počítám hloubku závorek { a }
        for (const QChar &ch : line) {
            if (ch == '{') m_braceDepth++;
            else if (ch == '}') m_braceDepth--;
        }

        // Přidám řádek do bufferu
        m_jsonBuffer += line + "\n";

        // Pokud jsem se vrátil na hloubku 0, mám kompletní JSON
        if (m_braceDepth == 0 && !m_jsonBuffer.trimmed().isEmpty()) {

            qDebug() << "Kompletní JSON přijat (" << m_jsonBuffer.size() << "bajtů)";

            QJsonParseError parseError;
            QJsonDocument doc = QJsonDocument::fromJson(m_jsonBuffer.toUtf8(), &parseError);

            // Vymažu dočasný buffer
            m_jsonBuffer.clear();

            if (parseError.error != QJsonParseError::NoError) {
                qDebug() << "Nelze rozparsovat: " << parseError.errorString();
                continue;
            }

            if (doc.isObject()) {
                QJsonObject obj = doc.object();

                qDebug().noquote() << "\n[Serial] PLATNÝ JSON PŘIJAT: \n" << doc.toJson(QJsonDocument::Indented);

                // Kontrola, jestli JSON obsahuje základní potřebné klíče
                if (obj.contains("acetone_diff") && obj.contains("ethanol_ratio")) {

                    // Extrakce hodnot
                    double acetone_diff = obj["acetone_diff"].toDouble();
                    double ethanol_ratio = obj["ethanol_ratio"].toDouble();

                    double temp = obj["temperature"].toDouble();
                    double hum = obj["humidity"].toDouble();
                    double press = obj["pressure"].toDouble();
                    double flow = obj["flow"].toDouble();

                    // Výpočet koncentrace acetonu v ppm 
                    double base_acet = acetone_diff / 38.49;
                    double acetone_ppm = (base_acet > 0.0) ? qPow(base_acet, (1.0 / 0.381)) : 0.0;
                    
		    // Výpočet koncentrace ethanolu v ppm 
                    double base_eth = ethanol_ratio / 60.84;
                    double ethanol_ppm = (base_eth > 0.0) ? qPow(base_eth, (1.0 / -0.719)) : 0.0;

                    qDebug() << "Acetone PPM:" << acetone_ppm << " | Ethanol PPM:" << ethanol_ppm;

                    // Poslat data do QML přes signál
                    emit newDataReceived(acetone_ppm, ethanol_ppm, temp, hum, press, flow);

                    // Poslat celý surový JSON do QML (pro odeslání na server)
                    emit rawJsonReceived(obj.toVariantMap());
                } else {
                    qDebug() << "JSON neobsahuje očekávané klíče (acetone_diff, ethanol_ratio)!";
                }
            }
        }

        // Ochrana - pokud braceDepth spadne pod 0, resetovat (poškozená data)
        if (m_braceDepth < 0) {
            qDebug() << "Neplatná struktura závorek, resetuji buffer.";
            m_jsonBuffer.clear();
            m_braceDepth = 0;
        }
    }
}
