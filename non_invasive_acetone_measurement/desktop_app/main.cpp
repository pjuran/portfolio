#include <QGuiApplication>
#include <QQmlApplicationEngine>
#include <QQmlContext>
#include <QQuickStyle>
#include "file.h"
#include "tcpclient.h"
#include "serialcommunication.h"
#include "settings.h"

int main(int argc, char *argv[])
{
    QGuiApplication app(argc, argv);

    QCoreApplication::setOrganizationName("Patrik Juran");
    QCoreApplication::setApplicationName("Diplomova prace");

    QQmlApplicationEngine engine;

    CTcpClient client;
    engine.rootContext()->setContextProperty("tcpClient", &client);

    CSerialCommunication serialComm;
    engine.rootContext()->setContextProperty("serialComm", &serialComm);

    Settings appSettings;
    engine.rootContext()->setContextProperty("appSettings", &appSettings);

    QQuickStyle::setStyle("Basic");

    CFile json_doc;
    engine.rootContext()->setContextProperty("json_doc", &json_doc);

    QObject::connect(
        &engine,
        &QQmlApplicationEngine::objectCreationFailed,
        &app,
        []() { QCoreApplication::exit(-1); },
        Qt::QueuedConnection);

    // Načíst QML až po nastavení contextProperty
    engine.loadFromModule("Desktop_App", "Main");


    return app.exec();
}
