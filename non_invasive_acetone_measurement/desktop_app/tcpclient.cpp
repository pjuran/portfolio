#include "tcpclient.h"
#include <QThread>

CTcpClient::CTcpClient(QObject *parent) : QObject(parent)
{
    // Cesta k souboru hned vedle spustitelného programu (.exe)
    m_configPath = QCoreApplication::applicationDirPath() + "/config.json";
    m_queuePath = QCoreApplication::applicationDirPath() + "/pending_queue.json"; // Soubor fronty
    loadConfig();
}

void CTcpClient::loadConfig()
{
    QFile file(m_configPath);
    if (file.open(QIODevice::ReadOnly)) {
        m_config = QJsonDocument::fromJson(file.readAll()).object();
    } else {
        m_config["id"] = 0;
        m_config["server_ip"] = "46.224.30.232";
        m_config["server_port"] = 12345;
        saveConfig();
    }
}

void CTcpClient::saveConfig()
{
    QFile file(m_configPath);
    if (file.open(QIODevice::WriteOnly)) {
        file.write(QJsonDocument(m_config).toJson());
        file.close();
    }
}

QJsonArray CTcpClient::loadQueue()
{
    QFile file(m_queuePath);
    if (file.open(QIODevice::ReadOnly)) {
        return QJsonDocument::fromJson(file.readAll()).array();
    }
    return QJsonArray(); // Pokud neexistuje, vrátím prázdnou frontu
}

void CTcpClient::saveQueue(const QJsonArray &queue)
{
    QFile file(m_queuePath);
    if (file.open(QIODevice::WriteOnly)) {
        file.write(QJsonDocument(queue).toJson());
        file.close();
    }
}

void CTcpClient::sendData(QJsonObject currentData)
{
    // Přiřazení ID a uložení do fronty (i když server nejede, data musí dostat ID a uložit se)

    int currentId = m_config["id"].toInt();
    int newId = currentId + 1;
    m_config["id"] = newId;
    saveConfig(); // Uložím nové ID do configu

    currentData["id"] = newId; // Přidám ID do dat

    // Načtu starou frontu, přidám nová data a uložím
    QJsonArray queue = loadQueue();
    queue.append(currentData);
    saveQueue(queue);

    // Příprava 
    QString ip = m_config["server_ip"].toString();
    int port = m_config["server_port"].toInt();

    if (ip == "x" || ip.isEmpty()) {
        emit uploadFinished(false, "Není nastavena IP adresa!\nData byla uložena do fronty.");
        return;
    }

    qDebug() << "Ve frontě je" << queue.size() << "měření. Jdu odesílat...";

    // Smyčka odeslání

    QJsonArray remainingQueue; // Tady zůstanou data, co neprojdou
    int sentCount = 0;
    bool connectionFailed = false;

    // Procházím frontu od začátku
    for (const QJsonValue &val : queue) {

        if (connectionFailed) {
            // Pokud už jednou spojení spadlo, zbytek rovnou přesunu do "neodeslaných" a nezdržuju se čekáním.
            remainingQueue.append(val);
            continue;
        }

        QJsonObject itemToSend = val.toObject();
        QJsonDocument doc(itemToSend);
        QByteArray rawBytes = doc.toJson(QJsonDocument::Compact);

        // Odeslání jedné položky
        QTcpSocket socket;
        socket.connectToHost(ip, port);

        // Čekám na spojení
        if (!socket.waitForConnected(2000)) { // 2s timeout
            qDebug() << "Nelze se připojit pro ID:" << itemToSend["id"].toInt();
            connectionFailed = true;
            remainingQueue.append(val); // Vrátím do fronty
            continue;
        }

        socket.write(rawBytes);
        if (!socket.waitForBytesWritten(1000)) {
            connectionFailed = true;
            remainingQueue.append(val);
            continue;
        }

        if (socket.waitForReadyRead(3000)) {
            QString response = QString(socket.readAll()).trimmed();
            if (response == "OK") {
                qDebug() << "Odesláno ID:" << itemToSend["id"].toInt();
                sentCount++;
                // Nepřidávám do remainingQueue -> tím se to smaže z fronty
            } else {
                qDebug() << "Server odmítl ID:" << itemToSend["id"].toInt();
                // Server odpověděl chybou, radši to nechám ve frontě
                // (nebo to můžu smazat, záleží, jestli je chyba v datech nebo DB)
                // Pro jistotu nechávám
                remainingQueue.append(val);
            }
        } else {
            qDebug() << "Timeout odpovědi pro ID:" << itemToSend["id"].toInt();
            connectionFailed = true;
            remainingQueue.append(val);
        }

        socket.close();
        // Malá pauza, aby server stihl zavřít socket a zpracovat (DB insert)
        QThread::msleep(100);
    }

    // Aktualizace fronty
    // Přepíšu soubor tím, co zbylo (nebo smažu, pokud je remainingQueue prázdná)
    saveQueue(remainingQueue);

    // Informování uživatele o stavu odesílání
    if (sentCount > 0 && remainingQueue.isEmpty()) {
        // Všechno odešlo (včetně starých dat)
        if (sentCount == 1)
            emit uploadFinished(true, "Data úspěšně odeslána (ID: " + QString::number(newId) + ")");
        else
            emit uploadFinished(true, "Synchronizace dokončena!\nOdesláno celkem " + QString::number(sentCount) + " měření.");
    }
    else if (sentCount > 0 && !remainingQueue.isEmpty()) {
        // Něco odešlo, něco ne (divné, ale možné)
        emit uploadFinished(false, "Částečný úspěch.\nOdesláno: " + QString::number(sentCount) + ", Zbývá: " + QString::number(remainingQueue.size()));
    }
    else {
        // Nic neodešlo
        emit uploadFinished(false, "Server neodpovídá.\nData bezpečně uložena (Ve frontě: " + QString::number(remainingQueue.size()) + ")");

        qDebug() << "Config path:" << m_configPath;
        qDebug() << "Queue path:" << m_queuePath;
    }
}
