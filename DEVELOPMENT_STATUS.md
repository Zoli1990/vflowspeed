# VFlowSpeed – fejlesztési és tesztelési napló

**Utolsó frissítés:** 2026-12-07  
**Repository:** https://github.com/Zoli1990/vflowspeed  
**Alap:** Bambu Studio 2.9.1.70 fork  
**Ellenőrzött build platform:** Windows 11, Visual Studio 2022  
**Állapot:** a Network Plugin automatikus letöltése és normál telepítése sikeres; az installer és a teljes VFlow funkcionális tesztelése még hátravan.

Ez a dokumentum a README rövid fejlesztési állapotát egészíti ki. A bizonyított eredményeket elkülöníti a még nyitott feladatoktól.

---

## 1. Aktuális állapot – 2026-12-07

### Bizonyított eredmények

- A VFlow módosítás Windows 64 bites környezetben fordítható.
- A VFlow százalékos sebességbevitele bekerült az öt támogatott sebességmezőbe; a részletes működést a README „VFlow printing speed” fejezete írja le.
- A korábbi szeletelés közbeni összeomlás javítása a 0bc17c6 commitban szerepelt: „Fix VFlow speed map helper references”.
- 2026-12-06-án a saját buildből sikeres volt a Network Plugin metadata-lekérése, a ZIP automatikus letöltése és a normál plugintelepítés.
- A plugin letöltéséhez nem kellett libcurl-, OpenSSL-, TLS- vagy proxybeállítást módosítani.

### Még nem tekinthető késznek

- A Product host alapértelmezésének fork-kompatibilis beállítása új konfigurációnál.
- Az installer/csomagolási folyamat feltérképezése és tesztelése.
- A tiszta telepítés és az első indítás ellenőrzése.
- A Network Plugin telepítésén túli teljes hálózati funkciók, például a fiókba bejelentkezés és a távoli funkciók ellenőrzése.
- A VFlow teljes szeletelési, G-code- és valós nyomtatási tesztje, beleértve a ventilátorvezérlésre gyakorolt hatást.
- macOS- és Linux-build: a VFlow-módosítás ezeken a platformokon még nincs igazolva.

---

## 2. VFlow működési modell

A VFlow a támogatott sebességmezőkben kétféle bevitelt kezel:

- A sima szám abszolút nyomtatási sebesség mm/s-ban.
- A százalékjelű érték a kiválasztott filament Max volumetric speed értékének százaléka.

Példa: 10 mm³/s filament maximum esetén az 50% célértéke 5 mm³/s.

A kívánt lineáris sebesség kiszámításakor a szeletelő az adott szerszámpálya tényleges keresztmetszetét veszi figyelembe, így a vonalszélességet és a rétegmagasságot is. Azonos százalék ezért eltérő vonalszélességű vagy rétegmagasságú pályákon eltérő mm/s értéket eredményezhet.

A filament Max volumetric speed két szerepe:
1. Ez a százalékos célérték referenciaalapja.
2. Felső volumetrikus korlátként továbbra is érvényes az abszolút mm/s bevitelre is.

A százalékos érték nem írja felül a többi szeletelőkorlátot. A maximális nyomtatási sebesség, gyorsulás, túlnyúlási szabályok és hűtés miatti lassítás csökkentheti a tényleges mozgási sebességet. A 100% feletti célérték sem lépheti át a filament Max volumetric speed korlátját.

A százalékos bevitel jelenleg az alábbi öt beállításban támogatott:
- Inner wall
- Outer wall
- Sparse infill
- Internal solid infill
- Top surface

A tényleges eredményt minden esetben a szeletelési előnézetben és a generált G-code-ban kell ellenőrizni.

---

## 3. Network Plugin – sikeres teszt, 2026-12-06

A saját Bambu Studio build Network Test funkciójában a plugin teljes automatikus letöltési útvonala sikeres volt.

A sikeres teszt főbb adatai:
- Plugin verzió: 02.09.01.54
- Letöltött csomag: win_02.09.01.54.zip
- CDN: public-cdn.bblmw.com
- A Network Test naplója 100%-os letöltést és „test plugin download ok” eredményt jelzett.
- A felhasználó ezután a normál plugintelepítést is lefuttatta; az szintén sikeres volt.

Ez a metadata-lekérés, a CDN-ről történő ZIP-letöltés és a normál telepítés sikerét bizonyítja. Önmagában nem bizonyítja még az összes későbbi hálózati funkció, például a távoli nyomtatás vagy felügyelet teljes működését.

---

## 4. A korábbi HTTP 403 hiba oka – PRE és Product A/B teszt

### A build és a konfiguráció

A saját build generált fejlécében a teszt idején ez szerepelt:

- SLIC3R_APP_NAME = BambuStudio
- BBL_RELEASE_TO_PUBLIC = 0
- BBL_INTERNAL_TESTING = 1

