#include "file.h"
#include <QFile>
#include <QJsonDocument>
#include <QJsonObject>
#include <QDebug>
#include <QStandardPaths>
#include <QDir>

CFile::CFile(QObject *parent) : QObject{parent}
{

}

bool CFile::file_save_data(const QString &filename, const QVariantMap &data)
{
    QString path = QStandardPaths::writableLocation(QStandardPaths::AppDataLocation);

    QDir dir;

    if(!dir.exists(path)) dir.mkpath(path);

    QString fullpath = path + "/" + filename;

    QFile file (fullpath);
    if (!file.open(QIODevice::WriteOnly))
    {
        qWarning() << "Nelze otevrit soubor pro zapis:" << fullpath;
        return false;
    }

    QJsonObject json_obj = QJsonObject::fromVariantMap(data);
    QJsonDocument doc(json_obj);

    file.write(doc.toJson());
    file.close();

    qDebug() << "Data ulozena do:" << fullpath;
    return true;
}

QVariantMap CFile::file_load_data(const QString &filename)
{
    QString path = QStandardPaths::writableLocation(QStandardPaths::AppDataLocation);
    QString fullpath = path + "/" + filename;

    qDebug() << "Pokus o načtení z:" << fullpath;

    QFile file(fullpath);

    if (!file.exists()) {
        qWarning() << "Soubor neexistuje:" << fullpath;
        return QVariantMap();
    }

    if (!file.open(QIODevice::ReadOnly))
    {
        qWarning() << "Nelze otevrit soubor pro cteni:" << fullpath;
        return QVariantMap();
    }

    QByteArray data = file.readAll();
    file.close();

    QJsonParseError parseError;
    QJsonDocument doc = QJsonDocument::fromJson(data, &parseError);

    if (parseError.error != QJsonParseError::NoError) {
        return QVariantMap();
    }

    if (doc.isNull() || doc.isEmpty()) {
        return QVariantMap();
    }

    if (!doc.isObject()) {
        return QVariantMap();
    }

    QJsonObject json_obj = doc.object();
    QVariantMap result = json_obj.toVariantMap();
    qDebug() << "QVariantMap má klíčů:" << result.size();
    qDebug() << "Data nactena z:" << fullpath;

    return result;
}

bool CFile::append_line_to_file(const QString &filePath, const QString &line, const QString &header)
{
    QString path = filePath;
    // Odstranění "file:///" pokud path přišel přímo z FileDialog url
    if (path.startsWith("file:///")) {
        path = path.mid(8);
    }
    
    QFile file(path);
    bool writeHeader = !file.exists() || file.size() == 0;

    if (!file.open(QIODevice::WriteOnly | QIODevice::Append | QIODevice::Text)) {
        qWarning() << "Nelze otevrit CSV pro zapis:" << path;
        return false;
    }

    QTextStream out(&file);

    if (writeHeader && !header.isEmpty()) {
        out << header;
        if (!header.endsWith("\n")) {
            out << "\n";
        }
    }

    out << line;
    if (!line.endsWith("\n")) {
        out << "\n";
    }

    file.close();
    return true;
}
