import QtQuick 2.15
import QtQuick.Controls 2.15

Window {
    visible: true
    width: 1280
    height: 800
    title: qsTr("Patrik Juráň - Diplomová práce")

    property string selectedPage: "Dotaznik_mereni.qml"

    Rectangle {
        anchors.fill: parent
        color: "#f7f7f7"

        Row {
            anchors.fill: parent

            // Menu vlevo
            Rectangle {
                id: leftMenu
                width: 200
                color: "#76abdf"//"#5e5e5e"
                anchors.top: parent.top
                anchors.bottom: parent.bottom
                anchors.left: parent.left

                Column {
                    spacing: 40
                    anchors {
                        top: parent.top
                        topMargin: 100
                        horizontalCenter: parent.horizontalCenter
                    }


                    Text {
                        y: 50
                        width: 110
                        text: "Návrh a realizace\nzařízení pro měření\nacetonu v dechu"
                        font.styleName: "Regular"
                        anchors.horizontalCenterOffset: -28
                        font.family: "Segoe UI"
                        font.pointSize: 16
                        font.bold: false
                        color: "#000000"//"#f4f4f4"
                        anchors.horizontalCenter: parent.horizontalCenter
                    }

                    // Dotazník a měření
                    Button {
                        width: 175
                        height: 40
                        background: Rectangle {
                            color: "#76abdf"//"5e5e5e"
                            radius: 10
                            border.width: 1
                            border.color: "transparent"
                        }

                        contentItem: Row {
                            spacing: 12
                            anchors.centerIn: parent
                            Image {
                                source: "images/bookmark-solid.svg"
                                width: 20
                                height: 20
                                fillMode: Image.PreserveAspectFit
                            }

                            Text {
                                text: "Dotazník a měření"
                                //color: "#f4f4f4"
                                font.pointSize: 11
                                font.bold: (selectedPage === "Dotaznik_mereni.qml")
                                color: "#000000"//"#ffffff"
                            }
                        }

                        onClicked: {
                            selectedPage = "Dotaznik_mereni.qml"
                            loader.source = selectedPage
                        }
                    }

                    // Informace o zařízení
                    Button {
                        width: 175
                        height: 40
                        background: Rectangle {
                            color: "#76abdf"//"#5e5e5e"
                            radius: 10
                            border.width: 1
                            border.color: "transparent"
                        }

                        contentItem: Row {
                            spacing: 12
                            anchors.centerIn: parent
                            Image {
                                source: "images/info-solid.svg"
                                width: 20
                                height: 20
                                fillMode: Image.PreserveAspectFit
                            }
                            Text {
                                text: "Informace o zařízení"
                                font.bold: (selectedPage === "Informace.qml")
                                color: "#000000"//"#ffffff"
                                font.pointSize: 11
                            }
                        }

                        onClicked: {
                            selectedPage = "Informace.qml"
                            loader.source = selectedPage
                        }
                    }

                    // Nastavení
                    Button {
                        width: 175
                        height: 40
                        background: Rectangle {
                            color: "#76abdf"//"#5e5e5e"
                            radius: 10
                            border.width: 1
                            border.color: "transparent"
                        }

                        contentItem: Row {
                            spacing: 12
                            anchors.centerIn: parent
                            Image {
                                source: "images/gear-solid.svg"
                                width: 20
                                height: 20
                                fillMode: Image.PreserveAspectFit
                            }
                            Text {
                                text: "Nastavení"
                                font.bold: (selectedPage === "Nastaveni.qml")
                                color: "#000000"//"#ffffff"
                                font.pointSize: 11
                            }
                        }

                        onClicked: {
                            selectedPage = "Nastaveni.qml"
                            loader.source = selectedPage
                        }
                    }

                    // Statistika
                    Button {
                        width: 175
                        height: 40
                        background: Rectangle {
                            color: "#76abdf"//"#5e5e5e"
                            radius: 10
                            border.width: 1
                            border.color: "transparent"
                        }

                        contentItem: Row {
                            spacing: 12
                            anchors.centerIn: parent
                            Image {
                                source: "images/chart-simple-solid.svg"
                                width: 20
                                height: 20
                                fillMode: Image.PreserveAspectFit
                            }
                            Text {
                                text: "Statistika"
                                font.bold: (selectedPage === "Statistika.qml")
                                color: "#000000"//"#ffffff"
                                font.pointSize: 11
                            }
                        }

                        onClicked: {
                            selectedPage = "Statistika.qml"
                            loader.source = selectedPage
                        }
                    }


                    Text {
                        text: "Univerzita Tomáše Bati\nVe Zlíně\n\nFakulta aplikované\ninformatiky\n\nBc. Patrik Juráň\nDiplomová práce"
                        font.pointSize: 12
                        font.bold: false
                        color: "#000000"//"#f4f4f4"
                        anchors.horizontalCenter: parent.horizontalCenter
                    }
                }
            }

            // Obsahová část vpravo
            Loader {
                id: loader
                anchors.top: parent.top
                anchors.bottom: parent.bottom
                anchors.left: leftMenu.right  // ukotvení přímo na pravou hranu levého menu
                anchors.right: parent.right
                source: "Dotaznik_mereni.qml" // Stránka se rovnou načte
            }
        }
    }
}

