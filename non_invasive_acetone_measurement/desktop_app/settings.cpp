#include "settings.h"

Settings::Settings(QObject *parent) : QObject(parent)
{
    m_processingMode = m_settings.value("processingMode", 0).toInt();
    m_lastPort = m_settings.value("lastPort", "").toString();
    m_csvExportPath = m_settings.value("csvExportPath", "").toString();
}

int Settings::processingMode() const
{
    return m_processingMode;
}

QString Settings::lastPort() const
{
    return m_lastPort;
}

QString Settings::csvExportPath() const
{
    return m_csvExportPath;
}

void Settings::setProcessingMode(int mode)
{
    if (m_processingMode != mode) {
        m_processingMode = mode;
        m_settings.setValue("processingMode", mode);
        emit processingModeChanged();
    }
}

void Settings::setLastPort(QString port)
{
    if (m_lastPort != port) {
        m_lastPort = port;
        m_settings.setValue("lastPort", port);

        emit lastPortChanged();
    }
}

void Settings::setCsvExportPath(QString path)
{
    // Cesty z FileDialogu mají často prefix "file:///", proto ho můžu zkusit odstranit, pokud tam je
    if (path.startsWith("file:///")) {
        path = path.mid(8); // Odstranění "file:///" (na Windows typicky zbyde např. 'C:/...')
    }

    if (m_csvExportPath != path) {
        m_csvExportPath = path;
        m_settings.setValue("csvExportPath", path);
        emit csvExportPathChanged();
    }
}
