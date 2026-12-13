# VFlowSpeed – fejlesztési és tesztelési napló

**Utolsó frissítés:** 2026-12-13
**Repository:** https://github.com/Zoli1990/vflowspeed  
**Alapverzió:** Bambu Studio 02.09.01.70
**Aktív ág:** main
**Ellenőrzött VFlow buildplatform:** Windows 11 x64, Visual Studio Community 2022 17.14.45
**Kiadási állapot:** független nyilvános béta; a tervezett `1.0.0-beta.1` megjelölés csak dokumentációs és release-tervezési célú. Publikus VFlowSpeed bináris és végleges telepítő még nincs, az alkalmazás verziómetaadata változatlan.

Ez a dokumentum a README részletesebb fejlesztési naplója. A dátumozott régi bejegyzéseket történeti állapotként kell olvasni; a jelenlegi státuszt az alábbi, TASK023–TASK027B utáni összefoglaló és a tesztmátrix rögzíti.

---

## 1. Összefoglaló

A VFlowSpeed a Bambu Studio 02.09.01.70 verziójára épülő fork. A fő saját funkció a volumetrikus sebességhez viszonyított százalékos sebességbevitel az öt kijelölt nyomtatási sebességmezőben.

Az eredetileg helyi Windows build-, install-tree-, alkalmazásidentitás-, Product Host- és Developer Tools-módosítások, valamint a december 10-i távoli karbantartási commitok a `main` ágon normál merge-dzsel integrálódtak. A hét helyi és öt távoli commit eredeti előzménye megmaradt. A TASK026–TASK027B alatti munka forráskód- és dokumentációtörténetet rendezett; bináris kiadást vagy kész installert nem publikált.

A TASK021 utáni inkrementális Windows Release build sikeres volt, de ez nem clean build. A Visual Studio runtime smoke eredménye 5/5 volt. A friss profil automatikus Product Host viselkedése és a tiszta profil teljes ellenőrzése továbbra is nyitott.

A TASK025 validációban 3 434 / 33 669 elemzett egyenes szegmens került cél alá; ezek a 132–151. rétegben koncentrálódnak. A 6 másodperces rétegidő-beállítás és a 20 mm/s minimum alapján a cooling csoportszintű magyarázata erősen alátámasztott, de az egyedi szegmensek lassulási oka nem bizonyított. Harminc szegmens éri el a 20 mm/s minimumot. Az ívek kimaradnak a validátorból: az eredeti hat fájlban 22 188 / 375 260 pozitív E-mozgás, azaz 5,91%. A G-code elemzés nem fizikai nyomtatási ellenőrzés.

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

Ezek a korábbi builderedmények a későbbi takarítási és dokumentációs feladatok előtti környezetre vonatkoznak. A TASK017 és TASK021 utáni inkrementális Release buildet a későbbi feladatok sikeresnek rögzítették; a TASK021 build kimenete naprakész volt, nem clean rebuild.

### 3.4 Staging install-tree

Korábban a CMake install staging folyamata sikeres volt:

- a teljes install-tree staging könyvtár létrejött;
- az EXE és DLL hash egyezett a build kimenetével;
- a kritikus DLL-ek és erőforrások jelenlétét ellenőriztük;
- a staging példány elindult, a felhasználói teszt szerint megfelelően működött.

Ez **telepítési könyvtárba staging**, nem végleges Windows installer. A staging futtatási teszt korábbi állapotot fedett le; az installer és tiszta gépes telepítés továbbra sincs igazolva.

## 4. A korábban helyi, most már commitolt módosítások

Az alábbi változtatások a TASK026 tematikus commitjaiban kerültek a `main` előzményeibe. A leírás a céljukat és a később is nyitott funkcionális ellenőrzéseket foglalja össze.

### 4.1 Alkalmazásidentitás

A helyi módosítások célja:

- a felhasználó által látható alkalmazásnév VFlowSpeed;
- az ablak- és alkalmazásidentitás elkülönítése a hivatalos Bambu Studio példánytól;
- a BambuStudio fordítási kulcs megőrzése, hogy a meglévő magyar fordítás betöltése ne törjön;
- `BBL_INTERNAL_TESTING=0`, hogy a splash screen ne „Internal Version” jelöléssel induljon;
- `BBL_RELEASE_TO_PUBLIC=0` megtartása, hogy ne változzon meg más, ehhez nem kapcsolódó upstream működés;
- az eredeti Bambu logó egyelőre marad.

Az alkalmazásidentitás és az adatkönyvtár elkülönítésének tiszta profilos ellenőrzése továbbra is hasznos béta-teszt.

### 4.2 Product Host alapértelmezés

A Network Plugin tesztből kiderült, hogy a Product API-környezet a megfelelő alapérték a tesztelt felhasználói pluginletöltéshez.

A helyi AppConfig módosítás az új, még nem inicializált konfigurációra a Product környezet azonosítóját állítja be:

- Product: `iot_environment = "3"`
- PRE: `iot_environment = "2"`

A forrás az üres, új konfiguráció alapértelmezésének Product Hostot állít be; a már mentett profilbeállítást ez az alapértelmezés nem írja felül. A december 6-i pluginpróba kézi Product Host választással történt, ezért az automatikus alapértelmezés tiszta profilos ellenőrzése még nyitott.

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

Egy későbbi inkrementális Release build sikeres volt, de a Developer Tools GUI-viselkedésének külön tiszta profiltesztje ebben a naplóban nincs igazolva.

