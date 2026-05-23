<?php

// Proměnné pro připojení k databázi (jméno, heslo, název databáze
// která je vytvořena přes XAMPP

$hostname = "localhost";
$username = "root";
$password = "database1";
$database = "esp32_merici_zarizeni";

// Připojujeme se vzdáleně k databázi pomocí localhostu (hostname), jména a hesla - root a  je nutno zadat i název databáze

$conn = mysqli_connect($hostname, $username, $password, $database);

// Hlášení, jestli připojení bylo úspěšné, či nikoliv

if (!$conn) {
    die("Připojení selhalo " . mysqli_connect_error());
}

echo "Připojení je OK";

// Podmínka pro zkontrolování, jestli byl opravdu požadavek poslán metodou GET

if ($_SERVER["REQUEST_METHOD"] == "GET") {

    // Načítání dat z URL query parametrů a následné ošetření proti SQL injections
    // a zabraňuje tak možnému základnímu útoku na databázi 

    $teplota = mysqli_real_escape_string($conn, $_GET["teplota"]);
    $vlhkost = mysqli_real_escape_string($conn, $_GET["vlhkost"]);
    $tlak = mysqli_real_escape_string($conn, $_GET["tlak"]);
    $pm10 = mysqli_real_escape_string($conn, $_GET["pm10"]);
    $pm4 = mysqli_real_escape_string($conn, $_GET["pm4"]);
    $pm25 = mysqli_real_escape_string($conn, $_GET["pm25"]);
    $pm1 = mysqli_real_escape_string($conn, $_GET["pm1"]);
    $co2 = mysqli_real_escape_string($conn, $_GET["co2"]);
    $co = mysqli_real_escape_string($conn, $_GET["co"]);
    $no2 = mysqli_real_escape_string($conn, $_GET["no2"]);
    $nh3 = mysqli_real_escape_string($conn, $_GET["nh3"]);
    $h2 = mysqli_real_escape_string($conn, $_GET["h2"]);
    $c2h5oh = mysqli_real_escape_string($conn, $_GET["c2h5oh"]);
    $ch4 = mysqli_real_escape_string($conn, $_GET["ch4"]);
    $o3 = mysqli_real_escape_string($conn, $_GET["o3"]);

    // proměnná, která obsahuje SQL příkaz pro zapsání dat do databáze s parametrizovými dotazy

    $sql_prikaz = "INSERT INTO namerena_data (Teplota, Vlhkost, Tlak, PM10, PM4, PM25, PM1, CO2, CO, NO2, NH3, H2, C2H5OH, CH4, O3) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)";

    // Připrava SQL dotazu 

    $stmt = mysqli_prepare($conn, $sql_prikaz);

    // Vazbení parametrů k SQL dotazu

    mysqli_stmt_bind_param($stmt, "ddddddddddddddd", $teplota, $vlhkost, $tlak, $pm10, $pm4, $pm25, $pm1, $co2, $co, $no2, $nh3, $h2, $c2h5oh, $ch4, $o3);

    // Provádíme dotaz, zároveň na sériové lince vidíme, zda je úspěšný či nikoliv. 

    if (mysqli_stmt_execute($stmt)) {
        echo "Zápis úspěšně přidán";
    } else {
        echo "Error: " . mysqli_error($conn);
    }

    // Uzavíráme dotaz

    mysqli_stmt_close($stmt);
}

// Uzavíráme spojení s databází

mysqli_close($conn);

?>
