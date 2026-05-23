import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import Qt.labs.platform 1.1

Item {
    id: root

    // Lokální stav pro UI (připojení)
    property bool isConnected: false
    property string statusText: "Zařízení odpojeno"

    // LOGIKA PŘIPOJENÍ
    Connections {
        target: serialComm

        function onConnectionStatusChanged(connected, message) {
            isConnected = connected
            statusText = connected ? "Připojeno (" + message + ")" : "Odpojeno"

            if (connected) {
                // ÚSPĚCH - Uložím port do nastavení
                appSettings.lastPort = serialComm.currentPortName()
            } else {
                serialComm.refreshPorts()
            }
        }
    }

    Column {
        anchors.fill: parent
        anchors.margins: 20
        spacing: 30

        // NASTAVENÍ ZPRACOVÁNÍ (Ukládá se do appSettings)
        Rectangle {
            width: parent.width;
            height: 120;
            color: "transparent"
            border.color: "#ccc";
            border.width: 1;
            radius: 4

            Rectangle {
                width: 180;
                height: 28;
                radius: 10;
                color: "white";
                border.color: "#ccc"
                anchors.left: parent.left;
                anchors.leftMargin: 10;
                anchors.top: parent.top;
                anchors.topMargin: -14;
                z: 1
                Text {
                    anchors.centerIn: parent;
                    text: "Zpracování";
                    font.bold: true;
                    color: "#444";
                    font.pointSize: 12.5
                }
            }

            Row {
                anchors.fill: parent; anchors.margins: 20; anchors.topMargin: 30; spacing: 20

                // VOLBA 1: Server
                Row {
                    spacing: 10; height: 30; anchors.verticalCenter: parent.verticalCenter
                    Rectangle {
                        width: 20; height: 20; radius: 10
                        // Čteme z appSettings.processingMode
                        border.color: appSettings.processingMode === 0 ? "#007acc" : "#888"
                        border.width: 2
                        color: appSettings.processingMode === 0 ? "#cce6ff" : "transparent"
                        Rectangle { anchors.centerIn: parent; width: 10; height: 10; radius: 5; color: parent.border.color; visible: appSettings.processingMode === 0 }
                        MouseArea {
                            anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                            // Zapisujeme do appSettings (uloží se to)
                            onClicked: appSettings.processingMode = 0
                        }
                    }
                    Text { text: "Přenos dat na server"; font.pointSize: 11; color: "#333"; anchors.verticalCenter: parent.verticalCenter
                           MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: appSettings.processingMode = 0 } }
                }

                // VOLBA 2: Uložení do souboru
                Row {
                    spacing: 10; height: 30; anchors.verticalCenter: parent.verticalCenter
                    Rectangle {
                        width: 20; height: 20; radius: 10
                        border.color: appSettings.processingMode === 1 ? "#007acc" : "#888"
                        border.width: 2
                        color: appSettings.processingMode === 1 ? "#cce6ff" : "transparent"
                        Rectangle { anchors.centerIn: parent; width: 10; height: 10; radius: 5; color: parent.border.color; visible: appSettings.processingMode === 1 }
                        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: appSettings.processingMode = 1 }
                    }
                    Text { text: "Uložit do souboru"; font.pointSize: 11; color: "#333"; anchors.verticalCenter: parent.verticalCenter
                           MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: appSettings.processingMode = 1 } }
                    
                    TextField {
                        id: csvPathField
                        text: appSettings.csvExportPath
                        width: 200
                        height: 30
                        readOnly: true
                        placeholderText: "Vyberte .csv soubor..."
                        visible: appSettings.processingMode === 1
                    }

                    Button {
                        text: "Zvolit..."
                        height: 30
                        visible: appSettings.processingMode === 1
                        onClicked: csvDialog.open()
                    }
                }
            }
        }
        
        FileDialog {
            id: csvDialog
            title: "Vyberte soubor pro ukládání dat"
            // Uživatel může pořídit nový .csv nebo vybrat existující
            fileMode: FileDialog.SaveFile
            nameFilters: ["CSV soubory (*.csv)", "Všechny soubory (*)"]
            onAccepted: {
                appSettings.csvExportPath = csvDialog.file.toString()
                csvPathField.text = appSettings.csvExportPath
            }
        }

        // HARDWARE (Načte poslední port z appSettings)
        Rectangle {
            width: parent.width; height: 100; color: "transparent"
            border.color: isConnected ? "#2ecc71" : "#ccc"; border.width: isConnected ? 2 : 1; radius: 4

            Rectangle {
                width: 170; height: 28; radius: 10; color: "white"; border.color: parent.border.color
                anchors.left: parent.left; anchors.leftMargin: 10; anchors.top: parent.top; anchors.topMargin: -14; z: 1
                Text { anchors.centerIn: parent; text: "Připojení"; font.bold: true; color: "#444"; font.pointSize: 12.5 }
            }

            RowLayout {
                anchors.fill: parent; anchors.margins: 20; anchors.topMargin: 25; spacing: 15

                Rectangle { width: 16; height: 16; radius: 8; color: isConnected ? "#2ecc71" : "#e74c3c" }
                Text { text: statusText; font.bold: true; color: "#333"; Layout.preferredWidth: 200 }

                ComboBox {
                    id: portCombo
                    Layout.fillWidth: true
                    model: serialComm.availablePorts
                    enabled: !isConnected
                    displayText: currentIndex === -1 ? "Vyberte port..." : currentText

                    // DEBUG
                    onPressedChanged: console.log("ComboBox pressed:", pressed,
                                                 "enabled:", enabled,
                                                 "isConnected:", isConnected,
                                                 "model:", JSON.stringify(serialComm.availablePorts))
                }

                Button {
                    text: "↻"
                    Layout.preferredWidth: 40
                    onClicked: {
                        serialComm.refreshPorts()
                        console.log("After refresh - ports:",
                                    JSON.stringify(serialComm.availablePorts),
                                    "count:", serialComm.availablePorts.length)
                    }
                }

                Button {
                    text: isConnected ? "Odpojit" : "Připojit"
                    Layout.preferredWidth: 100
                    onClicked: {
                        if (isConnected) serialComm.disconnectFromPort()
                        else if (portCombo.currentText !== "") serialComm.connectToPort(portCombo.currentText)
                    }
                }
            }
        }
    }

    Component.onCompleted: {
        serialComm.refreshPorts()

        // Jsem už připojený?
        if (serialComm.isConnected()) {
            isConnected = true
            statusText = "Připojeno (" + serialComm.currentPortName() + ")"
            portCombo.currentIndex = portCombo.find(serialComm.currentPortName())
        }
        // Pokud ne, nastavím default COM13
        else {
            var idx = portCombo.find("COM13")
            if (idx !== -1) portCombo.currentIndex = idx
        }
    }
}
