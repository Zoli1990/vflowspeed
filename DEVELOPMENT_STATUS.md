# VFlowSpeed – fejlesztési és tesztelési napló

**Utolsó frissítés:** 2026-12-10  
**Repository:** https://github.com/Zoli1990/vflowspeed  
**Alapverzió:** Bambu Studio 02.09.01.70  
**Aktív ág:** main  
**Ellenőrzött VFlow buildplatform:** Windows 11 x64, Visual Studio Community 2022 17.14.45  
**Kiadási állapot:** fejlesztés alatt; publikus VFlowSpeed bináris és végleges telepítő még nincs.

Ez a dokumentum a README részletesebb fejlesztési naplója. Elkülöníti a bizonyított működést, a helyi forrásban elkészült, de még újra nem fordított módosításokat, valamint a ténylegesen nyitott teszteket.

---

## 1. Összefoglaló

A VFlowSpeed a Bambu Studio 02.09.01.70 verziójára épülő fork. A fő saját funkció a volumetrikus sebességhez viszonyított százalékos sebességbevitel az öt kijelölt nyomtatási sebességmezőben.

A projekt két külön munkaterületre oszlik:

- **Távoli GitHub main:** a legutóbb publikált forrásállapot.
- **Helyi fejlesztői munkakönyvtár:** a december 10-i Windows build-, install-tree-, alkalmazásidentitás-, Product Host- és Developer Tools-módosítások.

A december 10-én helyben elkészült Product Host és Developer Tools módosítások CMake-konfigurálása sikeres volt, de az ezek utáni Release build és tiszta profilteszt még hátravan. A helyi módosításokat a megfelelő build- és működési tesztek előtt nem szabad kész kiadásként dokumentálni.

## 2. VFlow funkció – implementált működés

### 2.1 Beviteli modell

A támogatott sebességmezőkben kétféle érték használható:

- Sima szám: abszolút nyomtatási sebesség mm/s-ban.
- Százalékjelű szám: a kiválasztott filament Max volumetric speed értékének százaléka.

Példa: 10 mm³/s filamentmaximum mellett az 50% célértéke 5 mm³/s.

A program a célzott volumetrikus áramlást alakítja vissza lineáris sebességgé. Az átalakítás az adott extrudálási pálya egységnyi hosszra jutó anyagtérfogatával számol, ezért a vonalszélesség és a rétegmagasság változásával a kapott mm/s érték is változhat.

### 2.2 Támogatott mezők

A százalékos bevitel jelenleg az alábbi öt beállításban van implementálva:

- Inner wall
- Outer wall
- Sparse infill
- Internal solid infill
- Top surface

Más sebességmezők az eredeti Bambu Studio viselkedést használják.

### 2.3 Max volumetric speed szerepe

A filament Max volumetric speed két szerepet tölt be:

1. A százalékos célérték referenciaalapja.
2. Felső volumetrikus korlát az abszolút mm/s és a százalékos sebességbevitel mellett is.

Nincs külön VFlow target filamentbeállítás. A százalékos sebesség referenciaértékét a filament Max volumetric speed paramétere adja.

A 100% feletti célérték nem jelent korlátlan extrudálási lehetőséget; a Max volumetric speed felső korlát marad.

### 2.4 Egyéb korlátok

A VFlow nem írja felül a szeletelő többi korlátozását. A ténylegesen kiírt sebességet tovább csökkentheti a maximális nyomtatási sebesség, a gyorsulás, az overhang/bridge logika, a hűtés, a minimális rétegidő és más mozgás- vagy geometriai feltétel.

A célérték és a generált G-code-ban szereplő végleges sebesség nem feltétlenül azonos.

### 2.5 Fontosabb VFlow commitok a GitHub main ágon

- `7789256` – VFlow v1.
- `0bc17c6` – VFlow speed map helper referenciáinak javítása.
- `aa4aaf2`, `6baab8a`, `f2dd671` – sebesség- és filament-flow tooltip szövegek tisztázása és fordítási sablonja.
- `496219a` – magyar VFlow tooltip fordítások.
- `70763d9` – fordított magyar MO fájl frissítése.
- `1541b39` – VFlow dokumentáció pontosítása.

## 3. Korábban bizonyított teszteredmények

### 3.1 Network Plugin letöltése – 2026-12-06

A saját Bambu Studio buildben a Network Test funkcióval sikeres volt:

- a plugin metadata lekérése;
- a Windows plugin ZIP automatikus letöltése;
- a letöltött plugin normál telepítése.

Tesztelt csomag: `win_02.09.01.54.zip`. A napló 100%-os letöltést és sikeres pluginletöltést jelzett.

