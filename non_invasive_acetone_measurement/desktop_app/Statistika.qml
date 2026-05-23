import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15

Item {
    id: statsRoot

    //  DATA - levý sloupec
    property int    totalItems:      0
    property int    totalMale:       0
    property int    totalFemale:     0
    property int    totalSmokers:    0
    property int    totalNonSmokers: 0
    property int    totalDiabetic:   0
    property string avgBmi:          "–"
    property string avgAge:          "–"
    property int    minAge:          0
    property int    maxAge:          0
    property string avgGlucose:      "–"
    property string minGlucose:      "–"
    property string maxGlucose:      "–"

    // DATA - pravý sloupec
    property string avgAcetone:   "–"
    property string minAcetone:   "–"
    property string maxAcetone:   "–"
    property string avgEthanol:   "–"
    property string minEthanol:   "–"
    property string maxEthanol:   "–"
    property string avgFlow:      "–"
    property string avgTemp:      "–"
    property string avgHumidity:  "–"
    property string avgPressure:  "–"

    Component.onCompleted: calculateStatistics()

    function calculateStatistics() {
        var db = (typeof json_doc !== "undefined")
                    ? json_doc.file_load_data("history.json") : null
        if (!db) return

        var hist = db["rows"] || []
        if (hist.length === 0) return

        totalItems = hist.length

        // Levý sloupec
        var dCount         = 0
        var maleCount      = 0
        var femaleCount    = 0
        var smokerCount    = 0
        var nonSmokerCount = 0
        var bmiSum         = 0
        var ageSum         = 0
        var glucoseSum     = 0, glucoseCount = 0
        var minGluc        = 999999, maxGluc = 0
        minAge = 999; maxAge = 0

        // Pravý sloupec
        var acetoneSum  = 0, acetoneCount = 0, minAce = 999999, maxAce = 0
        var ethanolSum  = 0, ethanolCount = 0, minEth = 999999, maxEth = 0
        var flowSum     = 0, flowCount    = 0
        var tempSum     = 0, tempCount    = 0
        var humSum      = 0, humCount     = 0
        var pressSum    = 0, pressCount   = 0

        for (var i = 0; i < hist.length; i++) {
            var r = hist[i]

            // Pohlaví: 0 = muž, 1 = žena
            if (r.gender === 0)      maleCount++
            else if (r.gender === 1) femaleCount++

            // Kouření: 0 = nekuřák, ostatní = kuřák
            if (r.smoking === 0) nonSmokerCount++
            else                 smokerCount++

            // Diabetes Typ 1 (index 1) a Typ 2 (index 2)
            if (r.disease === 1 || r.disease === 2) dCount++

            var bmi = r.bmi || 0
            var age = r.age || 0
            bmiSum += bmi
            ageSum += age
            if (age > 0 && age < minAge) minAge = age
            if (age > maxAge)            maxAge = age

            var gluc = r.glucose || 0
            if (gluc > 0) {
                glucoseSum += gluc; glucoseCount++
                if (gluc < minGluc) minGluc = gluc
                if (gluc > maxGluc) maxGluc = gluc
            }

            var ace = r.acetone_ppm || 0
            if (ace > 0) {
                acetoneSum += ace; acetoneCount++
                if (ace < minAce) minAce = ace
                if (ace > maxAce) maxAce = ace
            }

            var eth = r.ethanol_ppm || 0
            if (eth > 0) {
                ethanolSum += eth; ethanolCount++
                if (eth < minEth) minEth = eth
                if (eth > maxEth) maxEth = eth
            }

            var fl = r.flow || 0
            if (fl > 0) { flowSum += fl; flowCount++ }

            var tmp = r.temperature || 0
            if (tmp > 0) { tempSum += tmp; tempCount++ }

            var hum = r.humidity || 0
            if (hum > 0) { humSum += hum; humCount++ }

            var prs = r.pressure || 0
            if (prs > 0) { pressSum += prs; pressCount++ }
        }

        totalMale       = maleCount
        totalFemale     = femaleCount
        totalSmokers    = smokerCount
        totalNonSmokers = nonSmokerCount
        totalDiabetic   = dCount
        avgBmi          = (bmiSum / totalItems).toFixed(1)
        avgAge          = (ageSum / totalItems).toFixed(1)
        avgGlucose      = glucoseCount > 0 ? (glucoseSum / glucoseCount).toFixed(1) : "–"
        minGlucose      = glucoseCount > 0 ? minGluc.toFixed(1) : "–"
        maxGlucose      = glucoseCount > 0 ? maxGluc.toFixed(1) : "–"

        avgAcetone      = acetoneCount > 0 ? (acetoneSum / acetoneCount).toFixed(2) : "–"
        minAcetone      = acetoneCount > 0 ? minAce.toFixed(2) : "–"
        maxAcetone      = acetoneCount > 0 ? maxAce.toFixed(2) : "–"
        avgEthanol      = ethanolCount > 0 ? (ethanolSum / ethanolCount).toFixed(2) : "–"
        minEthanol      = ethanolCount > 0 ? minEth.toFixed(2) : "–"
        maxEthanol      = ethanolCount > 0 ? maxEth.toFixed(2) : "–"
        avgFlow         = flowCount  > 0 ? (flowSum  / flowCount).toFixed(2)  : "–"
        avgTemp         = tempCount  > 0 ? (tempSum  / tempCount).toFixed(1)  : "–"
        avgHumidity     = humCount   > 0 ? (humSum   / humCount).toFixed(1)   : "–"
        avgPressure     = pressCount > 0 ? (pressSum / pressCount).toFixed(1) : "–"
    }

    // COMPONENT
    component StatRow: Row {
        spacing: 10

        required property string label
        required property string value

        Text {
            text: label + ":"
            font.bold: true
            font.pointSize: 12.5
            color: "#333"
            width: 220
        }
        Text {
            text: value
            font.pointSize: 12.5
            color: "#555"
        }
    }

    // LAYOUT
    Row {
        anchors.fill: parent
        anchors.margins: 20
        spacing: 20

        // LEVÝ PANEL
        Rectangle {
            width:  (parent.width - 20) / 2
            height: parent.height
            color:  "transparent"
            border.color: "#000000"
            border.width: 1
            radius: 4

            Rectangle {
                width:  140
                height: 28
                color:  "white"
                border.color: "#000000"
                radius: 10
                anchors.left:       parent.left
                anchors.leftMargin: 10
                anchors.top:        parent.top
                anchors.topMargin:  -14

                Text {
                    anchors.centerIn: parent
                    text:           "Statistika"
                    font.bold:      true
                    font.pointSize: 12.5
                    color:          "#444"
                }
            }

            ScrollView {
                anchors.fill:       parent
                anchors.margins:    20
                anchors.topMargin:  35
                anchors.leftMargin: 20

                Column {
                    width:   parent.width
                    spacing: 18

                    StatRow { label: "Počet měření";      value: totalItems.toString() }
                    StatRow { label: "Počet mužů";        value: totalMale.toString() }
                    StatRow { label: "Počet žen";         value: totalFemale.toString() }
                    StatRow { label: "Počet kuřáků";      value: totalSmokers.toString() }
                    StatRow { label: "Počet nekuřáků";    value: totalNonSmokers.toString() }
                    StatRow { label: "Průměrné BMI";      value: avgBmi }
                    StatRow { label: "Průměrný věk";      value: avgAge + " let" }
                    StatRow { label: "Nejvyšší věk";      value: maxAge.toString() + " let" }
                    StatRow { label: "Nejnižší věk";      value: minAge === 999 ? "–" : minAge.toString() + " let" }
                    StatRow { label: "Počet diabetiků";   value: totalDiabetic.toString() }
                    StatRow { label: "Průměrná glukóza";  value: avgGlucose === "–" ? "–" : avgGlucose + " mmol/L" }
                    StatRow { label: "Nejvyšší glukóza";  value: maxGlucose === "–" ? "–" : maxGlucose + " mmol/L" }
                    StatRow { label: "Nejnižší glukóza";  value: minGlucose === "–" ? "–" : minGlucose + " mmol/L" }
                }
            }
        }

        // PRAVÝ PANEL
        Rectangle {
            width:  (parent.width - 20) / 2
            height: parent.height
            color:  "transparent"
            border.color: "#000000"
            border.width: 1
            radius: 4

            Rectangle {
                width:  190
                height: 28
                color:  "white"
                border.color: "#000000"
                radius: 10
                anchors.left:       parent.left
                anchors.leftMargin: 10
                anchors.top:        parent.top
                anchors.topMargin:  -14

                Text {
                    anchors.centerIn: parent
                    text:           "Data ze senzorů"
                    font.bold:      true
                    font.pointSize: 12.5
                    color:          "#444"
                }
            }

            ScrollView {
                anchors.fill:       parent
                anchors.margins:    20
                anchors.topMargin:  35
                anchors.leftMargin: 20

                Column {
                    width:   parent.width
                    spacing: 18

                    StatRow { label: "Průměrná konc. acetonu";  value: avgAcetone  === "–" ? "–" : avgAcetone  + " ppm" }
                    StatRow { label: "Nejvyšší konc. acetonu";  value: maxAcetone  === "–" ? "–" : maxAcetone  + " ppm" }
                    StatRow { label: "Nejnižší konc. acetonu";  value: minAcetone  === "–" ? "–" : minAcetone  + " ppm" }
                    StatRow { label: "Průměrná konc. ethanolu"; value: avgEthanol  === "–" ? "–" : avgEthanol  + " ppm" }
                    StatRow { label: "Nejvyšší konc. ethanolu"; value: maxEthanol  === "–" ? "–" : maxEthanol  + " ppm" }
                    StatRow { label: "Nejnižší konc. ethanolu"; value: minEthanol  === "–" ? "–" : minEthanol  + " ppm" }
                    StatRow { label: "Průměrný hm. průtok";     value: avgFlow     === "–" ? "–" : avgFlow     + " slm" }
                    StatRow { label: "Průměrná teplota dechu";  value: avgTemp     === "–" ? "–" : avgTemp     + " °C"  }
                    StatRow { label: "Průměrná vlhkost dechu";  value: avgHumidity === "–" ? "–" : avgHumidity + " %"   }
                    StatRow { label: "Průměrný atm. tlak";      value: avgPressure === "–" ? "–" : avgPressure + " hPa" }
                }
            }
        }
    }
}