### 4.4 Install-tree és buildkonfiguráció

A helyi CMake-módosítások célja, hogy a generált install szabályok staging könyvtárba is megbízhatóan telepítsék az alkalmazást, anélkül, hogy a régi MCUT CPack metadata beállításait összekevernénk a Bambu Studio csomagolásával.

A régi, MCUT 1.2.0-hoz tartozó CPackConfig.cmake nem tekintendő VFlowSpeed telepítőkonfigurációnak. Nem szabad ebből Windows installert generálni.

## 5. Helyi Git-módosítások és szinkronizálási státusz

Az eredeti helyi változtatások a TASK026-ban tematikus commitokba kerültek. A TASK027B merge a távoli karbantartási történetet is megőrizte. A helyi commitok mellett az öt, december 10-i, korábban távoli commit azonos tartalommal szerepel az előzményben; egyik ágat sem rebase-eltük vagy írtuk át.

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

Az eredeti C++ módosítások megmaradtak. A merge a README és a fejlesztési napló egyeztetésén kívül nem változtatott slicerforrást; a `src/slic3r/GUI/mrgtmp0` ideiglenes, nem hivatkozott fejlécmásolatot a távoli karbantartási commit törölte.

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
- A shell-jogosultság és Homebrew core tap javítása utáni teljes CI-futás ID-ja: `48666454715`; a december 10-i bejegyzés készítésekor még függőben volt. Ennek végső eredményét ez a merge-audit nem ellenőrizte.
- A Build All push szűrője figyeli az újrahasználható build workflow-kat, a pull-request szűrő viszont nem sorolja fel ezeket az útvonalakat. Ez CI-triggerelési hiány, külön javítási feladat; ebben a merge-ben nem változtattuk meg.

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
| Windows x64 Release build | Inkrementális build PASS (TASK017/TASK021) | TASK021 alatt a kimenetek naprakészek voltak; clean build nem történt |
| Staging install-tree indítás | Korábbi builddel sikeres | Nem végleges installer, tiszta gépes telepítés nincs igazolva |
| Network Plugin metadata és ZIP letöltés | Sikeres | Product Host manuális kiválasztásával, 2026-12-06 |
| Normál Network Plugin telepítés | Sikeres | Ugyanabban a Product tesztben |
| Product Host új profil alapértéke | Forrásban Product az alapértelmezés, tiszta profilteszt nyitott | A 2026-12-06-i sikeres pluginpróba kézi Product választással történt |
| Meglévő hostbeállítás megőrzése | Forráslogika alapján megmarad, célzott régi profilteszt nyitott | Az alapértelmezés csak üres értéknél alkalmazódik |
| Developer Tools rejtése | Külön CMake-opció konfigurálható, GUI-s tiszta profilteszt nyitott | Alapérték 0; a publikus build jelző változatlan |
| VFlow G-code validáció | Hat eredeti fájl hash-ellenőrzött; 18 validator önellenőrzés PASS | 1 fájl FAIL 3 434 coolinghez erősen társuló szegmens miatt; 5 UNCERTAIN lefedettségi okból |
| Extrusion arc lefedettség | Kizárt, nem validált | 22 188 / 375 260 pozitív E-mozgás (5,91%) |
| Ventilátor/hűtés és VFlow kölcsönhatás | Nyitott | G-code és valós nyomtatás szükséges |
| Teljes fiók-/felhőfunkciók | Nem igazolt | Plugintelepítés nem bizonyítja az összes hálózati funkciót |
| Windows installer | Nem készült | A staging install-tree nem telepítő |
| macOS VFlow build | Nem tesztelt | Nyitott |
| Linux VFlow build | Nem tesztelt | Nyitott |
| Publikus bináris kiadás | Nincs | Releases üres |

## 8. Nyitott béta-ellenőrzések

1. Tiszta profilos első indítás: alkalmazásidentitás, adatkönyvtár, Developer Tools alapállapot és Product Host alapértelmezés.
2. Meglévő profil ellenőrzése, hogy a mentett hostválasztás változatlan marad.
3. Az öt VFlow mező további konfigurációkkal, vonalszélességekkel, rétegmagasságokkal és filamentekkel történő célzott G-code tesztje.
4. A coolinghez kapcsolt 3 434 eltérés egyedi szegmens-okainak tisztázása, ha az előhűtési sebességadatok hozzáférhetők.
5. Az íveket is tartalmazó G-code lefedettségi korlát figyelembevétele; a jelenlegi validator ezeket kizárja.
6. Új CMake install staging és elkülönített tiszta környezetű ellenőrzés; a staging nem Windows installer.
7. További printer/firmware kompatibilitás és kontrollált fizikai nyomtatás. Ezek jövőbeli béta-célok, nem a TASK025 részei.
8. A december 10-i workflow-módosítások utáni CI eredmény megtekintése és a pull-request workflow path-filter hiányának külön kezelése.

## 9. Kiadás előtti minimum

Publikus béta esetén a dokumentáció és a kiadási anyagok különítsék el a már ellenőrzött G-code viselkedést a nyitott kompatibilitási és fizikai tesztektől. A `1.0.0-beta.1` tervezési megjelölés nem jelenti azt, hogy az alkalmazás verziómetaadata módosult vagy installer készült.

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

A bizonyított teszt, a csoportszintű következtetés, a még konfigurációfüggő ellenőrzés és a jövőbeli béta-teszt minden esetben külön státuszt kapjon. A G-code validáció nem fizikai nyomtatási validáció.
