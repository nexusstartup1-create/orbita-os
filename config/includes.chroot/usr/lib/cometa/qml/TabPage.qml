import QtQuick
import QtWebEngine

// Una scheda: la pagina web oppure, se vuota, la pagina "nuova scheda"
Item {
    id: page
    property bool privat: false
    property string startUrl: ""
    property var browser
    readonly property alias view: web

    property bool asleep: false              // ripresa dall'ultima volta: si carica solo quando la si guarda
    property string oldTitle: ""
    function wake() { if (asleep && visible) { asleep = false; web.url = startUrl; } }
    onVisibleChanged: wake()
    readonly property string urlText: asleep ? startUrl : web.url.toString()
    onUrlTextChanged: if (browser) browser.keepTabs()
    readonly property bool home: urlText === "" || urlText === "about:blank"
    readonly property string host: hostOf(urlText)
    readonly property bool secure: urlText.startsWith("https://") || /\.onion$/.test(host)      // i .onion sono già cifrati da Tor
    readonly property string title: home ? (privat && !torMode ? "Scheda privata" : "Nuova scheda") : ((asleep ? oldTitle : web.title) || host || urlText)
    property color tone: P.accent            // colore del sito (theme-color o la sua intestazione); i grigi non contano
    function readTone() {
        web.runJavaScript("(()=>{const q=s=>document.querySelector(s),b=e=>e?getComputedStyle(e).backgroundColor:'';const m=q('meta[name=theme-color]:not([media*=dark])');return [m?m.content:'',b(q('header')),b(q('nav')),b(document.body)].join('|')})()", WebEngineScript.ApplicationWorld, r => {
            for (const raw of String(r || "").split("|")) {
                const t = raw.trim(), m = /^rgba?\(\s*(\d+)[, ]+(\d+)[, ]+(\d+)(?:[,\/ ]+([\d.]+))?\s*\)$/.exec(t);
                let c = null;
                if (m) { if (m[4] !== undefined && Number(m[4]) < 0.5) continue; c = Qt.rgba(m[1] / 255, m[2] / 255, m[3] / 255, 1); }
                else if (/^#([0-9a-f]{3}|[0-9a-f]{6})$/i.test(t)) c = Qt.color(t);
                if (c && c.hsvSaturation > 0.25 && c.hsvValue > 0.2) { page.tone = c; return; }
            }
            page.tone = P.accent;
        });
    }
    property int blocked: 0
    property var blockedList: []
    property bool httpFailed: false          // https non disponibile: offri http
    property string failedHost: ""

    function hostOf(u) {
        const m = /^[a-z][a-z0-9+.-]*:\/\/(?:[^@\/]*@)?([^\/:?#]+)/i.exec(u);
        return m ? m[1].toLowerCase() : "";
    }
    function go(u) {
        if (u === "") return;
        if (!torMode && /\.onion$/.test(hostOf(u))) { cometa.openTor(u); return; }     // esiste solo dentro Tor
        if (torMode && !tor.ready) { waiting = u; return; }
        httpFailed = false; onion = ""; web.url = u;
    }
    // ── finestra Tor ──
    property string waiting: ""              // indirizzo chiesto prima che Tor fosse collegato
    property string onion: ""                // versione .onion offerta dal sito
    Connections { target: tor; function onChanged() { if (tor.ready && page.waiting !== "") { const u = page.waiting; page.waiting = ""; page.go(u); } } }
    function askOnion() {                    // il sito lo dice nell'intestazione Onion-Location o in un <meta>
        onion = "";
        if (!torMode || tor.level === "massimo" || !secure || /\.onion$/.test(host)) return;
        web.runJavaScript("(()=>{const m=document.querySelector('meta[http-equiv=\"onion-location\" i]');self.__ol=m?m.content:'';if(!m)fetch(location.href,{method:'HEAD',credentials:'omit'}).then(r=>{self.__ol=r.headers.get('onion-location')||''}).catch(()=>{})})()", WebEngineScript.ApplicationWorld);
        onionTimer.restart();
    }
    Timer { id: onionTimer; interval: 5000; onTriggered: web.runJavaScript("self.__ol||''", WebEngineScript.ApplicationWorld, r => { if (/^https?:\/\/[a-z2-7.]+\.onion(\/|$)/.test(String(r))) page.onion = String(r); }) }

    WebEngineView {
        id: web
        // con Tor la pagina ha misure tonde, uguali per tanti: la grandezza della finestra non ti fa riconoscere
        readonly property bool boxed: torMode && !page.browser.full
        anchors.centerIn: parent
        width: boxed ? Math.max(200, Math.floor(parent.width / 200) * 200) : parent.width
        height: boxed ? Math.max(100, Math.floor(parent.height / 100) * 100) : parent.height
        visible: !page.home && (!torMode || tor.ready)
        profile: page.privat ? privateProfile : normalProfile
        backgroundColor: page.home ? "transparent" : "white"

        // impostazioni di sicurezza della pagina
        settings.javascriptCanOpenWindows: false
        settings.javascriptCanAccessClipboard: false
        settings.javascriptCanPaste: false
        settings.localContentCanAccessRemoteUrls: false
        settings.localContentCanAccessFileUrls: false
        settings.pluginsEnabled: !torMode        // oggi l'unico "plugin" è il lettore PDF di Chromium: senza, i PDF non si aprono e il browser sembra finto
        settings.javascriptEnabled: !torMode || tor.level !== "massimo"
        settings.webGLEnabled: !torMode || tor.level === "standard"
        settings.autoLoadIconsForPage: true
        settings.hyperlinkAuditingEnabled: false
        settings.dnsPrefetchEnabled: false
        settings.webRTCPublicInterfacesOnly: true
        settings.allowRunningInsecureContent: false
        settings.allowGeolocationOnInsecureOrigins: false
        settings.playbackRequiresUserGesture: true
        settings.fullScreenSupportEnabled: true
        settings.screenCaptureEnabled: !torMode
        settings.pdfViewerEnabled: !torMode
        settings.scrollAnimatorEnabled: true
        settings.focusOnNavigationEnabled: true
        settings.touchIconsEnabled: true
        settings.unknownUrlSchemePolicy: torMode ? WebEngineSettings.DisallowUnknownUrlSchemes : WebEngineSettings.AllowUnknownUrlSchemesFromUserInteraction

        Component.onCompleted: { if (page.asleep) page.wake(); else if (page.startUrl !== "") page.go(page.startUrl); }

        onLoadingChanged: info => {
            if (info.status === WebEngineLoadingInfo.LoadStartedStatus) {
                page.blocked = 0;
                page.blockedList = [];
            } else if (info.status === WebEngineLoadingInfo.LoadSucceededStatus) {
                page.httpFailed = false; if (torMode) page.askOnion(); else page.readTone();
                if (!page.privat) cometa.visited(info.url.toString(), web.title);
            } else if (info.status === WebEngineLoadingInfo.LoadFailedStatus) {
                const u = info.url.toString();
                // HTTPS sempre: il sito non risponde in https
                if (cometa.httpsOnly && u.startsWith("https://")
                        && (info.errorDomain === WebEngineLoadingInfo.ConnectionErrorDomain
                            || info.errorDomain === WebEngineLoadingInfo.CertificateErrorDomain)
                        && info.errorCode !== -3) {
                    page.failedHost = page.hostOf(u);
                    page.httpFailed = true;
                }
            }
        }
        onTitleChanged: if (!page.privat && !loading && !page.home) cometa.visited(url.toString(), title)
        onNewWindowRequested: request => page.browser.openRequest(request, page.privat)
        onFeaturePermissionRequested: (origin, feature) => page.browser.askPermission(page, origin, feature)
        onFullScreenRequested: request => { request.accept(); page.browser.setFull(request.toggleOn); }
        onPdfPrintingFinished: (path, ok) => { if (ok) cometa.printFile(path); }
        onFindTextFinished: result => page.browser.findResult(result)
        onRenderProcessTerminated: (status, code) => {
            if (status !== WebEngineView.NormalTerminationStatus) reloadTimer.start();
        }
        Timer { id: reloadTimer; interval: 800; onTriggered: web.reload() }
    }

    Loader {
        anchors.fill: parent
        active: !torMode
        visible: page.home
        sourceComponent: NewTab { privat: page.privat; onOpen: u => page.go(u) }
    }
    Loader {
        anchors.fill: parent
        active: torMode && (page.home || !tor.ready)
        sourceComponent: TorPage { home: page.home; onOpen: t => page.go(cometa.toUrl(t)) }
    }

    // Google fa accedere solo dai browser che conosce: lo si dice chiaro e si offre Firefox
    Rectangle {
        visible: !torMode && page.host === "accounts.google.com" && /\/signin\/rejected/.test(page.urlText)
        anchors.horizontalCenter: parent.horizontalCenter; anchors.bottom: parent.bottom; anchors.bottomMargin: 24
        width: Math.min(620, parent.width - 32); height: ffCol.height + 32; radius: P.rXl
        color: P.card; border.width: 1; border.color: P.line
        Column {
            id: ffCol
            x: 20; anchors.verticalCenter: parent.verticalCenter; width: parent.width - 56 - ffBtn.width; spacing: 2
            Text { width: parent.width; wrapMode: Text.WordWrap; text: "Google non fa accedere da Cometa"; font.family: P.ui; font.pixelSize: P.tCapo; font.weight: Font.Bold; color: P.ink }
            Text { width: parent.width; wrapMode: Text.WordWrap; text: "Accetta solo i browser che conosce. Cometa non ha un problema di sicurezza."; font.family: P.ui; font.pixelSize: P.tVoce; color: P.muted }
        }
        Btn { id: ffBtn; anchors.right: parent.right; anchors.rightMargin: 18; anchors.verticalCenter: parent.verticalCenter; label: "Accedi con Firefox"; primary: true; onClicked: cometa.openFirefox("https://accounts.google.com/") }
    }

    // HTTPS non disponibile
    Rectangle {
        anchors.fill: parent
        visible: page.httpFailed
        color: P.bg
        Column {
            anchors.centerIn: parent
            width: Math.min(520, parent.width - 48)
            spacing: 16
            Rectangle {
                width: 72; height: 72; radius: P.rXl
                color: P.alpha(P.warn, 0.14)
                anchors.horizontalCenter: parent.horizontalCenter
                Ic { anchors.centerIn: parent; d: P.unlock; color: P.warn; size: 34; stroke: 2 }
            }
            Text {
                width: parent.width
                horizontalAlignment: Text.AlignHCenter
                text: "Questo sito non ha una connessione sicura"
                font.family: P.display; font.pixelSize: P.tTestata; font.weight: Font.DemiBold
                color: P.ink; wrapMode: Text.WordWrap
            }
            Text {
                width: parent.width
                horizontalAlignment: Text.AlignHCenter
                text: page.failedHost + " non risponde in HTTPS. Se continui, quello che vedi e scrivi può essere letto da chi è sulla tua stessa rete."
                font.family: P.ui; font.pixelSize: P.tTesto; color: P.muted
                wrapMode: Text.WordWrap; lineHeight: 1.25
            }
            Row {
                spacing: 10
                anchors.horizontalCenter: parent.horizontalCenter
                Btn {
                    label: "Torna indietro"; primary: true
                    onClicked: { page.httpFailed = false; if (web.canGoBack) web.goBack(); else web.url = "about:blank"; }
                }
                Btn {
                    label: "Apri senza protezione"
                    onClicked: {
                        cometa.allowHttp(page.failedHost);
                        page.httpFailed = false;
                        web.url = page.urlText.replace(/^https:/, "http:");
                    }
                }
            }
        }
    }

    component Btn: Rectangle {
        id: b
        property string label
        property bool primary: false
        signal clicked
        width: t.implicitWidth + 36; height: 42; radius: height / 2
        color: primary ? (ma.pressed ? Qt.darker(P.accent, 1.15) : P.accent) : (ma.containsMouse ? P.hover : P.card)
        border.width: primary ? 0 : 1
        border.color: P.line
        Text { id: t; anchors.centerIn: parent; text: b.label; font.family: P.ui; font.pixelSize: P.tTesto; font.weight: Font.DemiBold; color: b.primary ? "white" : P.ink }
        MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: b.clicked() }
    }
}