Ez belső tesztelési buildet jelentett.

A belső konfigurációs fájl:
  
    %APPDATA%\BambuStudioInternal\BambuStudio.conf

A teszt előtti konfigurációban:
- iot_environment = "2"
- region = "Asia-Pacific"

A forrásban definiált környezetazonosítók:
- DEV = "0"
- QA = "1"
- PRE = "2"
- PRODUCT = "3"

A belső build az iot_environment értékét használta a környezet kiválasztásához. A "2" PRE környezetet eredményezett. A PRE API-host:

    https://api-pre.bambulab.net/

A Preferences felület Host Setting részében a Product host kiválasztása és mentése után a konfigurációban ez szerepelt:

- iot_environment = "3"
- region = "Asia-Pacific"

Ezzel a régióval a country code feloldása „Others” eredményt adott, így a Product hosthoz a publikus API-cím használódott:

    https://api.bambulab.com/

### A/B teszteredmény

| Teszt | Környezet | Eredmény |
|---|---|---|
| Első Network Plugin teszt | PRE, iot_environment = "2" | HTTP 403, Cloudflare hiba a metadata-kérésnél |
| Ugyanaz a build, ugyanaz a gép és hálózat | Product, iot_environment = "3" | Metadata sikeres, ZIP-letöltés 100%-ig |
| Normál plugintelepítés | Product | Sikeres |

A tesztelt hiba oka tehát a nem megfelelő API-környezet használata volt. Ezt az A/B teszt közvetlenül alátámasztja. Nem szabad ebből azt általánosítani, hogy minden Cloudflare 403 hiba környezetbeállításból ered.

Nem volt szükség:
- libcurl frissítésére;
- OpenSSL vagy TLS beállítás módosítására;
- User-Agent vagy TLS-fingerprint utánzására;
- proxy használatára;
- a ZIP kézi letöltésére vagy bemásolására.

### A Host Setting felületi útvonala

A teszt során a beállítás helye:
1. Preferences
2. Developer / belső fejlesztői beállítások
3. Host Setting
4. Product host
5. debug save button
6. Yes megerősítés

A mentés kijelentkeztetést kér, frissíti a country code értékét, majd elmenti az AppConfig beállításait.

---

## 5. A pluginhibakereséshez kapcsolódó forrásmódosítások

A 2026-12-07-i helyi Git-diff három módosított fájlt mutatott. Ezek a módosítások ekkor még nem voltak commitolva; a dokumentációs változtatástól külön kell őket kezelni.

### 5.1 GUI_App.cpp – metadata JSON feldolgozás

A plugin metadata válasz feldolgozása célzottabb lett:
- ellenőrzi a message mező meglétét, típusát és success értékét;
- ellenőrzi a resources tömb meglétét és típusát;
- csak objektum resource elemeket dolgoz fel;
- a type mezőt kis- és nagybetűtől függetlenül a slicer/plugins/cloud értékhez hasonlítja;
- a URL mezőt csak akkor fogadja el, ha szöveg és nem üres;
- a megfelelő resource URL kiválasztása után kilép a ciklusból, így későbbi elemek nem írják felül;
- a verziót naplózza, ha a válasz tartalmazza;
- hibás JSON vagy nem megfelelő válasz esetén naplóz.

A függvény ezt követő kódja ellenőrzi, hogy maradt-e üres a download_url. Ilyenkor a pluginletöltés sikertelen állapotot ad vissza, nem indul el üres URL-lel a ZIP-letöltés.

### 5.2 NetworkTestDialog.cpp – hibafázisok megkülönböztetése

A Network Test hibaüzenetei fázisjelölést kaptak:
- phase=plugin metadata request
- phase=plugin ZIP download

Ezek alapján egy naplóból megkülönböztethető, hogy a metadata API-kérés vagy a CDN-ről történő ZIP-letöltés hibázott-e.

### 5.3 WebDownPluginDlg.cpp – státuszfrissítés

A DownPluginFrame::ShowPluginStatus() elejéről kikerült az a korai szűrés, amely csak a százalékértéket vizsgálta, és azonos értéknél nem továbbította a státuszt.

Ennek oka, hogy a percent = 0 értékű hibastátuszt egy korábbi, azonos százalékot észlelő frissítés elnyomhatta, így a Retry / hibaállapot nem feltétlenül jelent meg.

Lehetséges mellékhatás: azonos százalékértéknél több UI-frissítés történhet. Később finomítható státuszkód és százalék együttes vizsgálatával.

---

## 6. Nyitott feladat – Product host alapértelmezés

A forrásban jelenleg a publikus build alapértéke Product ("3"), a belső build alapértéke PRE ("2"). Ez azt jelenti, hogy teljesen új belső konfiguráció esetén a fork jelenleg PRE környezetből indul.

A fork pluginhasználati céljához az új konfiguráció alapértelmezésének Product hostnak kell lennie, miközben a DEV / QA / PRE kézi kiválasztási lehetőségét meg kell őrizni.