Ez a teszt a Product környezet manuális kiválasztásával történt. Nem bizonyítja önmagában az összes távoli nyomtatási, szinkronizálási és fiókfunkció teljes működését.

### 3.2 PRE/Product A/B teszt

A korábbi HTTP 403 hibánál a konfiguráció:

- PRE: `iot_environment = "2"`
- Product: `iot_environment = "3"`

A tesztelt gépen és buildben a PRE környezet metadata-kérése HTTP 403-at adott. Ugyanaz a build Product környezetre állítva sikeresen lekérte a metadata adatokat, letöltötte a ZIP-et és telepítette a plugint.

Ez a tesztelt esetben a környezetválasztás szerepét támasztja alá. Nem szabad minden HTTP 403 hibát automatikusan PRE/Product konfigurációs problémának tekinteni.

### 3.3 Windows Release build

2026-12-09 és 2026-12-10 között a Windows x64 Release build sikeresen lefutott az alkalmazás GUI céljára:

~~~powershell
cmake --build D:\Mi\Desktop\vflowspeed\build --config Release --target BambuStudio_app_gui --parallel 4
~~~

A VFlowSpeed app identity módosítása után:

- a Release build exit code 0 eredménnyel végződött;
- a BambuStudio.dll újraépült;
- a bambu-studio.exe wrapper up-to-date állapotban maradt, ezért nem kellett újraépülnie.

Ezek az eredmények a Product Host és Developer Tools módosítások előtti konfigurációra vonatkoznak.

### 3.4 Staging install-tree

Korábban a CMake install staging folyamata sikeres volt:

- a teljes install-tree staging könyvtár létrejött;
- az EXE és DLL hash egyezett a build kimenetével;
- a kritikus DLL-ek és erőforrások jelenlétét ellenőriztük;
- a staging példány elindult, a felhasználói teszt szerint megfelelően működött.

Ez **telepítési könyvtárba staging**, nem végleges Windows installer. A staging teszt az új Product Host és Developer Tools változások előtt készült.

## 4. Helyi forrásban elkészült, újraellenőrzésre váró módosítások

Az alábbi munka a helyi munkakönyvtárban elkészült, de a dokumentáció frissítésekor még nem szerepelt a GitHub main forráskódjában.

### 4.1 Alkalmazásidentitás

A helyi módosítások célja:

- a felhasználó által látható alkalmazásnév VFlowSpeed;
- az ablak- és alkalmazásidentitás elkülönítése a hivatalos Bambu Studio példánytól;
- a BambuStudio fordítási kulcs megőrzése, hogy a meglévő magyar fordítás betöltése ne törjön;
- `BBL_INTERNAL_TESTING=0`, hogy a splash screen ne „Internal Version” jelöléssel induljon;
- `BBL_RELEASE_TO_PUBLIC=0` megtartása, hogy ne változzon meg más, ehhez nem kapcsolódó upstream működés;
- az eredeti Bambu logó egyelőre marad.

Tiszta profillal történő első indításkor ellenőrizni kell az alkalmazás adatkönyvtárát és azt, hogy az új VFlowSpeed profil nem keveredik a hivatalos Bambu Studio profiljával.

### 4.2 Product Host alapértelmezés

A Network Plugin tesztből kiderült, hogy a Product API-környezet a megfelelő alapérték a tesztelt felhasználói pluginletöltéshez.

A helyi AppConfig módosítás az új, még nem inicializált konfigurációra a Product környezet azonosítóját állítja be:

- Product: `iot_environment = "3"`
- PRE: `iot_environment = "2"`

A cél az, hogy az új VFlowSpeed profil automatikusan Product Hostot használjon. A már meglévő profil tárolt környezetválasztását nem szabad minden indításkor felülírni.

**Még tesztelendő:**

1. Indítás teljesen új VFlowSpeed profillal.
2. Konfiguráció ellenőrzése: `iot_environment = "3"`.
3. Network Test lefuttatása kézi hostváltás nélkül.
4. Plugin metadata és ZIP automatikus letöltése.
5. Normál plugintelepítés.
6. Régi konfiguráció tesztje, hogy a mentett hostválasztás változatlan marad.

### 4.3 Developer Tools fül elrejtése

A hivatalos Bambu Studio Developer Tools füle a `BBL_RELEASE_TO_PUBLIC` feltételhez kapcsolódik. A VFlowSpeedben ezt a megoldást nem használjuk a felhasználói felület elrejtésére, mert a publikus build jelző más, a host- és hálózati viselkedést is érintő upstream logikát szabályoz.

A helyi módosítás bevezet egy külön CMake-kapcsolót:

- `VFLOW_SHOW_DEVELOPER_TOOLS=0`: a fül rejtett;
- `VFLOW_SHOW_DEVELOPER_TOOLS=1`: a fül fejlesztői buildben ismét elérhető.

