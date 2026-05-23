import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15

Item {
    Row {
        anchors.fill: parent
        anchors.margins: 20
        spacing: 20

        Rectangle {
            width:  parent.width
            height: parent.height
            color:  "transparent"
            border.color: "#000000"
            border.width: 1
            radius: 4

            Rectangle {
                width:  180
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
                    text:           "Informace o zařízení"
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

                Text {
                    width:      parent.width - 40
                    wrapMode:   Text.WordWrap
                    textFormat: Text.RichText
                    font.pointSize: 11
                    color: "#222"
                    text: "
<h2>O zařízení</h2>

<p>Zařízení je výhradně určeno pro neinvazivní měření acetonu v dechu, v rámci diplomové práce
<i>Návrh a realizace zařízení pro neinvazivní měření acetonu v dechu</i>.</p>
<p>Naměřená data budou využita výhradně pro účely diplomové práce.</p>
<p>Naměřená data jsou pečlivě zabezpečena a jejich přenos mezi klientem a serverem je šifrován.</p>

<h2>Cíle diplomové práce</h2>

<p>Diplomová práce se zabývá měřením acetonu v dechu a jeho využitím v oblasti zdravotnictví
a veterinářství, zejména v korelaci s neinvazivním měřením hladiny cukru v krvi.</p>
<p>Součástí práce je návrh a realizace funkčního prototypu zařízení s důrazem na mobilitu,
energetickou efektivitu a ergonomii, včetně návrhu elektroniky, mechanického provedení a napájení.</p>
<p>Naměřená data jsou v reálném čase přenášena do počítače prostřednictvím sériové linky
a reprezentována v této aplikaci, popř. na straně serveru.</p>
<p>Funkčnost zařízení byla ověřena v laboratorních podmínkách. Práce také zhodnocuje možnosti
využití a integrace zařízení do systémů ochrany obyvatelstva.</p>

<h2>Jak správně měřit?</h2>

<p>1. Před sebou byste měl/a mít aplikaci s dotazníkem a přenosné zařízení.</p>
<p>2. Ujistěte se prosím, že:</p>
<ul>
  <li>zařízení je zapnuto,</li>
  <li>zařízení je probuzeno z režimu spánku.</li>
</ul>
<p>3. Nepřikládejte rty přímo k náustku přístroje.</p>
<p>4. Plynule vydechněte do přístroje.</p>
<p>5. Po chvíli můžete naměřená data vidět v aplikaci.</p>
<p>5. Nyní můžete vyplnit anonymní dotazník a stisknout tlačítko Odeslat.</p>

<h2>Další informace</h2>

<p>Prosím, nepoškozujte záměrně zařízení.</p>
<p>Pokud se naskytne nějaká neočekávaná chyba, prosím kontaktujte mne na můj e-mail:</p>
<ul>
  <li>p_juran@utb.cz</li>
</ul>
<p>Děkuji za pochopení a účast.<br/>S pozdravem, Patrik Juráň</p>
                    "
                }
            }
        }
    }
}