A megoldás lehet:
- fork-specifikus alapértelmezés vagy build opció, amely nem változtatja meg szükségtelenül az upstream fejlesztői viselkedést; vagy
- más, a forkban egyértelműen elkülönített alapérték-megoldás.

Fontos: az alapérték módosítása csak az üres vagy még nem létező beállításra hat. A már létező konfigurációban tárolt "2" értéket nem írja át automatikusan. A meglévő tesztkonfigurációt külön kell kezelni; felhasználói beállítást nem szabad gondolkodás nélkül felülírni.

Ezt a módosítást külön kódváltozásként kell tesztelni, új/tiszta konfigurációval.

---

## 7. Build és fejlesztői környezet

A legutóbb dokumentált fejlesztői környezet:
- Windows 11
- Visual Studio Community 2022, 17.14.45
- Bambu Studio alapverzió: 2.9.1.70
- CMake dependency prefix: D:/dep_win_new/usr/local
- Release build cél: BambuStudio

Korábban a következő soros Release build sikeres volt:

    cmake --build build --config Release --target BambuStudio --parallel 1

A --parallel 8 beállításnál korábban LNK1104 hiba jelentkezett a BambuStudio.dll linkelésekor. Emiatt a továbbiakban elsőként a --parallel 1 használata javasolt; ez nem jelenti azt, hogy minden párhuzamos build szükségszerűen hibás.

A teljes build több tíz percig, akár egy óránál tovább is tarthat, ezért csak indokolt esetben indítsuk újra.

A ripgrep (rg) nem volt elérhető a PowerShell PATH-ban. Helyette használható:

    Get-ChildItem .\src -Recurse -File -Include *.h,*.hpp,*.cpp |
        Select-String -Pattern "keresett_szöveg"

---

## 8. Installer és teljes tesztelés – következő munkaszakasz

Az installer pipeline pontos megismerése előtt ne feltételezzünk Inno Setup, NSIS, WiX vagy CPack használatot. Először a repository tényleges build- és csomagolási konfigurációját kell felderíteni.

Javasolt sorrend:
1. A jelenlegi helyi Git-állapot és a három kódmódosítás megőrzése.
2. A Product host alapértelmezésének kialakítása.
3. Az installer/csomagolási megoldás azonosítása a forrásban.
4. A megfelelő Release binárisok és az installer buildfolyamat ellenőrzése.
5. Installer készítése.
6. Telepítés tiszta tesztkörnyezetbe vagy külön felhasználói konfigurációval.
7. Első indítás, alkalmazáskönyvtár, konfiguráció és Product host ellenőrzése.
8. Network Plugin automatikus letöltés és telepítés újbóli ellenőrzése.
9. Bambu-fiókba bejelentkezés és a további hálózati funkciók tesztje.
10. VFlow szeletelési és G-code tesztek.
11. Ventilátorvezérlés és VFlow-alapú sebesség kölcsönhatásának vizsgálata.
12. Kontrollált valós nyomtatás.

### VFlow tesztelési lista

- Sima szám bevitele: abszolút mm/s.
- Százalékos bevitel: a filament Max volumetric speed százaléka.
- A Max volumetric speed felső korlátként működik százalékos és abszolút bevitel esetén.
- Eltérő vonalszélesség és rétegmagasság mellett a számított mm/s érték megfelelően változik.
- Az öt támogatott mező mindegyikének ellenőrzése.
- Speed map / szeletelési előnézet ellenőrzése.
- A végleges sebesség ellenőrzése a G-code-ban.
- Hűtési lassítás és ventilátorvezérlés vizsgálata.
- Valós nyomtatás összevetése a szeletelési és G-code eredményekkel.

---

## 9. Tesztelési naplózási szabály

Minden érdemi tesztnél rögzítsük:
- dátum;
- repository commit SHA;
- alkalmazásverzió és buildtípus;
- konfiguráció és API-környezet (Product / PRE stb.);
- printer, nozzle, filament és releváns szeletelési paraméterek, ha nyomtatási tesztről van szó;
- pontos tesztlépések;
- elvárt eredmény;
- tényleges eredmény;
- hibanapló vagy képernyőkép, ha releváns.

A „működik” és „még nincs tesztelve” állapotokat mindig külön kell kezelni.

---

## 10. Következő mérföldkő

A következő cél egy tiszta telepítésből indítható saját VFlowSpeed kiadás, amely:
- új konfigurációnál helyes Product API-környezetet használ;
- az opcionális Network Plugint automatikusan le tudja tölteni és telepíteni;
- stabilan indul és szeletel;
- a VFlow sebességszámítása G-code és valós nyomtatás alapján ellenőrizhető.

A Network Plugin letöltése és telepítése már sikeres mérföldkő. Az installer és a teljes VFlow funkcionális validációja még nyitott feladat.