A felhasználói alapérték 0. A fejlesztői kód megmarad, nem töröltük.

2026-12-10-én a CMake konfiguráció sikeres volt, és a generált fejlécben ellenőriztük:

- `VFLOW_SHOW_DEVELOPER_TOOLS 0`
- `BBL_INTERNAL_TESTING 0`
- `BBL_RELEASE_TO_PUBLIC 0`

**A fenti konfiguráció után a Release build még nem futott le.** Ezért a Developer Tools elrejtése jelenleg forrás- és konfigurációs szinten előkészített, de alkalmazásban még nem validált.

### 4.4 Install-tree és buildkonfiguráció

A helyi CMake-módosítások célja, hogy a generált install szabályok staging könyvtárba is megbízhatóan telepítsék az alkalmazást, anélkül, hogy a régi MCUT CPack metadata beállításait összekevernénk a Bambu Studio csomagolásával.

A régi, MCUT 1.2.0-hoz tartozó CPackConfig.cmake nem tekintendő VFlowSpeed telepítőkonfigurációnak. Nem szabad ebből Windows installert generálni.

## 5. Helyi Git-módosítások és szinkronizálási státusz

A helyi munkakönyvtárban a dokumentáció frissítése előtt módosított fájlok:

- `CMakeLists.txt`
- `src/CMakeLists.txt`
- `src/libslic3r/AppConfig.cpp`
- `src/libslic3r/libslic3r.h`
- `src/libslic3r/libslic3r_version.h.in`
- `src/slic3r/GUI/GUI_App.cpp`
- `src/slic3r/GUI/NetworkTestDialog.cpp`
- `src/slic3r/GUI/Preferences.cpp`
- `src/slic3r/GUI/WebDownPluginDlg.cpp`
- `version.inc`

A C++ fájlokban korábban ellenőrzött, felhasználó által készített módosításokat nem szabad felülírni. A következő kódcommit előtt újra ellenőrizni kell a Git státuszt, a diffet és a védett fájlok hash-eit.

A helyi kód és a GitHub main szinkronizálását csak a friss Release build és a tiszta profilteszt után célszerű elvégezni.

## 6. Repository audit – 2026-12-10

A GitHub ellenőrzés során megállapított állapot:

- A repository alapértelmezett ága `main`.
- A korábbi Build All workflow push és pull request feltételei `master` ágra mutattak, így a normál main fejlesztési folyamat nem indított automatikus buildet.
- Az ellenőrzéskor nem volt korábbi GitHub Actions workflow run.
- A GitHub Releases listája üres volt; publikus előre fordított kiadás nem volt közzétéve.
- A repository licencbeállítása AGPL-3.0.
- A repóban három helyi build/diff segédfájl volt verziókezelés alatt; eltávolításuk és ignore szabályuk bekerült a repository karbantartásába.
- A korábbi WinGet workflow a hivatalos `Bambulab.BambuStudio` csomagazonosítóra publikált volna. Ez VFlowSpeed esetében félrevezető.
- A Homebrew workflow olyan Bambu Studio nevű DMG csomagokat várt, amelyeket a jelenlegi build pipeline nem állít elő.
- A macOS CI CMake 3.31.0 kinyeréséhez explicit `homebrew/core` tapot és lokális formula módot állít be; a következő Actions futásban kell igazolni.
- A két, VFlowSpeedhez nem igazított publikáló workflow eltávolításra került, amíg nincs a projektnek saját, ellenőrzött kiadási folyamata.
- A Build All workflow main ágra igazítása bekerült. A javítás utáni első GitHub Actions futás elindult a dokumentációs commiton (run ID: 48665862568); az eredményét még ellenőrizni kell.
- Az első CI-futásban kiderült, hogy a közvetlenül indított gyökérszintű shell scriptek Git-módja `100644` volt. A `BuildLinux.sh`, `BuildMac.sh`, `BuildFedora.sh`, `DockerBuild.sh`, `DockerEntrypoint.sh` és `DockerRun.sh` most `100755` móddal szerepel.
- A Build All path filter a `build_check_cache.yml`, `build_deps.yml` és `build_bambu.yml` változásaira is figyel, de a saját `build_all.yml` fájlváltozását nem futtatja automatikusan; a nagy mátrix kézzel is indítható.
- A shell-jogosultság és Homebrew core tap javítása utáni teljes CI-futás ID-ja: `48666454715`; a dokumentum frissítésekor még függőben volt.

### Eltávolított, nem termékforrás fájlok

