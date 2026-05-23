import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15

Item {

    // Pripojeni promennych
    property real acetone: 0
    property real ethanol: 0
    property real flow: 0
    property real temperature: 0
    property real humidity: 0
    property real pressure: 0
    property int currentGraphStyle: 1

    // Zpracování odpovědi od serveru
    Connections {
        target: typeof tcpClient !== "undefined" ? tcpClient : null

        function onUploadFinished(success, message) {
            errorTextItem.text = message
            errorPopup.open()
        }
    }

    // Celý surový JSON z Embedded
    property var rawEmbeddedData: ({})

    function saveCurrentData()
    {
        var data = {
                "genderIndex": genderCombo.currentIndex,
                "age": ageField.text,
                "weight": weightField.text,
                "height": heightField.text,
                "diseaseIndex": diseaseCombo.currentIndex,
                "insulinIndex": insulinCombo.currentIndex,
                "stress": slider_stress.value,
                "lastMealIndex": lastMealCombo.currentIndex,
                "foodTypeIndex": foodTypeCombo.currentIndex,
                "ketoIndex": dietCombo.currentIndex,
                "sportsIndex": sportsCombo.currentIndex,
                "smokingIndex": smokingCombo.currentIndex,
                "glucose": glucoseField.text,
                "fastingIndex": fastingCombo.currentIndex
            }

            if (json_doc.file_save_data("saved_data.json", data)) {
                console.log("Data úspěšně uložena")
            } else {
                console.log("Chyba při ukládání dat")
            }
    }

    function addToHistory(record) {
        var db = json_doc.file_load_data("history.json") || {}
        var hist = db["rows"] || []

        hist.push(record)

        if (hist.length > 20) {
            hist.shift()
        }

        db["rows"] = hist
        json_doc.file_save_data("history.json", db)
        console.log("Historie ulozena, pocet zaznamu: " + hist.length)
    }

    function loadCurrentData()
    {
        console.log("Pokouším se načíst data...")  // DEBUG

        var data = json_doc.file_load_data("saved_data.json")

        console.log("Načtená data:", JSON.stringify(data))  // DEBUG
        console.log("Počet klíčů:", Object.keys(data).length)  // DEBUG

        if (!data || Object.keys(data).length === 0) {
            console.log("Není co načíst")
            return
        }

        genderCombo.currentIndex = data.genderIndex || 0
        ageField.text = data.age || ""
        weightField.text = data.weight || ""
        heightField.text = data.height || ""
        diseaseCombo.currentIndex = data.diseaseIndex || 0
        insulinCombo.currentIndex = data.insulinIndex || 0
        slider_stress.value = data.stress || 0
        lastMealCombo.currentIndex = data.lastMealIndex || 0
        foodTypeCombo.currentIndex = data.foodTypeIndex || 0
        dietCombo.currentIndex = data.ketoIndex || 0
        sportsCombo.currentIndex = data.sportsIndex || 0
        smokingCombo.currentIndex = data.smokingIndex || 0
        glucoseField.text = data.glucose || ""
        fastingCombo.currentIndex = data.fastingIndex || 0

        console.log("Data úspěšně načtena")
    }

    Row {
        anchors.fill: parent
        anchors.margins: 20
        spacing: 20

        Rectangle {
            width: parent.width / 2 +150
            height: parent.height
            color: "transparent"
            border.color: "#000000"//"#888"
            border.width: 1
            radius: 4

            Button {
                width: 185
                height: 32
                text: "Načíst poslední data"
                anchors.right: parent.right
                anchors.rightMargin: 10
                anchors.top: parent.top
                anchors.topMargin: 10
                font.pointSize: 12
                background: Rectangle {
                    radius: 10
                    border.color: "black"
                    border.width: 1
                    color: "lightgray"
                }

                onClicked: {
                    loadCurrentData()
                }
            }

            Rectangle {
                width: 180
                height: 28
                color: "white"
                border.color: "#000000"//"#888"
                radius: 10
                anchors.left: parent.left
                anchors.leftMargin: 10
                anchors.top: parent.top
                anchors.topMargin: -14

                Text {
                    anchors.centerIn: parent
                    text: "Anonymní dotazník"
                    font.bold: true
                    font.pointSize: 12.5
                    color: "#444"
                }
            }

            ScrollView {
                anchors.fill: parent
                anchors.margins: 20
                anchors.topMargin: 35
                anchors.leftMargin: 20

                Column {
                    width: parent.width
                    spacing: 28

                    Row {
                        spacing: 8
                        Text { text: "Jaké je Vaše pohlaví?"; font.pointSize: 12.5 }
                        ComboBox {
                            id: genderCombo
                            model: ["Muž", "Žena"]
                            width: 160
                            height: 28
                            contentItem: Text {
                                text: genderCombo.displayText
                                font.pointSize: 12
                                verticalAlignment: Text.AlignVCenter
                            }
                            delegate: ItemDelegate {
                                width: genderCombo.width
                                contentItem: Text {
                                    text: modelData
                                    font.pointSize: 12
                                    verticalAlignment: Text.AlignVCenter
                                }
                            }
                        }
                    }

                    Row {
                        spacing: 8
                        Text { text: "Jaký je Váš věk?"; font.pointSize: 12.5 }
                        TextField {
                            id: ageField
                            inputMethodHints: Qt.ImhDigitsOnly
                            validator: IntValidator { bottom: 0; top: 120 }
                            font.pointSize: 12.5
                            width: 80
                            height: 28
                        }
                        Text { text: "let"; font.pointSize: 12.5 }
                    }

                    Row {
                        spacing: 8
                        Text { text: "Jaká je Vaše přibližná váha?"; font.pointSize: 12.5 }
                        TextField {
                            inputMethodHints: Qt.ImhFormattedNumbersOnly
                            id: weightField
                            validator: DoubleValidator { bottom: 20.0; top: 250.0 }
                            font.pointSize: 12.5
                            width: 80
                            height: 28
                        }
                        Text { text: "kg"; font.pointSize: 12.5 }
                    }

                    Row {
                        spacing: 8
                        Text { text: "Jaká je Vaše přibližná výška?"; font.pointSize: 12.5 }
                        TextField {
                            id: heightField
                            validator: DoubleValidator { bottom: 20.0; top: 300.0 }
                            font.pointSize: 12.5
                            width: 80
                            height: 28
                        }
                        Text { text: "cm"; font.pointSize: 12.5 }
                    }

                    Row {
                        spacing: 8
                        Text { text: "Léčíte se s některou z uvedených nemocí?"; font.pointSize: 12.5 }
                        ComboBox {
                            id: diseaseCombo
                            model: [
                                    "Ne (Žádné onemocnění)",
                                    "Diabetes 1. typu",
                                    "Diabetes 2. typu",
                                    "Těhotenská cukrovka",
                                    "Prediabetes (Hraniční cukrovka)",
                                    "Onemocnění jater",
                                    "Onemocnění ledvin",
                                    "Srdeční onemocnění",
                                    "Plicní onemocnění",
                                    "Jiné metabolické onemocnění",
                                    "Nevím / Nechci uvádět"
                                ]
                            width: 250
                            height: 28
                            contentItem: Text {
                                text: diseaseCombo.displayText
                                font.pointSize: 12
                                verticalAlignment: Text.AlignVCenter
                            }
                            delegate: ItemDelegate {
                                width: diseaseCombo.width
                                contentItem: Text {
                                    text: modelData
                                    font.pointSize: 12
                                    verticalAlignment: Text.AlignVCenter
                                }
                            }
                        }
                    }

                    Row {
                        spacing: 8
                        Text { text: "Měl/a jste v posledních 48 hodinách inzulin?"; font.pointSize: 12.5 }
                        ComboBox {
                            id: insulinCombo
                            model: ["Ne", "Ano"]
                            width: 100
                            height: 28
                            contentItem: Text {
                                text: insulinCombo.displayText
                                font.pointSize: 12
                                verticalAlignment: Text.AlignVCenter
                            }
                            delegate: ItemDelegate {
                                width: insulinCombo.width
                                contentItem: Text {
                                    text: modelData
                                    font.pointSize: 12
                                    verticalAlignment: Text.AlignVCenter
                                }
                            }
                        }
                    }

                    Row {
                        spacing: 8
                        Text { text: "Jaká je míra Vašeho stresu?   0"; font.pointSize: 12.5 }
                        Slider {
                            id: slider_stress
                            from: 0
                            to: 10
                            stepSize: 1
                            width: 200
                            height: 28
                        }
                        Text { text: "10"; font.pointSize: 12.5 }

                        Item {
                            width: 24
                            height: 24

                            Image {
                                anchors.fill: parent
                                source: "images/circle-question-regular-full.svg"
                                fillMode: Image.PreserveAspectFit
                            }

                            MouseArea {
                                anchors.fill: parent
                                cursorShape: Qt.PointingHandCursor
                                onClicked: popup_help_stress.open()
                            }

                            Popup {
                                id: popup_help_stress
                                modal: true
                                focus: true
                                closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside
                                x: (parent.width - width) / 2
                                y: (parent.height - height) / 2
                                background: null

                                Rectangle {
                                    width: 350
                                    height: 100
                                    color: "white"
                                    radius: 12
                                    border.color: "black"
                                    border.width: 1.2

                                    Text {
                                        anchors.centerIn: parent
                                        text: "Číslo 0 definuje nulový pocit stresu.\nČíslo 10 definuje vysoký pocit stresu."
                                        font.pixelSize: 18
                                        color: "black"
                                    }
                                }
                            }
                        }
                    }

                    Row {
                        spacing: 8
                        Text { text: "Kdy jste přibližně naposledy jedl/a?"; font.pointSize: 12.5 }
                        ComboBox {
                            id: lastMealCombo
                            model: [
                                "Před méně než 30 minutami",
                                "Před 30 až 60 minutami",
                                "Před 1 až 2 hodinami",
                                "Před více než 2 hodinami"
                            ]
                            width: 270
                            height: 28
                            contentItem: Text {
                                text: lastMealCombo.displayText
                                font.pointSize: 12
                                verticalAlignment: Text.AlignVCenter
                            }
                            delegate: ItemDelegate {
                                width: lastMealCombo.width
                                contentItem: Text {
                                    text: modelData
                                    font.pointSize: 12
                                    verticalAlignment: Text.AlignVCenter
                                }
                            }
                        }
                    }

                    Row {
                        spacing: 8
                        Text { text: "Jaký byl přibližný typ posledního jídla?"; font.pointSize: 12.5 }
                        ComboBox {
                            id: foodTypeCombo
                            model: [
                                "Vysokosacharidové",
                                "Tukové / bílkovinné",
                                "Vyvážené",
                                "Nízkosacharidové",
                                "Nevím / Nechci uvádět"
                            ]
                            width: 270
                            height: 28
                            contentItem: Text {
                                text: foodTypeCombo.displayText
                                font.pointSize: 12.5
                                verticalAlignment: Text.AlignVCenter
                            }
                            delegate: ItemDelegate {
                                width: foodTypeCombo.width
                                contentItem: Text {
                                    text: modelData
                                    font.pointSize: 12
                                    verticalAlignment: Text.AlignVCenter
                                }
                            }
                        }
                        Item {
                            width: 24
                            height: 24

                            Image {
                                anchors.fill: parent
                                source: "images/circle-question-regular-full.svg"
                                fillMode: Image.PreserveAspectFit
                            }

                            MouseArea {
                                anchors.fill: parent
                                cursorShape: Qt.PointingHandCursor
                                onClicked: popup_help_food.open()
                            }

                            Popup {
                                id: popup_help_food
                                modal: true
                                focus: true
                                closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside
                                anchors.centerIn: Overlay.overlay   // správné vystředění nad aplikací
                                width: 750
                                height: 750
                                background: null

                                Rectangle {
                                    anchors.fill: parent
                                    color: "white"
                                    radius: 12
                                    border.color: "black"
                                    border.width: 1.2

                                    ScrollView {
                                        anchors.fill: parent
                                        anchors.margins: 16

                                        Text {
                                            id: foodText
                                            wrapMode: Text.WordWrap
                                            horizontalAlignment: Text.AlignLeft
                                            font.pixelSize: 18
                                            color: "black"
                                            text:
                                                "• Vysokosacharidové:\n" +
                                                "  - Vysoký podíl sacharidů, obvykle z celkového energetického příjmu\n" +
                                                "  - Příklady: těstoviny, rýže, brambory, pečivo, ovoce, sladkosti\n\n" +

                                                "• Tukové / bílkovinné:\n" +
                                                "  - Bohatá na bílkoviny a tuky, s minimálním množstvím sacharidů\n" +
                                                "  - Příklady: maso, ryby, vejce, sýry, ořechy, semínka, zdravé tuky (avokádo, olivový olej)\n\n" +

                                                "• Vyvážené:\n" +
                                                "  - Vyvážený poměr sacharidů, bílkovin a tuků – všechny potřebné živiny\n" +
                                                "  - Příklady:\n" +
                                                "    • Kuřecí maso s celozrnnou rýží a zeleninovým salátem\n" +
                                                "    • Ryba pečená s batáty a brokolicí\n" +
                                                "    • Tofu s celozrnnými těstovinami a zeleninou\n" +
                                                "    • Vaječná omeleta s celozrnným chlebem a zeleninou\n" +
                                                "    • Luštěninový salát s quinoa a zeleninou\n\n" +

                                                "• Nízkosacharidové:\n" +
                                                "  - Nízký obsah sacharidů (obvykle do 130 g/den), preferují se bílkoviny a tuky\n" +
                                                "  - Příklady:\n" +
                                                "    • Grilované kuře s brokolicí\n" +
                                                "    • Pečený losos se špenátem\n" +
                                                "    • Hovězí steak s květákovou kaší\n" +
                                                "    • Cuketové špagety s kuřecím masem\n" +
                                                "    • Salát s tuňákem a avokádem\n" +
                                                "    • Květákové placičky\n" +
                                                "    • Míchaná vejce se zeleninou\n" +
                                                "    • Omeleta se sýrem a šunkou"
                                        }
                                    }
                                }


                            }
                        }
                    }

                    Row {
                        spacing: 8
                        Text { text: "Držíte aktuálně dietu nebo půst?"; font.pointSize: 12.5 }
                        ComboBox {
                            id: dietCombo
                            model: [
                                "Ne",
                                "Ano - Ketogenní dieta",
                                "Ano - Půst (>12 hodin)",
                                "Ano - Hladovění"
                            ]
                            width: 200
                            height: 28
                            contentItem: Text {
                                text: dietCombo.displayText
                                font.pointSize: 12
                                verticalAlignment: Text.AlignVCenter
                            }
                            delegate: ItemDelegate {
                                width: dietCombo.width
                                contentItem: Text {
                                    text: modelData
                                    font.pointSize: 12
                                    verticalAlignment: Text.AlignVCenter
                                }
                            }
                        }
                    }

                    Row {
                        spacing: 8
                        Text { text: "Jak často se věnujete fyzické aktivitě?"; font.pointSize: 12.5 }
                        ComboBox {
                            id: sportsCombo
                            model: [
                                    "Vůbec",
                                    "Občas (1x – 2x týdně)",
                                    "Pravidelně (3x – 4x týdně)",
                                    "Intenzivně (5x a více týdně)",
                                    "Každý den"
                                ]
                            width: 220
                            height: 28
                            contentItem: Text {
                                text: sportsCombo.displayText
                                font.pointSize: 12
                                verticalAlignment: Text.AlignVCenter
                            }
                            delegate: ItemDelegate {
                                width: sportsCombo.width
                                contentItem: Text {
                                    text: modelData
                                    font.pointSize: 12
                                    verticalAlignment: Text.AlignVCenter
                                }
                            }
                        }
                    }

                    Row {
                        spacing: 8
                        Text { text: "Kouříte?"; font.pointSize: 12.5 }
                        ComboBox {
                            id: smokingCombo
                            model: ["Ne", "Ano"]
                            width: 100
                            height: 28
                            contentItem: Text {
                                text: smokingCombo.displayText
                                font.pointSize: 12
                                verticalAlignment: Text.AlignVCenter
                            }
                            delegate: ItemDelegate {
                                width: smokingCombo.width
                                contentItem: Text {
                                    text: modelData
                                    font.pointSize: 12
                                    verticalAlignment: Text.AlignVCenter
                                }
                            }
                        }
                    }

                    Row {
                        spacing: 8
                        Text { text: "Znáte svou glukózu v krvi?"; font.pointSize: 12.5 }
                        TextField {
                            id: glucoseField
                            inputMethodHints: Qt.ImhFormattedNumbersOnly
                            validator: DoubleValidator { bottom: 0.0; top: 50.0 }
                            font.pointSize: 12.5
                            width: 80
                            height: 28
                        }
                        Text { text: "mmol/l"; font.pointSize: 12.5 }
                    }

                    Row {
                        spacing: 8
                        Text { text: "Měření glukózy v krvi proběhlo na lačno?"; font.pointSize: 12.5 }
                        ComboBox {
                            id: fastingCombo
                            model: ["Ne", "Ano"]
                            width: 100
                            height: 28
                            contentItem: Text {
                                text: fastingCombo.displayText
                                font.pointSize: 12
                                verticalAlignment: Text.AlignVCenter
                            }
                            delegate: ItemDelegate {
                                width: fastingCombo.width
                                contentItem: Text {
                                    text: modelData
                                    font.pointSize: 12
                                    verticalAlignment: Text.AlignVCenter
                                }
                            }
                        }
                    }
                }
            }
        }

        Rectangle {
            width: parent.width / 2 - 170
            height: parent.height
            color: "transparent"
            border.color: "#000000"//"#888"
            border.width: 1
            radius: 4

            Rectangle {
                width: 180
                height: 28
                color: "white"
                border.color: "#000000"//"#888"
                radius: 10
                anchors.left: parent.left
                anchors.leftMargin: 10
                anchors.top: parent.top
                anchors.topMargin: -14

                Text {
                    anchors.centerIn: parent
                    text: "Měření veličin"
                    font.bold: true
                    font.pointSize: 12.5
                    color: "#444"
                }
            }

            ScrollView {
                anchors.fill: parent
                anchors.margins: 20
                anchors.topMargin: 40
                anchors.leftMargin: 20

                Column {
                    width: parent.width
                    spacing: 40

                    Row {
                        spacing: 8
                        Text { text: "Odhadovaná koncentrace acetonu:"; font.pointSize: 12.5 }
                        TextField { readOnly: true; font.pointSize: 12.5; width: 80; height: 28; text: acetone.toFixed(3) }
                        Text { text: "ppm"; font.pointSize: 12.5 }
                    }

                    Row {
                        spacing: 8
                        Text { text: "Odhadovaná koncentrace ethanolu:"; font.pointSize: 12.5 }
                        TextField { readOnly: true; font.pointSize: 12.5; width: 80; height: 28; text: ethanol.toFixed(3) }
                        Text { text: "ppm"; font.pointSize: 12.5 }
                    }

                    Row {
                        spacing: 8
                        Text { text: "Hm. průtok:"; font.pointSize: 12.5 }
                        TextField { readOnly: true; font.pointSize: 12.5; width: 80; height: 28; text: flow.toFixed(3) }
                        Text { text: "slm"; font.pointSize: 12.5 }
                    }

                    Row {
                        spacing: 8
                        Text { text: "Teplota dechu:"; font.pointSize: 12.5 }
                        TextField { readOnly: true; font.pointSize: 12.5; width: 80; height: 28; text: temperature.toFixed(2) }
                        Text { text: "°C"; font.pointSize: 12.5 }
                    }

                    Row {
                        spacing: 8
                        Text { text: "Vlhkost dechu:"; font.pointSize: 12.5 }
                        TextField { readOnly: true; font.pointSize: 12.5; width: 80; height: 28; text: humidity.toFixed(2) }
                        Text { text: "%"; font.pointSize: 12.5 }
                    }

                    Row {
                        spacing: 8
                        Text { text: "Atmosférický tlak:"; font.pointSize: 12.5 }
                        TextField { readOnly: true; font.pointSize: 12.5; width: 80; height: 28; text: pressure.toFixed(2) }
                        Text { text: "hPa"; font.pointSize: 12.5 }
                    }

                    Row {
                        anchors.horizontalCenter: parent.horizontalCenter
                        height: 36
                        spacing: 15

                        Button {
                            id: sendbutton
                            width: 140
                            height: 36
                            text: "Odeslat"
                            font.pointSize: 12
                            background: Rectangle {
                                radius: 10
                                border.color: "black"
                                border.width: 1
                                color: "lightgray"
                            }

                            property string errorText: ""

                            Popup {
                                id: errorPopup
                                modal: true
                                focus: true
                                closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside
                                x: (parent.width - width) / 2
                                y: (parent.height - height) / 2
                                background: null

                                Rectangle {
                                    width: 400
                                    height: 150
                                    color: "white"
                                    radius: 12
                                    border.color: "black"
                                    border.width: 1.2

                                    Column {
                                        anchors.fill: parent
                                        anchors.margins: 16
                                        spacing: 12

                                        Text {
                                            id: errorTextItem
                                            text: ""                     // <-- text se doplní z onClicked
                                            wrapMode: Text.WordWrap
                                            font.pixelSize: 16
                                            color: "black"
                                        }

                                        Button {
                                            anchors.horizontalCenter: parent.horizontalCenter
                                            width: 80
                                            height: 28
                                            text: "OK"
                                            background: Rectangle {
                                                radius: 8
                                                color: "lightgray"
                                                border.color: "black"
                                                border.width: 1
                                            }
                                            onClicked: errorPopup.close()
                                        }
                                    }
                                }
                            }




                            onClicked: {

                                let errors = []

                                if (genderCombo.currentIndex === -1)
                                    errors.push("Zvolte své pohlaví.")
                                if (ageField.text.trim() === "" || parseInt(ageField.text) <= 0)
                                    errors.push("Zadejte platný věk.")
                                if (weightField.text.trim() === "" || parseFloat(weightField.text.replace(",", ".")) <= 0)
                                    errors.push("Zadejte platnou váhu.")
                                if (heightField.text.trim() === "" || parseFloat(heightField.text.replace(",", ".")) <= 0)
                                    errors.push("Zadejte platnou výšku.")
                                if (diseaseCombo.currentIndex === -1)
                                    errors.push("Zvolte nemoc.")
                                if (insulinCombo.currentIndex === -1)
                                    errors.push("Zvolte informaci o inzulinu.")
                                if (lastMealCombo.currentIndex === -1)
                                    errors.push("Zvolte čas posledního jídla.")
                                if (foodTypeCombo.currentIndex === -1)
                                    errors.push("Zvolte typ posledního jídla.")
                                if (dietCombo.currentIndex === -1)
                                    errors.push("Zvolte informaci o keto dietě.")
                                if (sportsCombo.currentIndex === -1)
                                    errors.push("Zvolte délku sportování.")
                                if (smokingCombo.currentIndex === -1)
                                    errors.push("Zvolte kouření.")

                                // Glukóza: povinná pro všechny režimy ("všechny data všude")
                                if (glucoseField.text.trim() === "" || parseFloat(glucoseField.text.replace(",", ".")) <= 0)
                                    errors.push("Zadejte hodnotu glukózy.")

                                if (appSettings.processingMode === 1) {
                                    if (!appSettings.csvExportPath || appSettings.csvExportPath.trim() === "")
                                        errors.push("Vyberte prosím cílový .csv soubor v Nastavení.")
                                }

                                if (fastingCombo.currentIndex === -1)
                                    errors.push("Zvolte informaci o lačnění.")

                                if (isNaN(acetone) || isNaN(ethanol) || isNaN(flow) || isNaN(temperature) || isNaN(humidity) || isNaN(pressure))
                                {
                                    errors.push("Některé senzorové hodnoty nejsou dostupné.. Prosím, proveďte měření ještě jednou.")
                                }

                                if (errors.length > 0) {
                                    errorTextItem.text = errors.join("\n")   // nastaví text uvnitř popupu
                                    errorPopup.open()                        // otevře popup

                                } else {
                                    console.log("Formulář je platný, pokračuji...")
                                    saveCurrentData()

                                    console.log("Připravuji data...")

                                    // Výpočet BMI z váhy a výšky
                                    var w = parseFloat(weightField.text.replace(",", "."))
                                    var h = parseFloat(heightField.text.replace(",", "."))
                                    var bmiValue = (h > 0) ? (w / ((h / 100.0) * (h / 100.0))) : 0.0

                                    var glucoseValue = 0.0
                                    if (glucoseField.text.trim() !== "") {
                                        glucoseValue = parseFloat(glucoseField.text.replace(",", ".")) || 0.0
                                    }

                                    // STRUKTURA DAT PRO SERVER NEBO CSV
                                    var data = {
                                        // Vnořený dotazník
                                        "questionnaire": {
                                            "age": parseInt(ageField.text) || 0,
                                            "weight": w,
                                            "height": h,
                                            "disease": diseaseCombo.currentIndex,
                                            "insulin": insulinCombo.currentIndex,
                                            "lastmeal": lastMealCombo.currentIndex,
                                            "foodtype": foodTypeCombo.currentIndex,
                                            "diet": dietCombo.currentIndex,
                                            "sports": sportsCombo.currentIndex,
                                            "smoking": smokingCombo.currentIndex,
                                            "glucose": glucoseValue,
                                            "fasting": fastingCombo.currentIndex,
                                            "gender": genderCombo.currentIndex,
                                            "stress": slider_stress.value,
                                            "bmi": Math.round(bmiValue * 100) / 100,
                                            "acetone_ppm": typeof acetone !== 'undefined' ? acetone : 0.0,
                                            "ethanol_ppm": typeof ethanol !== 'undefined' ? ethanol : 0.0
                                        },

                                        // Surová data ze senzorů (celý Embedded JSON)
                                        "acetone_baseline": rawEmbeddedData.acetone_baseline || 0.0,
                                        "acetone_diff": rawEmbeddedData.acetone_diff || 0.0,
                                        "acetone_peak": rawEmbeddedData.acetone_peak || 0.0,
                                        "battery": rawEmbeddedData.battery || {"percentage": 0, "temperature_1": 0.0, "temperature_2": 0.0},
                                        "ethanol_ratio": rawEmbeddedData.ethanol_ratio || 0.0,
                                        "flow": rawEmbeddedData.flow || 0.0,
                                        "humidity": rawEmbeddedData.humidity || 0.0,
                                        "pressure": rawEmbeddedData.pressure || 0.0,
                                        "primary_measurement": rawEmbeddedData.primary_measurement || {"bus_voltage_V": 0.0, "current_mA": 0.0, "power_mW": 0.0},
                                        "secondary_measurement": rawEmbeddedData.secondary_measurement || {},
                                        "temperature": rawEmbeddedData.temperature || 0.0
                                    }

                                    // Lokální záloha odesílaných dat
                                    if (json_doc.file_save_data("last_sent_data.json", data)) {
                                        console.log("Odeslaná data zálohována lokálně.")
                                    } else {
                                        console.log("Chyba při lokálním ukládání odeslaných dat.")
                                    }

                                    // Pripojeni do zive lokalni historie
                                    var historyRecord = {
                                        "gender": data.questionnaire.gender,
                                        "smoking": data.questionnaire.smoking,
                                        "disease": data.questionnaire.disease,
                                        "age": data.questionnaire.age,
                                        "bmi": data.questionnaire.bmi,
                                        "glucose": data.questionnaire.glucose,
                                        "acetone_ppm": data.questionnaire.acetone_ppm,
                                        "ethanol_ppm": data.questionnaire.ethanol_ppm,
                                        "temperature": data.temperature,
                                        "flow": data.flow,
                                        "humidity": data.humidity,
                                        "pressure": data.pressure
                                    }
                                    addToHistory(historyRecord)

                                    if (appSettings.processingMode === 1) {
                                        // Hlavička CSV (zapíše se, pokud je soubor prázdný)
                                        var csvHeader = [
                                            "age", "weight", "height", "disease", "insulin",
                                            "lastmeal", "foodtype", "diet", "sports", "smoking",
                                            "glucose", "fasting", "gender", "stress", "bmi",
                                            "acetone_ppm", "ethanol_ppm",
                                            "temperature", "humidity", "pressure", "flow",
                                            "acetone_baseline", "acetone_diff", "acetone_peak", "ethanol_ratio",
                                            "battery_percentage", "battery_temperature_1", "battery_temperature_2",
                                            "primary_bus_voltage_V", "primary_current_mA", "primary_power_mW",
                                            "CH1_bus_voltage_V", "CH1_current_mA", "CH1_power_mW",
                                            "CH2_bus_voltage_V", "CH2_current_mA", "CH2_power_mW",
                                            "CH3_bus_voltage_V", "CH3_current_mA", "CH3_power_mW"
                                        ].join(";")

                                        // ULOŽENÍ DO CSV
                                        var csvRow = [
                                            data.questionnaire.age,
                                            data.questionnaire.weight,
                                            data.questionnaire.height,
                                            data.questionnaire.disease,
                                            data.questionnaire.insulin,
                                            data.questionnaire.lastmeal,
                                            data.questionnaire.foodtype,
                                            data.questionnaire.diet,
                                            data.questionnaire.sports,
                                            data.questionnaire.smoking,
                                            data.questionnaire.glucose,
                                            data.questionnaire.fasting,
                                            data.questionnaire.gender,
                                            data.questionnaire.stress,
                                            data.questionnaire.bmi,
                                            data.questionnaire.acetone_ppm,
                                            data.questionnaire.ethanol_ppm,
                                            data.temperature,
                                            data.humidity,
                                            data.pressure,
                                            data.flow,
                                            data.acetone_baseline,
                                            data.acetone_diff,
                                            data.acetone_peak,
                                            data.ethanol_ratio,
                                            data.battery.percentage,
                                            data.battery.temperature_1,
                                            data.battery.temperature_2,
                                            data.primary_measurement.bus_voltage_V,
                                            data.primary_measurement.current_mA,
                                            data.primary_measurement.power_mW,
                                            data.secondary_measurement.CH1_bus_voltage_V || 0.0,
                                            data.secondary_measurement.CH1_current_mA || 0.0,
                                            data.secondary_measurement.CH1_power_mW || 0.0,
                                            data.secondary_measurement.CH2_bus_voltage_V || 0.0,
                                            data.secondary_measurement.CH2_current_mA || 0.0,
                                            data.secondary_measurement.CH2_power_mW || 0.0,
                                            data.secondary_measurement.CH3_bus_voltage_V || 0.0,
                                            data.secondary_measurement.CH3_current_mA || 0.0,
                                            data.secondary_measurement.CH3_power_mW || 0.0
                                        ].join(";")
                                        
                                        var success = json_doc.append_line_to_file(appSettings.csvExportPath, csvRow, csvHeader)
                                        if (success) {
                                            errorTextItem.text = "Data byla úspěšně uložena do CSV souboru."
                                            errorPopup.open()
                                        } else {
                                            errorTextItem.text = "Chyba při zápisu do CSV souboru!"
                                            errorPopup.open()
                                        }
                                    } else {
                                        // ODESLÁNÍ NA SERVER PŘES TCP
                                        console.log("Odesílám data na server...")
                                        tcpClient.sendData(data)
                                    }

                                }
                            }

                        }

                        Item {
                            width: 24
                            height: 24
                             anchors.verticalCenter: sendbutton.verticalCenter

                            Image {
                                anchors.fill: parent
                                source: "images/circle-question-regular-full.svg"
                                fillMode: Image.PreserveAspectFit
                            }

                            MouseArea {
                                anchors.fill: parent
                                cursorShape: Qt.PointingHandCursor
                                onClicked: popup_help_send.open()
                            }

                            Popup {
                                id: popup_help_send
                                modal: true
                                focus: true
                                closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside
                                anchors.centerIn: Overlay.overlay   // správné vystředění nad aplikací
                                width: 680
                                height: 140
                                background: null

                                Rectangle {
                                    anchors.fill: parent
                                    color: "white"
                                    radius: 12
                                    border.color: "black"
                                    border.width: 1.2

                                    ScrollView {
                                        anchors.fill: parent
                                        anchors.margins: 16

                                        Text {
                                            id: sendtext
                                            wrapMode: Text.WordWrap
                                            horizontalAlignment: Text.AlignHCenter
                                            font.pixelSize: 18
                                            color: "black"
                                            text: "Tento dotazník je zcela anonymní a odesláním souhlasíte se zpracováním dat.\n" +
                                                  "Naměřená data budou využita výhradně pro účely diplomové práce.\n" +
                                                  "Všechna naměřená data jsou pečlivě zabezpečena."
                                        }
                                    }
                                }


                            }
                        }

                    }
                }
            }

        }
    }

    Connections {
            target: tcpClient

            function onUploadFinished(success, message) {

                // Nastavím text zprávy
                if (success) {
                    errorTextItem.text = message
                } else {
                    errorTextItem.text = message
                }

                // OTEVŘU POPUP
                errorPopup.open()

                console.log("Info: " + message)
            }
        }

    Connections {
            target: serialComm // instance CSerialCommunication z main.cpp

            // Když přijdou data, automaticky se vyplní
            function onNewDataReceived(act, eth, temp, hum, press, fl) {
                console.log("Data přijata (Auto): " + act + " ppm")

                acetone = act
                ethanol = eth
                temperature = temp
                humidity = hum
                pressure = press
                flow = fl

                statusIndicator.color = "green"
            }

            // Celý surový JSON z Embedded uložit pro odeslání na server
            function onRawJsonReceived(rawData) {
                console.log("Celý Embedded JSON přijat a uložen do rawEmbeddedData")
                rawEmbeddedData = rawData
            }

            // Informace o připojení
            function onConnectionStatusChanged(connected, portName) {
                if (connected) {
                    console.log("Zařízení nalezeno na portu: " + portName)
                    statusText.text = "Připojeno (" + portName + ")"
                } else {
                    statusText.text = "Hledám zařízení..."
                    statusIndicator.color = "red"
                }
            }
        }

}

