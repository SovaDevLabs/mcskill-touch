import QtQuick 2.12
import QtSystemInfo 5.0
import QtQuick.Window 2.12
import QtQuick.Controls 2.5 as QQC
import Lomiri.Components 1.3 as Lomiri
import io.thp.pyotherside 1.5

Lomiri.MainView {
    id: view
    ScreenSaver { screenSaverEnabled: Qt.application.state !== Qt.ApplicationActive }
    applicationName: "mcskill-touch.sovadev"
    width: units.gu(80)
    height: units.gu(45)
    backgroundColor: "#10191c"
    property bool ready: false
    property bool windowSeen: false
    property bool settingsOpen: false
    property string rendererMode: "software"
    function settings(open) {
        if (open) {
            updatePanel(py.call_sync("qtscreen.release", []))
            rendererMode = py.call_sync("qtscreen.renderer_mode", [])
        }
        settingsOpen = open
        if (!open) canvas.forceActiveFocus()
    }
    property string problem: ""
    property var panel: ({keys: [], keyboard: false, viewport: [0,0,960,540], notice: ""})
    property var cursor: []
    property int sequence: 0
    property bool exposed: Qt.application.state === Qt.ApplicationActive
    function updatePanel(value) { if (value) panel = value }
    function contact(kind, points, button) {
        if (!ready) return
        var batch = []
        for (var i = 0; i < points.length; ++i) {
            var p = points[i]; batch.push([p.pointId, p.x, p.y, button || 1])
        }
        updatePanel(py.call_sync("qtscreen.touch", [kind, batch]))
    }
    onExposedChanged: if (!exposed && ready) updatePanel(py.call_sync("qtscreen.release", []))
    Python {
        id: py
        Component.onCompleted: {
            setHandler("layout", view.updatePanel)
            setHandler("cursor", function(point) { view.cursor = point })
            addImportPath(Qt.resolvedUrl(".."))
            addImportPath(Qt.resolvedUrl("."))
            importModule("qtscreen", function() {
                var result = py.call_sync("qtscreen.start", [])
                if (!result) return
                view.updatePanel(result); view.ready = true; canvas.forceActiveFocus()
                frame.source = "image://python/frame-0"
            })
        }
        onError: { view.problem = "Не удалось открыть дисплей игры."; console.warn(traceback) }
    }
    Item {
        id: canvas
        anchors.centerIn: parent
        width: 960; height: 540
        // Lomiri orients this entire native surface, including touch coordinates.
        scale: Math.min(view.width / width, view.height / height)
        focus: true
        Keys.onPressed: { if (view.ready && !view.settingsOpen) view.updatePanel(py.call_sync("qtscreen.key", [event.key, event.text, true, event.isAutoRepeat])); event.accepted = true }
        Keys.onReleased: { if (view.ready && !view.settingsOpen) view.updatePanel(py.call_sync("qtscreen.key", [event.key, event.text, false, event.isAutoRepeat])); event.accepted = true }
        Image {
            id: frame
            x: view.panel.viewport[0]; y: view.panel.viewport[1]
            width: view.panel.viewport[2]; height: view.panel.viewport[3]
            cache: false; asynchronous: false; smooth: true
        }
        Timer {
            interval: 42; repeat: true; running: view.ready && view.exposed
            onTriggered: {
                if (py.call_sync("qtscreen.needs_frame", [])) {
                    view.sequence += 1
                    frame.source = "image://python/frame-" + view.sequence
                }
            }
        }
        Timer {
            interval: 300; repeat: true; running: view.ready && !view.windowSeen
            onTriggered: view.windowSeen = py.call_sync("qtscreen.has_window", [])
        }
        Text {
            anchors.centerIn: parent
            visible: !view.windowSeen && !view.problem
            text: "Запуск McSkill…"; color: "#e1eee9"; font.pixelSize: 24
        }
        Rectangle { x: 0; y: 246; width: 960; height: 294; color: "#ed101a23"; visible: view.panel.keyboard }
        Repeater {
            model: view.panel.keys
            Rectangle {
                x: modelData.x; y: modelData.y; width: modelData.w; height: modelData.h
                color: modelData.active ? "#df196e76" : "#bd192735"; border.color: "#a4a3c6c6"; radius: 5
                Text {
                    anchors.fill: parent; anchors.margins: 3; color: "#fff"; font.pixelSize: modelData.action === "move" ? 22 : 15
                    text: modelData.action === "move" ? "  W  \nA     D\n  S  " : modelData.title
                    verticalAlignment: Text.AlignVCenter; horizontalAlignment: Text.AlignHCenter; font.bold: true
                }
            }
        }
        Rectangle {
            visible: !view.panel.game && !view.panel.keyboard && view.cursor.length === 2
            x: Number(view.cursor[0] || 0) - 5; y: Number(view.cursor[1] || 0) - 5
            width: 10; height: 10; radius: 5; color: "transparent"; border.width: 2; border.color: "#fff6d8"
        }
        MultiPointTouchArea {
            id: sensor; objectName: "inputSurface"; enabled: !view.settingsOpen
            anchors.fill: parent; minimumTouchPoints: 1; maximumTouchPoints: 10
            onPressed: view.contact("down", touchPoints)
            onUpdated: view.contact("move", touchPoints)
            onReleased: view.contact("up", touchPoints)
            onCanceled: if (view.ready) view.updatePanel(py.call_sync("qtscreen.release", []))
        }
        MouseArea {
            anchors.fill: parent; enabled: !view.settingsOpen; acceptedButtons: Qt.RightButton | Qt.MiddleButton; preventStealing: true
            onPressed: view.contact("down", [{pointId:-2,x:mouse.x,y:mouse.y}], mouse.button === Qt.RightButton ? 3 : 2)
            onPositionChanged: if (pressed) view.contact("move", [{pointId:-2,x:mouse.x,y:mouse.y}])
            onReleased: view.contact("up", [{pointId:-2,x:mouse.x,y:mouse.y}])
            onCanceled: if (view.ready) view.updatePanel(py.call_sync("qtscreen.release", []))
            onWheel: if (view.ready && wheel.angleDelta.y) py.call_sync("qtscreen.wheel", [wheel.angleDelta.y])
        }
        QQC.Button {
            objectName: "graphicsButton"; x: 325; y: 8; width: 108; height: 38; text: "Графика"
            visible: view.ready && !view.panel.game; font.pixelSize: 15
            focusPolicy: Qt.NoFocus
            background: Rectangle { radius: 5; color: "#d4192735"; border.color: "#a4a3c6c6" }
            contentItem: Text { text: parent.text; color: "white"; font: parent.font; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
            onClicked: view.settings(true)
        }
        Rectangle {
            id: settingsSheet
            anchors.fill: parent; visible: view.settingsOpen; color: "#a0000000"
            MouseArea { anchors.fill: parent; onClicked: view.settings(false) }
            Rectangle {
                anchors.centerIn: parent; width: 500; height: 226; radius: 9; color: "#1c2a35"
                MouseArea { anchors.fill: parent }
                Column {
                    anchors.fill: parent; anchors.margins: 20; spacing: 10
                    Text { text: "Графика игры"; font.bold: true; font.pixelSize: 23; color: "white" }
                    Text { width: parent.width; text: "Настройка вступит в силу после перезапуска McSkill Touch."; wrapMode: Text.Wrap; font.pixelSize: 16; color: "#d1dddf" }
                    Repeater {
                        model: [{value:"auto", label:"Авто — использовать GPU, если доступен"}, {value:"software", label:"Программный рендеринг"}]
                        QQC.Button {
                            objectName: "graphicsChoice-" + modelData.value
                            width: 460; height: 44; text: modelData.label; font.pixelSize: 16
                            background: Rectangle { radius: 5; color: view.rendererMode === modelData.value ? "#276f78" : "#314451" }
                            contentItem: Text { text: (view.rendererMode === modelData.value ? "✓   " : "     ") + parent.text; color: "white"; font: parent.font; verticalAlignment: Text.AlignVCenter; leftPadding: 8 }
                            onClicked: { view.rendererMode = py.call_sync("qtscreen.choose_renderer", [modelData.value]); view.settings(false) }
                        }
                    }
                }
            }
            Shortcut { sequence: "Escape"; enabled: view.settingsOpen; onActivated: view.settings(false) }
        }
        Text {
            anchors.centerIn: parent; text: view.problem || view.panel.notice; color: "#ffe1cf"; font.pixelSize: 22
            style: Text.Outline; styleColor: "#281214"; visible: text.length > 0
        }
    }
}