- `build-log.txt`: gépspecifikus buildnapló helyi Windows-útvonalakkal és buildkimenettel.
- `diff_summary.txt`: régi, két helyi munkakönyvtár közötti diff-jelentés, amely nem a VFlow dokumentáció része.
- `src/slic3r/GUI/mrgtmp0`: ideiglenes, kiterjesztés nélküli fejlécmásolat; nem hivatkozott forrásfájl.

A megfelelő útvonalak bekerültek a `.gitignore` fájlba, hogy ne kerüljenek vissza véletlenül.

## 7. Tesztmátrix

| Terület | Állapot | Megjegyzés |
|---|---|---|
| VFlow százalékos input – öt mező | Implementálva | Az öt mező és tooltip szövegek bekerültek |
| VFlow speed map helper crash | Javítva | 0bc17c6 |
| Magyar VFlow tooltip fordítás | Beépítve | 496219a és 70763d9 |
| Windows x64 Release build | Korábban sikeres | A legutóbbi Product Host / Developer Tools változás utáni build hátravan |
| Staging install-tree indítás | Korábbi builddel sikeres | Új build után meg kell ismételni |
| Network Plugin metadata és ZIP letöltés | Sikeres | Product Host manuális kiválasztásával, 2026-12-06 |
| Normál Network Plugin telepítés | Sikeres | Ugyanabban a Product tesztben |
| Product Host új profil alapértéke | Kódmódosítás kész, teszt függőben | Kézi hostváltás nélküli ellenőrzés kell |
| Meglévő hostbeállítás megőrzése | Teszt függőben | Régi konfigurációval ellenőrizendő |
| Developer Tools rejtése | CMake-konfiguráció sikeres, build függőben | Tiszta profillal a GUI-ban ellenőrizendő |
| VFlow G-code sebességvalidáció | Részben vizsgált | Minden mezőt és geometriát végig kell tesztelni |
| Ventilátor/hűtés és VFlow kölcsönhatás | Nyitott | G-code és valós nyomtatás szükséges |
| Teljes fiók-/felhőfunkciók | Nem igazolt | Plugintelepítés nem bizonyítja az összes hálózati funkciót |
| Windows installer | Nem készült | A staging install-tree nem telepítő |
| macOS VFlow build | Nem tesztelt | Nyitott |
| Linux VFlow build | Nem tesztelt | Nyitott |
| Publikus bináris kiadás | Nincs | Releases üres |

## 8. Következő munkasorrend

1. A Product Host és Developer Tools változások utáni Windows x64 Release build.
2. A generált fejléc és CMake cache ellenőrzése.
3. Új, tiszta VFlowSpeed profil első indítása.
4. A felhasználó számára látható alkalmazásnév és adatkönyvtár ellenőrzése.
5. Developer Tools fül hiányának ellenőrzése.
6. Product Host ellenőrzése `iot_environment = "3"` értékkel, kézi váltás nélkül.
7. Plugin metadata, ZIP letöltés és normál telepítés újratesztelése.
8. Régi profil ellenőrzése, hogy a korábban mentett hostválasztás nem változott.
9. Friss CMake install staging könyvtár előállítása és elindítása.
10. Az öt VFlow mező tesztje eltérő vonalszélességekkel és rétegmagasságokkal.
11. A G-code sebességek összevetése a VFlow célértékkel és a többi korlátozó tényezővel.
12. Ventilátorvezérlés és hűtési lassítás ellenőrzése.
13. Kontrollált fizikai nyomtatás.
14. A helyi kódmódosítások diff- és hash-ellenőrzése, majd szinkronizálása GitHub main ágra.
15. Első main CI build ellenőrzése az ágfigyelés javítása után.
16. A tényleges portable csomag / installer követelményeinek megtervezése.
17. Publikus kiadás előtt képernyőképek, angol felhasználói leírás és kiadási jegyzetek elkészítése.

## 9. Kiadás előtti minimum

Publikus VFlowSpeed kiadás csak akkor legyen megjelölve késznek, ha legalább az alábbiak teljesülnek:

- friss Release build a végleges forrásból;
- tiszta profil első indítása;
- külön VFlowSpeed alkalmazásidentitás ellenőrzése;
- Developer Tools rejtett alapállapotának ellenőrzése;
- Product Host automatikus alapértelmezése;
- Network Plugin automatikus letöltése és telepítése;
- az öt VFlow mező G-code szintű ellenőrzése;
- a végleges install-tree tiszta gépen vagy elkülönített tesztkörnyezetben elindítható;
- licenc- és harmadik féltől származó komponensek ellenőrzése;
- kiadási jegyzetek és ismert korlátozások közzététele.

A bizonyított teszt és a még csak konfigurált vagy lefordításra váró módosítás minden esetben külön státuszt kapjon.
